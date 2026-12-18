import sqlite3
from contextlib import closing

import pytest

from src import banco, config


@pytest.fixture(scope="module")
def tratado():
    return banco.ler_tratado()


@pytest.fixture(scope="module")
def caminho_banco(tratado, tmp_path_factory):
    caminho = tmp_path_factory.mktemp("banco") / "cana.sqlite"
    banco.criar_banco(tratado, caminho)
    return caminho


def consultar_um(caminho, sql):
    with closing(banco.conectar(caminho)) as conexao:
        return conexao.execute(sql).fetchone()[0]


def test_numero_de_linhas_igual_ao_csv(tratado, caminho_banco):
    assert consultar_um(caminho_banco, "SELECT COUNT(*) FROM producao") == len(tratado)
    assert (
        consultar_um(caminho_banco, "SELECT COUNT(*) FROM municipios")
        == tratado["codigo_municipio"].nunique()
    )


def test_soma_da_producao_igual_ao_csv(tratado, caminho_banco):
    soma_banco = consultar_um(caminho_banco, "SELECT SUM(producao_t) FROM producao")
    assert soma_banco == pytest.approx(tratado["producao_t"].sum(), rel=1e-12)


def test_ausentes_continuam_ausentes(tratado, caminho_banco):
    nulos = consultar_um(caminho_banco, "SELECT COUNT(*) FROM producao WHERE producao_t IS NULL")
    assert nulos == tratado["producao_t"].isna().sum()


def test_chave_primaria_rejeita_municipio_ano_duplicado(caminho_banco):
    with closing(banco.conectar(caminho_banco)) as conexao:
        with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
            conexao.execute("INSERT INTO producao SELECT * FROM producao LIMIT 1")


def test_chave_estrangeira_rejeita_municipio_inexistente(caminho_banco):
    with closing(banco.conectar(caminho_banco)) as conexao:
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            conexao.execute(
                "INSERT INTO producao (cod_municipio, ano, situacao_area_colhida,"
                " situacao_producao, situacao_rendimento, situacao_valor_nominal,"
                " alerta_rendimento, repete_ano_anterior, zero_intermitente)"
                " VALUES ('9999999', 2001, 'numerico', 'numerico', 'numerico',"
                " 'numerico', 0, 0, 0)"
            )


@pytest.mark.parametrize("arquivo", sorted(config.DIR_SQL.glob("*.sql")), ids=lambda p: p.name)
def test_consultas_nao_arredondam(arquivo):
    # Decisão 018: o arredondamento fica na exibição, não no cálculo.
    assert "ROUND(" not in arquivo.read_text(encoding="utf-8").upper()
