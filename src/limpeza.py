"""Etapa 2: trata os dados brutos da PAM e grava em dados/tratados/.

Executar com: python -m src.limpeza (lê dados/brutos/, não baixa nada).
"""

import logging

import numpy as np
import pandas as pd

from src import config

log = logging.getLogger(__name__)

# Colunas da resposta do SIDRA, com os nomes que a própria API fornece
COL_MUNICIPIO = "Município (Código)"
COL_ANO = "Ano"
COL_VARIAVEL = "Variável (Código)"
COL_UNIDADE = "Unidade de Medida"
COL_VALOR = "Valor"

NOME_BASE_VARIAVEL = {
    config.VARIAVEIS_PAM["area_colhida"]: "area_colhida",
    config.VARIAVEIS_PAM["quantidade_produzida"]: "producao",
    config.VARIAVEIS_PAM["rendimento_medio"]: "rendimento",
    config.VARIAVEIS_PAM["valor_producao"]: "valor_nominal",
}

# Unidade informada pela API -> (sufixo da coluna, divisor).
# Uma unidade fora desta lista interrompe a limpeza em vez de ser presumida.
# Divisor em vez de fator: 75100 / 1000 dá 75.1, e 75100 * 0.001 dá 75.10000000000001.
UNIDADES = {
    "Hectares": ("ha", 1),
    "Toneladas": ("t", 1),
    "Quilogramas por Hectare": ("t_ha", 1000),
    "Toneladas por Hectare": ("t_ha", 1),
    "Mil Reais": ("mil_reais", 1),
}

COLUNAS_REGIAO = {
    "nome": "municipio",
    "microrregiao.nome": "microrregiao",
    "microrregiao.mesorregiao.nome": "mesorregiao",
    "regiao-imediata.nome": "regiao_imediata",
    "regiao-imediata.regiao-intermediaria.nome": "regiao_intermediaria",
}

# Convenções das notas técnicas da PAM 2024 (v. 51), seção "Convenções":
# https://biblioteca.ibge.gov.br/visualizacao/periodicos/66/pam_2024_v51_br_notas_tecnicas.pdf
# O "x" aparece minúsculo nas notas e maiúsculo em tabelas do SIDRA; os dois valem.
SIMBOLOS_IBGE = {
    "-": ("zero_absoluto", 0.0),
    "..": ("nao_se_aplica", np.nan),
    "...": ("nao_disponivel", np.nan),
    "X": ("omitido", np.nan),
    "x": ("omitido", np.nan),
}

# Pelas mesmas notas, um "0" numérico é zero resultante de arredondamento
# de um valor positivo, e não zero absoluto.
SITUACAO_NUMERICO = "numerico"
SITUACAO_ZERO_ARREDONDADO = "zero_arredondado"


def converter_simbolos(valores: pd.Series) -> pd.DataFrame:
    """Separa o valor numérico da situação do dado (zero real, ausente etc.).

    Um símbolo fora da convenção interrompe a limpeza: convertê-lo em NaN
    em silêncio esconderia uma mudança no formato da API.
    """
    texto = valores.astype(str).str.strip()
    numero = pd.to_numeric(texto, errors="coerce").astype("float64")
    e_simbolo = numero.isna()

    desconhecidos = sorted(set(texto[e_simbolo]) - set(SIMBOLOS_IBGE))
    if desconhecidos:
        raise ValueError(f"Símbolos fora da convenção do IBGE: {desconhecidos}")

    situacao = pd.Series(SITUACAO_NUMERICO, index=valores.index, dtype=str)
    situacao[numero == 0] = SITUACAO_ZERO_ARREDONDADO
    situacao[e_simbolo] = texto[e_simbolo].map(lambda s: SIMBOLOS_IBGE[s][0])

    valor = numero.copy()
    valor[e_simbolo] = texto[e_simbolo].map(lambda s: SIMBOLOS_IBGE[s][1])
    return pd.DataFrame({"valor": valor, "situacao": situacao})


def padronizar_codigo(codigos: pd.Series) -> pd.Series:
    texto = codigos.astype(str).str.strip().str.zfill(7)
    invalidos = texto[~texto.str.fullmatch(r"\d{7}")]
    if not invalidos.empty:
        raise ValueError(f"Códigos de município inválidos: {sorted(set(invalidos))[:10]}")
    return texto


def converter_unidades(longo: pd.DataFrame) -> pd.DataFrame:
    """Converte cada variável para a unidade do projeto a partir da unidade informada.

    Recebe as colunas codigo_variavel, unidade e valor; devolve também
    variavel (nome base) e coluna (nome final, com a unidade no nome).
    """
    longo = longo.copy()
    for codigo, unidades in longo.groupby("codigo_variavel")["unidade"].unique().items():
        if codigo not in NOME_BASE_VARIAVEL:
            raise ValueError(f"Variável {codigo} não prevista em config.VARIAVEIS_PAM")
        if len(unidades) != 1:
            raise ValueError(f"Variável {codigo} veio com mais de uma unidade: {list(unidades)}")
        unidade = unidades[0]
        if unidade not in UNIDADES:
            raise ValueError(f"Unidade não prevista para a variável {codigo}: {unidade!r}")

        sufixo, divisor = UNIDADES[unidade]
        linhas = longo["codigo_variavel"] == codigo
        longo.loc[linhas, "valor"] = longo.loc[linhas, "valor"] / divisor
        longo.loc[linhas, "variavel"] = NOME_BASE_VARIAVEL[codigo]
        longo.loc[linhas, "coluna"] = f"{NOME_BASE_VARIAVEL[codigo]}_{sufixo}"
        log.info("Variável %s: %r -> %s (dividido por %d)", codigo, unidade, sufixo, divisor)
    return longo


def preparar_longo(pam: pd.DataFrame) -> pd.DataFrame:
    longo = pd.DataFrame(
        {
            "codigo_municipio": padronizar_codigo(pam[COL_MUNICIPIO]),
            "ano": pam[COL_ANO].astype(int),
            "codigo_variavel": pam[COL_VARIAVEL].astype(int),
            "unidade": pam[COL_UNIDADE],
        }
    )
    return converter_unidades(longo.join(converter_simbolos(pam[COL_VALOR])))


def para_formato_largo(longo: pd.DataFrame) -> pd.DataFrame:
    # pivot (e não pivot_table) falha se houver município-ano-variável repetido,
    # em vez de agregar duplicatas em silêncio.
    chave = ["codigo_municipio", "ano"]
    valores = longo.pivot(index=chave, columns="coluna", values="valor")
    situacoes = longo.pivot(index=chave, columns="variavel", values="situacao")

    presentes = set(longo["variavel"])
    ordem = [v for v in NOME_BASE_VARIAVEL.values() if v in presentes]
    nome_coluna = longo.drop_duplicates("variavel").set_index("variavel")["coluna"]
    valores = valores[[nome_coluna[v] for v in ordem]]
    situacoes = situacoes[ordem].add_prefix("situacao_")

    largo = valores.join(situacoes).reset_index()
    largo.columns.name = None
    return largo


def preparar_municipios(localidades: pd.DataFrame) -> pd.DataFrame:
    municipios = localidades.rename(columns={"id": "codigo_municipio", **COLUNAS_REGIAO})
    municipios = municipios[["codigo_municipio", *COLUNAS_REGIAO.values()]].copy()
    municipios["codigo_municipio"] = padronizar_codigo(municipios["codigo_municipio"])

    municipios["noroeste"] = municipios[config.RECORTE_COLUNA] == config.RECORTE_NOME
    if not municipios["noroeste"].any():
        raise ValueError(
            f"Nenhum município em {config.RECORTE_COLUNA} = {config.RECORTE_NOME!r}"
        )
    return municipios


def juntar_municipios(largo: pd.DataFrame, municipios: pd.DataFrame) -> pd.DataFrame:
    # Junção pela PAM: um código sem par nas localidades fica sem região e é
    # apontado pela verificação de códigos, em vez de sumir do arquivo.
    tabela = largo.merge(municipios, on="codigo_municipio", how="left", validate="many_to_one")
    tabela["noroeste"] = tabela["noroeste"].fillna(False).astype(bool)

    primeiras = ["codigo_municipio", "municipio", "ano"]
    return tabela[primeiras + [c for c in tabela.columns if c not in primeiras]]


def tratar(pam: pd.DataFrame, localidades: pd.DataFrame) -> pd.DataFrame:
    largo = para_formato_largo(preparar_longo(pam))
    tabela = juntar_municipios(largo, preparar_municipios(localidades))
    return tabela.sort_values(["codigo_municipio", "ano"], ignore_index=True)


def ler_brutos() -> tuple[pd.DataFrame, pd.DataFrame]:
    caminhos = [
        config.DIR_BRUTOS / config.ARQUIVO_PAM_BRUTO,
        config.DIR_BRUTOS / config.ARQUIVO_LOCALIDADES_BRUTO,
    ]
    faltando = [str(c) for c in caminhos if not c.exists()]
    if faltando:
        raise FileNotFoundError(f"Rode a coleta antes (python -m src.coleta). Faltam: {faltando}")
    # Tudo como texto: a conversão de tipos é feita aqui, não pelo leitor de CSV.
    pam, localidades = (pd.read_csv(c, dtype=str, keep_default_na=False) for c in caminhos)
    return pam, localidades


def executar() -> pd.DataFrame:
    pam, localidades = ler_brutos()
    tabela = tratar(pam, localidades)

    config.DIR_TRATADOS.mkdir(parents=True, exist_ok=True)
    destino = config.DIR_TRATADOS / config.ARQUIVO_TRATADO
    tabela.to_csv(destino, index=False, encoding="utf-8")
    log.info(
        "Arquivo tratado: %d linhas, %d municípios (%d no recorte) em %s",
        len(tabela),
        tabela["codigo_municipio"].nunique(),
        tabela.loc[tabela["noroeste"], "codigo_municipio"].nunique(),
        destino.relative_to(config.RAIZ),
    )
    return tabela


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    executar()
