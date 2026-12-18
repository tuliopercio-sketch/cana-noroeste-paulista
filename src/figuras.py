"""Figuras das perguntas do projeto, usadas pelos notebooks e pelo dashboard.

Cada figura tem uma função que desenha, a partir do resultado de uma consulta
de sql/, e as que afirmam uma conclusão têm uma função que escreve o título.
A função do título confere a frase com os valores exatos (decisão 018) e
levanta ConclusaoNaoSustentada se ela deixar de valer, em vez de publicar um
título falso.
"""

from collections.abc import Iterable, Sequence

import geopandas as gpd
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from src import config, graficos
from src.graficos import CORES, formatar_numero as fmt

LIMIAR_T_HA = config.LIMIAR_RENDIMENTO_T_HA
LIMIAR_PCT = config.LIMIAR_QUEDA_PCT

# Nomes das versões nas legendas, em linguagem simples: as figuras também
# aparecem no dashboard. "Rendimento implausível" é o alerta da decisão 008;
# "valor repetido", a marcação da decisão 009.
NOMES_RENDIMENTO = {
    "todos": "Todos os dados",
    "sem_alerta": "Sem rendimentos implausíveis",
}
NOMES_COMPARACAO = {
    "todos": "Todos os dados",
    "sem_alerta": "Sem rendimentos implausíveis",
    "sem_repeticao": "Sem valores repetidos",
}
NOMES_QUEDAS = {
    "todos": "Todos os dados",
    "sem_marcacoes": "Sem valores implausíveis ou repetidos",
}

CORES_VERSOES = {
    "todos": CORES["regiao"],
    "sem_alerta": CORES["versao_2"],
    "sem_repeticao": CORES["versao_3"],
    "sem_marcacoes": CORES["versao_2"],
}

FONTE_MAPA = "Fonte: IBGE/PAM, tabela 1612; malha municipal do IBGE. Elaboração própria."
LIMITES_MAPA = [0, 2_500, 5_000, 10_000, 20_000, float("inf")]
ROTULOS_MAPA = ["Até 2.500 ha", "2.500 a 5.000 ha", "5.000 a 10.000 ha",
                "10.000 a 20.000 ha", "Mais de 20.000 ha"]


class ConclusaoNaoSustentada(ValueError):
    """O dado recebido não sustenta a frase do título."""


def exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise ConclusaoNaoSustentada(mensagem)


def listar(itens: Iterable) -> str:
    itens = [str(i) for i in itens]
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]


def por_versao(consulta: pd.DataFrame, coluna: str, versoes: Iterable[str]) -> pd.DataFrame:
    """Uma coluna por versão, uma linha por ano."""
    largo = consulta.pivot(index="ano", columns="versao", values=coluna)
    return largo[list(versoes)].rename_axis(columns=None)


# Pergunta 1: evolução regional ---------------------------------------------

def rendimento_por_versao(evolucao: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "todos": evolucao["rendimento_t_ha"],
        "sem_alerta": evolucao["rendimento_sem_alerta_t_ha"],
    })


def titulo_area_producao(evolucao: pd.DataFrame) -> str:
    area = evolucao["area_colhida_ha"]
    inicio, fim = area.index.min(), area.index.max()
    exigir(area[fim] / area[inicio] > 4, "a área colhida não mais que quadruplicou")
    parcela = 100 * (area[2010] - area[2005]) / (area[fim] - area[inicio])
    return (f"A área de cana mais que quadruplicou, e {fmt(parcela)}% da expansão "
            "ocorreu entre 2005 e 2010")


def area_e_producao(evolucao: pd.DataFrame, titulo: str,
                    figsize: tuple[float, float] = graficos.TAMANHO) -> Figure:
    fig, (ax_area, ax_producao) = graficos.novo_grafico(1, 2, sharex=True, figsize=figsize)
    ax_area.plot(evolucao.index, evolucao["area_colhida_ha"] / 1e3, color=CORES["regiao"])
    ax_area.set_title("Área colhida (mil ha)")
    ax_producao.plot(evolucao.index, evolucao["producao_t"] / 1e6, color=CORES["regiao"])
    ax_producao.set_title("Produção (milhões de t)")
    for ax in (ax_area, ax_producao):
        graficos.eixo_y_desde_zero(ax)
        graficos.eixo_brasileiro(ax)
        graficos.eixo_x_anos(ax)
    graficos.finalizar(fig, titulo)
    return fig


def titulo_rendimento(evolucao: pd.DataFrame) -> str:
    area = evolucao["area_colhida_ha"]
    inicio, fim = area.index.min(), area.index.max()
    razao_area = area[fim] / area[inicio]
    exigir(razao_area > 4, "a área colhida não mais que quadruplicou")
    # A frase precisa valer com e sem os casos com alerta de rendimento.
    for versao, rendimento in rendimento_por_versao(evolucao).items():
        exigir(rendimento[fim] / rendimento[inicio] < razao_area,
               f"o rendimento ({versao}) cresceu tanto quanto a área")
    return "A área mais que quadruplicou, mas o rendimento por hectare não acompanhou"


def rendimento_regiao(
    rendimentos: pd.DataFrame, titulo: str, versoes: Sequence[str] = ("todos", "sem_alerta"),
    figsize: tuple[float, float] = graficos.TAMANHO,
) -> Figure:
    """rendimentos: saída de rendimento_por_versao, possivelmente recortada por ano."""
    fig, ax = graficos.novo_grafico(figsize=figsize)
    # Com as duas versões, a sem alertas fica por baixo e mais larga: só
    # aparece onde difere da outra.
    for versao in sorted(versoes, key=lambda v: v == "todos"):
        largura = 2.5 if versao != "todos" and len(versoes) > 1 else 1.8
        ax.plot(rendimentos.index, rendimentos[versao], color=CORES_VERSOES[versao],
                linewidth=largura, label=NOMES_RENDIMENTO[versao])
    destacada = rendimentos["todos" if "todos" in versoes else versoes[0]]
    ano_minimo = destacada.idxmin()
    ax.scatter([ano_minimo], [destacada[ano_minimo]], s=45, color=CORES_VERSOES[destacada.name],
               edgecolor="white", linewidth=1.5, zorder=3)
    ax.annotate(
        f"{ano_minimo}: menor valor do período,\n{fmt(destacada[ano_minimo], 1)} t/ha",
        xy=(ano_minimo, destacada[ano_minimo]), xytext=(8, -6), textcoords="offset points",
        va="top", fontsize=9, color=CORES["texto_secundario"],
    )
    ax.set_ylabel("t/ha")
    ax.set_ylim(60, 95)
    graficos.eixo_brasileiro(ax)
    graficos.eixo_x_anos(ax)
    if len(versoes) > 1:
        ax.legend(loc="lower left", reverse=True)
    graficos.finalizar(fig, titulo)
    return fig


def preparar_mapa(
    malha: gpd.GeoDataFrame, crescimento: pd.DataFrame
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Municípios da região com classe e cor da área média de 2023–2025, e o entorno."""
    # Projeção policônica (SIRGAS 2000), adequada para mapas do Brasil.
    malha = malha.to_crs(5880)
    regiao = malha.merge(
        crescimento[["cod_municipio", "municipio", "area_media_2023_2025_ha"]], on="cod_municipio"
    )
    entorno = malha[~malha["cod_municipio"].isin(regiao["cod_municipio"])]
    # Área zero fica fora das classes e aparece em cinza.
    regiao["classe"] = pd.cut(regiao["area_media_2023_2025_ha"], LIMITES_MAPA, labels=ROTULOS_MAPA)
    regiao["cor"] = (regiao["classe"].map(dict(zip(ROTULOS_MAPA, graficos.RAMPA_AZUL)))
                     .astype(object).fillna(CORES["sem_dado"]))
    return regiao, entorno


def municipios_com_metade_da_area(regiao: pd.DataFrame) -> int:
    ordenada = regiao["area_media_2023_2025_ha"].sort_values(ascending=False)
    return int((ordenada.cumsum() / ordenada.sum() < 0.5).sum()) + 1


def titulo_mapa(regiao: pd.DataFrame) -> str:
    return (f"{municipios_com_metade_da_area(regiao)} dos {len(regiao)} municípios concentram "
            "metade da área colhida da região em 2023–2025")


def mapa_area_colhida(regiao: gpd.GeoDataFrame, entorno: gpd.GeoDataFrame, titulo: str,
                      figsize: tuple[float, float] = (8, 6.6)) -> Figure:
    fig, ax = graficos.novo_grafico(figsize=figsize)
    entorno.plot(ax=ax, color="#f6f6f6", edgecolor="white", linewidth=0.4)
    regiao.plot(ax=ax, color=regiao["cor"], edgecolor="white", linewidth=0.4)
    xmin, ymin, xmax, ymax = regiao.total_bounds
    margem = 12_000
    ax.set_xlim(xmin - margem, xmax + margem)
    ax.set_ylim(ymin - margem, ymax + margem)
    ax.set_axis_off()
    legenda = [Patch(color=c, label=r) for c, r in zip(graficos.RAMPA_AZUL, ROTULOS_MAPA)]
    legenda.append(Patch(color=CORES["sem_dado"], label="Sem área colhida"))
    ax.legend(handles=legenda, title="Área colhida, média 2023–2025",
              loc="lower left", title_fontsize=9, alignment="left")
    graficos.finalizar(fig, titulo, fonte=FONTE_MAPA)
    return fig


# Pergunta 2: concentração e crescimento ------------------------------------

def titulo_maiores_produtores(produtores: pd.DataFrame) -> str:
    # A consulta traz os dez maiores, então o máximo aqui é o máximo da região.
    exigir(produtores["participacao_pct"].max() < 5, "um município passa de 5% da produção")
    ano = int(produtores["ano"].iloc[0])
    return f"Produção distribuída: em {ano}, nenhum município passa de 5% da região"


def maiores_produtores(produtores: pd.DataFrame, titulo: str,
                       figsize: tuple[float, float] = graficos.TAMANHO) -> Figure:
    ano = int(produtores["ano"].iloc[0])
    rotulos = produtores["municipio"] + produtores["repete_ano_anterior"].map({1: " *", 0: ""})
    fig, ax = graficos.novo_grafico(figsize=figsize)
    ax.barh(rotulos[::-1], produtores["producao_t"][::-1] / 1e6, color=CORES["regiao"], height=0.6)
    for posicao, (producao, parcela) in enumerate(
        zip(produtores["producao_t"][::-1], produtores["participacao_pct"][::-1])
    ):
        ax.text(producao / 1e6 + 0.05, posicao, f"{fmt(parcela, 1)}%", va="center",
                fontsize=9, color=CORES["texto_secundario"])
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlabel(f"Produção em {ano} (milhões de t); rótulo: participação na produção da região")
    graficos.eixo_brasileiro(ax, "x", 1)
    graficos.finalizar(
        fig, titulo,
        fonte="* Área e produção iguais às do ano anterior.\n"
              + graficos.FONTE_PAM,
    )
    return fig


def destaque_variacao(crescimento: pd.DataFrame) -> pd.DataFrame:
    """Os dez maiores aumentos de área e todas as reduções."""
    return pd.concat([crescimento.head(10), crescimento[crescimento["variacao_ha"] < 0]])


def titulo_variacao_area(crescimento: pd.DataFrame) -> str:
    n_aumento = int((crescimento["variacao_ha"] > 0).sum())
    n_queda = int((crescimento["variacao_ha"] < 0).sum())
    return f"{n_aumento} dos {len(crescimento)} municípios ampliaram a área colhida; {n_queda} reduziram"


def variacao_area_municipios(crescimento: pd.DataFrame, titulo: str) -> Figure:
    destaque = destaque_variacao(crescimento)
    fig, ax = graficos.novo_grafico(figsize=(8, 5.8))
    valores = destaque["variacao_ha"][::-1] / 1e3
    cores = [CORES["aumento"] if v > 0 else CORES["queda"] for v in valores]
    ax.barh(destaque["municipio"][::-1], valores, color=cores, height=0.6)
    ax.axvline(0, color=CORES["eixo"], linewidth=0.8)
    for posicao, valor in enumerate(valores):
        deslocamento, alinhamento = (0.4, "left") if valor > 0 else (-0.4, "right")
        ax.text(valor + deslocamento, posicao, fmt(valor, 1), va="center", ha=alinhamento,
                fontsize=9, color=CORES["texto_secundario"])
    ax.set_xlim(-6, 40)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_title("Dez maiores aumentos e todas as reduções")
    ax.set_xlabel("Variação da área colhida média de 2001–2003 para 2023–2025 (mil ha)")
    graficos.eixo_brasileiro(ax, "x")
    graficos.finalizar(fig, titulo)
    return fig


# Pergunta 3: região e restante do estado ------------------------------------

def titulo_regiao_estado(diferencas: pd.DataFrame, desde: int = 2022) -> str:
    """diferencas: uma coluna por versão. A frase precisa valer em todas."""
    recentes = diferencas.loc[desde:]
    exigir(desde in diferencas.index, f"não há dados de {desde}")
    exigir((recentes > LIMIAR_T_HA).all().all(),
           f"a diferença não passou de {LIMIAR_T_HA} t/ha em todos os anos desde {desde}")
    return f"Desde {desde}, a região rende consistentemente mais que o restante do estado"


def regiao_vs_estado(rendimentos: pd.DataFrame, titulo: str) -> Figure:
    """rendimentos: uma versão da consulta 04, indexada por ano."""
    fig, ax = graficos.novo_grafico()
    ax.plot(rendimentos.index, rendimentos["rendimento_restante_t_ha"], color=CORES["contexto"],
            label="Restante do estado")
    ax.plot(rendimentos.index, rendimentos["rendimento_regiao_t_ha"], color=CORES["regiao"],
            label="Região")
    ax.set_ylabel("t/ha")
    ax.set_ylim(60, 95)
    graficos.eixo_brasileiro(ax)
    graficos.eixo_x_anos(ax)
    ax.legend(loc="lower left", reverse=True)
    graficos.finalizar(fig, titulo)
    return fig


def titulo_robustez(diferencas: pd.DataFrame) -> str:
    contagem = (diferencas > LIMIAR_T_HA).sum()
    if contagem.min() == contagem.max():
        quantos = f"{contagem.min()}"
    else:
        quantos = f"{contagem.min()} a {contagem.max()}"
    sufixo = ", conforme a versão" if len(diferencas.columns) > 1 else ""
    return (f"A diferença passa de {LIMIAR_T_HA} t/ha em {quantos} "
            f"dos {len(diferencas)} anos{sufixo}")


def robustez_diferenca(diferencas: pd.DataFrame, titulo: str) -> Figure:
    contagem = (diferencas > LIMIAR_T_HA).sum()
    ultimo = diferencas.index.max()
    fig, ax = graficos.novo_grafico()
    ax.axhspan(-LIMIAR_T_HA, LIMIAR_T_HA, color=CORES["fundo_neutro"], linewidth=0)
    ax.axhline(0, color=CORES["eixo"], linewidth=0.8)
    ax.text(ultimo + 0.3, 0, f"faixa de ±{LIMIAR_T_HA} t/ha,\nnão relevante",
            va="center", fontsize=8, color=CORES["texto_secundario"])
    for versao in diferencas.columns:
        ax.plot(diferencas.index, diferencas[versao], color=CORES_VERSOES[versao],
                linewidth=2.0 if versao == "todos" else 1.5,
                label=f"{NOMES_COMPARACAO[versao]}: {contagem[versao]} anos acima de {LIMIAR_T_HA} t/ha")
    ax.set_ylabel("Região menos restante do estado (t/ha)")
    ax.set_xlim(right=ultimo + 3.5)
    marcas = [ano for ano in diferencas.index if ano % 5 == 0]
    # Num intervalo curto pode não haver dois anos múltiplos de 5.
    ax.set_xticks(marcas if len(marcas) >= 2 else diferencas.index)
    graficos.eixo_brasileiro(ax)
    ax.legend(loc="upper left")
    graficos.finalizar(fig, titulo)
    return fig


# Pergunta 4: quedas de produtividade ----------------------------------------

def anos_de_queda(proporcao: pd.DataFrame) -> list[int]:
    """Anos acima do limiar em todas as versões recebidas (decisão 016)."""
    return [int(ano) for ano in proporcao.index[(proporcao > LIMIAR_PCT).all(axis=1)]]


def titulo_quedas(proporcao: pd.DataFrame) -> str:
    anos = anos_de_queda(proporcao)
    exigir(len(anos) > 0, "nenhum ano passou da metade dos municípios em queda")
    return f"Queda de rendimento atingiu mais da metade dos municípios em {listar(anos)}"


def quedas_produtividade(proporcao: pd.DataFrame, variacao: pd.DataFrame, titulo: str,
                         figsize: tuple[float, float] = (8, 6.6)) -> Figure:
    """proporcao e variacao: uma coluna por versão da consulta 05."""
    fig, (ax_proporcao, ax_variacao) = graficos.novo_grafico(
        2, 1, sharex=True, figsize=figsize, height_ratios=[3, 2]
    )
    for versao in proporcao.columns:
        ax_proporcao.plot(proporcao.index, proporcao[versao], color=CORES_VERSOES[versao],
                          marker="o", markersize=5, markeredgecolor="white",
                          markeredgewidth=1, label=NOMES_QUEDAS[versao])
    ax_proporcao.axhline(LIMIAR_PCT, color=CORES["texto_secundario"], linewidth=0.8)
    ax_proporcao.text(proporcao.index.min(), LIMIAR_PCT + 2, "metade dos municípios",
                      fontsize=8, color=CORES["texto_secundario"])
    ax_proporcao.set_ylim(0, 100)
    ax_proporcao.set_ylabel("% dos municípios")
    ax_proporcao.set_title("Municípios com queda de rendimento de mais de 2 t/ha sobre o ano anterior")
    if len(proporcao.columns) > 1:
        ax_proporcao.legend(loc="upper left", ncols=2)

    largura = 0.76 / len(variacao.columns)
    inicio = -largura * (len(variacao.columns) - 1) / 2
    for i, versao in enumerate(variacao.columns):
        ax_variacao.bar(variacao.index + inicio + i * largura, variacao[versao], width=largura,
                        color=CORES_VERSOES[versao], label=NOMES_QUEDAS[versao])
    ax_variacao.axhline(0, color=CORES["eixo"], linewidth=0.8)
    ax_variacao.set_ylabel("t/ha")
    ax_variacao.set_title("Variação do rendimento dos municípios comparados sobre o ano anterior")
    for ax in (ax_proporcao, ax_variacao):
        graficos.eixo_brasileiro(ax)
        graficos.eixo_x_anos(ax)
    graficos.finalizar(fig, titulo)
    return fig


# Dashboard: um município comparado com a região -----------------------------

def municipio_vs_regiao(serie: pd.DataFrame, rendimento_regiao: pd.Series, titulo: str,
                        figsize: tuple[float, float] = (8, 6.6)) -> Figure:
    """serie: consulta 06 filtrada para um município, indexada por ano."""
    fig, (ax_area, ax_producao, ax_rendimento) = graficos.novo_grafico(3, 1, sharex=True,
                                                                       figsize=figsize)
    ax_area.plot(serie.index, serie["area_colhida_ha"] / 1e3, color=CORES["regiao"])
    ax_area.set_title("Área colhida (mil ha)")
    ax_producao.plot(serie.index, serie["producao_t"] / 1e6, color=CORES["regiao"])
    ax_producao.set_title("Produção (milhões de t)")
    ax_rendimento.plot(rendimento_regiao.index, rendimento_regiao, color=CORES["contexto"],
                       label="Região")
    ax_rendimento.plot(serie.index, serie["rendimento_t_ha"], color=CORES["regiao"],
                       label="Município")
    ax_rendimento.set_title("Rendimento (t/ha)")
    # Legenda na linha do título, à direita: dentro do gráfico, cobria as
    # linhas em alguns municípios.
    ax_rendimento.legend(loc="lower right", bbox_to_anchor=(1, 1), ncols=2, reverse=True,
                         borderaxespad=0.2)
    for ax in (ax_area, ax_producao):
        graficos.eixo_y_desde_zero(ax)
    graficos.eixo_brasileiro(ax_area)
    graficos.eixo_brasileiro(ax_producao, casas=1)
    graficos.eixo_brasileiro(ax_rendimento)
    graficos.eixo_x_anos(ax_rendimento)
    graficos.finalizar(fig, titulo)
    return fig
