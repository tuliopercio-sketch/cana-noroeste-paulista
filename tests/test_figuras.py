from datetime import date

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from src import banco, coleta, config, figuras

# Todos os intervalos que o filtro do dashboard aceita (três anos ou mais).
INTERVALOS = [(inicio, fim)
              for inicio in range(config.ANO_INICIAL, config.ANO_FINAL + 1)
              for fim in range(inicio + 2, config.ANO_FINAL + 1)]
# Para os municípios, que custam mais: todo início com o fim em 2025, todo fim
# com o início em 2001 e toda janela de três anos.
INTERVALOS_MUNICIPIO = sorted(
    {(inicio, config.ANO_FINAL) for inicio in range(config.ANO_INICIAL, config.ANO_FINAL - 1)}
    | {(config.ANO_INICIAL, fim) for fim in range(config.ANO_INICIAL + 2, config.ANO_FINAL + 1)}
    | {(inicio, inicio + 2) for inicio in range(config.ANO_INICIAL, config.ANO_FINAL - 1)}
)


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


def conferir_eixo(ax: Axes) -> None:
    """Limites contêm todos os valores, e a última marca com rótulo cobre o topo da série."""
    y_min, y_max = ax.get_ylim()
    x_min, x_max = ax.get_xlim()
    marcas = [marca for marca in ax.get_yticks() if y_min <= marca <= y_max]
    for linha in ax.get_lines():
        x = np.asarray(linha.get_xdata(), dtype=float)
        y = np.asarray(linha.get_ydata(), dtype=float)
        x, y = x[~np.isnan(y)], y[~np.isnan(y)]
        assert y_min <= y.min() and y.max() <= y_max, (ax.get_title(), y.max(), y_max)
        assert x_min <= x.min() and x.max() <= x_max, (ax.get_title(), x.max(), x_max)
        assert max(marcas) >= y.max(), (ax.get_title(), max(marcas), y.max())


@pytest.fixture(scope="module")
def evolucao(caminho_banco):
    return banco.consultar(caminho_banco, "01_evolucao_regional.sql").set_index("ano")


def test_area_e_producao_cabem_no_eixo_com_qualquer_filtro(evolucao):
    for inicio, fim in INTERVALOS:
        fig = figuras.area_e_producao(evolucao.loc[inicio:fim], "título")
        for ax in fig.axes:
            conferir_eixo(ax)
        plt.close(fig)


@pytest.mark.parametrize("municipio", ["Novo Horizonte", "José Bonifácio", "Riolândia"])
def test_municipio_cabe_no_eixo_com_qualquer_filtro(caminho_banco, evolucao, municipio):
    series = banco.consultar(caminho_banco, "06_series_municipais.sql")
    serie_completa = series[series["municipio"] == municipio].set_index("ano")
    for inicio, fim in INTERVALOS_MUNICIPIO:
        regiao = evolucao.loc[inicio:fim]
        serie = serie_completa.reindex(regiao.index)
        fig = figuras.municipio_vs_regiao(serie, regiao["rendimento_t_ha"], "título")
        # Área e produção; o rendimento usa a escala automática.
        for ax in fig.axes[:2]:
            conferir_eixo(ax)
        plt.close(fig)


def caixas_dos_rotulos(fig: Figure) -> list:
    """Rótulos desenhados: os de marcas fora dos limites do eixo não aparecem."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    caixas = []
    for ax in fig.axes:
        x_min, x_max = sorted(ax.get_xlim())
        y_min, y_max = sorted(ax.get_ylim())
        for rotulo in ax.get_xticklabels():
            if rotulo.get_text() and x_min <= rotulo.get_position()[0] <= x_max:
                caixas.append((ax, rotulo, rotulo.get_window_extent(renderer)))
        for rotulo in ax.get_yticklabels():
            if rotulo.get_text() and y_min <= rotulo.get_position()[1] <= y_max:
                caixas.append((ax, rotulo, rotulo.get_window_extent(renderer)))
    return caixas


@pytest.mark.parametrize("intervalo", [(2001, 2025), (2010, 2020), (2001, 2003)])
def test_rotulos_dos_eixos_nao_se_sobrepoem_nem_saem_da_figura(evolucao, intervalo):
    inicio, fim = intervalo
    fig = figuras.area_e_producao(evolucao.loc[inicio:fim], "título")
    caixas = caixas_dos_rotulos(fig)
    limite = fig.bbox
    for _, rotulo, caixa in caixas:
        assert limite.x0 <= caixa.x0 and caixa.x1 <= limite.x1, rotulo.get_text()
        assert limite.y0 <= caixa.y0 and caixa.y1 <= limite.y1, rotulo.get_text()
    for i, (ax_a, rotulo_a, caixa_a) in enumerate(caixas):
        for ax_b, rotulo_b, caixa_b in caixas[i + 1:]:
            if ax_a is ax_b:
                assert not caixa_a.overlaps(caixa_b), (rotulo_a.get_text(), rotulo_b.get_text())
    plt.close(fig)


def test_ler_data_coleta(tmp_path):
    (tmp_path / "LEIAME.md").write_text(
        "# Dados brutos\n\nColeta realizada em 2026-12-16 por `python -m src.coleta`.\n",
        encoding="utf-8",
    )
    assert coleta.ler_data_coleta(tmp_path) == date(2026, 12, 16)
