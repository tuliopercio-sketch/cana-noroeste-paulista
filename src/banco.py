"""Etapa 3: carrega o CSV tratado em dados/tratados/cana.sqlite.

Executar com: python -m src.banco (o banco é recriado do zero a cada execução).
"""

import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from src import config, limpeza

log = logging.getLogger(__name__)

SITUACOES = sorted(
    {limpeza.SITUACAO_NUMERICO, limpeza.SITUACAO_ZERO_ARREDONDADO}
    | {situacao for situacao, _ in limpeza.SIMBOLOS_IBGE.values()}
)
_LISTA_SITUACOES = ", ".join(f"'{s}'" for s in SITUACOES)

# STRICT faz o SQLite recusar valores de tipo diferente do declarado, em vez
# de guardá-los como vierem. Booleanos ficam em INTEGER 0/1, que é como o
# SQLite os representa.
ESQUEMA = f"""
CREATE TABLE municipios (
    cod_municipio        TEXT    PRIMARY KEY CHECK (length(cod_municipio) = 7),
    nome                 TEXT    NOT NULL,
    microrregiao         TEXT    NOT NULL,
    mesorregiao          TEXT    NOT NULL,
    regiao_imediata      TEXT    NOT NULL,
    regiao_intermediaria TEXT    NOT NULL,
    noroeste             INTEGER NOT NULL CHECK (noroeste IN (0, 1))
) STRICT;

CREATE TABLE producao (
    cod_municipio           TEXT    NOT NULL REFERENCES municipios (cod_municipio),
    ano                     INTEGER NOT NULL,
    area_colhida_ha         REAL,
    producao_t              REAL,
    rendimento_t_ha         REAL,
    valor_nominal_mil_reais REAL,
    situacao_area_colhida   TEXT    NOT NULL CHECK (situacao_area_colhida IN ({_LISTA_SITUACOES})),
    situacao_producao       TEXT    NOT NULL CHECK (situacao_producao IN ({_LISTA_SITUACOES})),
    situacao_rendimento     TEXT    NOT NULL CHECK (situacao_rendimento IN ({_LISTA_SITUACOES})),
    situacao_valor_nominal  TEXT    NOT NULL CHECK (situacao_valor_nominal IN ({_LISTA_SITUACOES})),
    alerta_rendimento       INTEGER NOT NULL CHECK (alerta_rendimento IN (0, 1)),
    repete_ano_anterior     INTEGER NOT NULL CHECK (repete_ano_anterior IN (0, 1)),
    zero_intermitente       INTEGER NOT NULL CHECK (zero_intermitente IN (0, 1)),
    PRIMARY KEY (cod_municipio, ano)
) STRICT;

CREATE INDEX idx_producao_ano ON producao (ano);
"""

# Coluna do CSV tratado -> coluna do banco
COLUNAS_MUNICIPIOS = {
    "codigo_municipio": "cod_municipio",
    "municipio": "nome",
    "microrregiao": "microrregiao",
    "mesorregiao": "mesorregiao",
    "regiao_imediata": "regiao_imediata",
    "regiao_intermediaria": "regiao_intermediaria",
    "noroeste": "noroeste",
}
COLUNAS_PRODUCAO = {
    "codigo_municipio": "cod_municipio",
    "ano": "ano",
    "area_colhida_ha": "area_colhida_ha",
    "producao_t": "producao_t",
    "rendimento_t_ha": "rendimento_t_ha",
    "valor_nominal_mil_reais": "valor_nominal_mil_reais",
    "situacao_area_colhida": "situacao_area_colhida",
    "situacao_producao": "situacao_producao",
    "situacao_rendimento": "situacao_rendimento",
    "situacao_valor_nominal": "situacao_valor_nominal",
    "alerta_rendimento": "alerta_rendimento",
    "repete_ano_anterior": "repete_ano_anterior",
    "zero_intermitente": "zero_intermitente",
}


def ler_tratado(caminho: Path | None = None) -> pd.DataFrame:
    caminho = caminho or config.DIR_TRATADOS / config.ARQUIVO_TRATADO
    if not caminho.exists():
        raise FileNotFoundError(f"Rode a limpeza antes (python -m src.limpeza). Falta: {caminho}")
    return pd.read_csv(caminho, dtype={"codigo_municipio": str})


def conectar(caminho: Path) -> sqlite3.Connection:
    conexao = sqlite3.connect(caminho)
    # O SQLite só verifica chaves estrangeiras com este pragma, por conexão.
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def separar_municipios(tabela: pd.DataFrame) -> pd.DataFrame:
    municipios = tabela[list(COLUNAS_MUNICIPIOS)].drop_duplicates()
    repetidos = municipios["codigo_municipio"].duplicated()
    if repetidos.any():
        codigos = sorted(municipios.loc[repetidos, "codigo_municipio"])
        raise ValueError(f"Municípios com região diferente entre anos: {codigos[:10]}")
    return municipios.rename(columns=COLUNAS_MUNICIPIOS)


def para_registros(tabela: pd.DataFrame) -> list[tuple]:
    # sqlite3 não aceita tipos do numpy nem NaN: converte para objetos Python
    # e NaN para None (NULL no banco).
    objetos = tabela.astype(object).where(tabela.notna(), None)
    return list(objetos.itertuples(index=False, name=None))


def inserir(conexao: sqlite3.Connection, nome_tabela: str, tabela: pd.DataFrame) -> None:
    colunas = ", ".join(tabela.columns)
    marcadores = ", ".join("?" for _ in tabela.columns)
    conexao.executemany(
        f"INSERT INTO {nome_tabela} ({colunas}) VALUES ({marcadores})", para_registros(tabela)
    )


def criar_banco(tabela: pd.DataFrame, caminho: Path) -> None:
    # Recriar do zero garante que o banco reflete só o CSV atual, sem restos
    # de execuções anteriores.
    caminho.unlink(missing_ok=True)
    with closing(conectar(caminho)) as conexao, conexao:
        conexao.executescript(ESQUEMA)
        inserir(conexao, "municipios", separar_municipios(tabela))
        inserir(conexao, "producao", tabela[list(COLUNAS_PRODUCAO)].rename(columns=COLUNAS_PRODUCAO))


def consultar(caminho_banco: Path, arquivo_sql: str) -> pd.DataFrame:
    # Sem esta checagem, sqlite3.connect criaria um banco vazio e o erro
    # apareceria como "no such table".
    if not caminho_banco.exists():
        raise FileNotFoundError(f"Banco não encontrado; rode python -m src.pipeline. Falta: {caminho_banco}")
    consulta = (config.DIR_SQL / arquivo_sql).read_text(encoding="utf-8")
    with closing(conectar(caminho_banco)) as conexao:
        return pd.read_sql_query(consulta, conexao)


def executar() -> Path:
    destino = config.DIR_TRATADOS / config.ARQUIVO_BANCO
    tabela = ler_tratado()
    criar_banco(tabela, destino)

    with closing(conectar(destino)) as conexao:
        contagens = {
            nome: conexao.execute(f"SELECT COUNT(*) FROM {nome}").fetchone()[0]
            for nome in ("municipios", "producao")
        }
        falhas_chave = conexao.execute("PRAGMA foreign_key_check").fetchall()
    if falhas_chave:
        raise RuntimeError(f"Chaves estrangeiras sem par: {falhas_chave[:10]}")
    log.info(
        "Banco recriado em %s: %d municípios, %d linhas de produção",
        destino.relative_to(config.RAIZ), contagens["municipios"], contagens["producao"],
    )
    return destino


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    executar()
