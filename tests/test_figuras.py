from datetime import date

import pytest

from src import banco, coleta, figuras


@pytest.fixture(scope="module")
def caminho_banco(tmp_path_factory):
    caminho = tmp_path_factory.mktemp("banco") / "cana.sqlite"
    banco.criar_banco(banco.ler_tratado(), caminho)
    return caminho


@pytest.fixture(scope="module")
def diferencas(caminho_banco):
    comparacao = banco.consultar(caminho_banco, "04_regiao_vs_estado.sql")
    return figuras.por_versao(comparacao, "diferenca_t_ha", figuras.NOMES_COMPARACAO)


def test_titulos_se_sustentam_nos_dados(caminho_banco, diferencas):
    evolucao = banco.consultar(caminho_banco, "01_evolucao_regional.sql").set_index("ano")
    produtores = banco.consultar(caminho_banco, "02_maiores_produtores.sql")
    quedas = banco.consultar(caminho_banco, "05_quedas_produtividade.sql")
    proporcao = figuras.por_versao(quedas, "em_queda_pct", figuras.NOMES_QUEDAS)

    assert figuras.titulo_area_producao(evolucao).startswith("A área de cana mais que quadruplicou")
    figuras.titulo_rendimento(evolucao)
    figuras.titulo_maiores_produtores(produtores)
    figuras.titulo_regiao_estado(diferencas)
    assert figuras.titulo_quedas(proporcao).endswith("em 2014 e 2024")


def test_titulo_recusa_diferenca_abaixo_do_limiar(diferencas):
    alterada = diferencas.copy()
    alterada.loc[2024, "sem_repeticao"] = 1.99
    with pytest.raises(figuras.ConclusaoNaoSustentada):
        figuras.titulo_regiao_estado(alterada)


def test_titulo_recusa_municipio_acima_de_5_pct(caminho_banco):
    produtores = banco.consultar(caminho_banco, "02_maiores_produtores.sql")
    produtores.loc[0, "participacao_pct"] = 5.01
    with pytest.raises(figuras.ConclusaoNaoSustentada):
        figuras.titulo_maiores_produtores(produtores)


def test_ler_data_coleta(tmp_path):
    (tmp_path / "LEIAME.md").write_text(
        "# Dados brutos\n\nColeta realizada em 2026-12-16 por `python -m src.coleta`.\n",
        encoding="utf-8",
    )
    assert coleta.ler_data_coleta(tmp_path) == date(2026, 12, 16)
