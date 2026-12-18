"""Dashboard do panorama da cana-de-açúcar no Noroeste Paulista.

Executar a partir da raiz do projeto: streamlit run app/app.py
"""

import sys
from collections.abc import Callable
from pathlib import Path

# O Streamlit põe no caminho de importação só a pasta do script (app/).
RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import geopandas as gpd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from src import banco, coleta, config, figuras, graficos, malha  # noqa: E402

BANCO = config.DIR_TRATADOS / config.ARQUIVO_BANCO

VERSOES_RENDIMENTO = {
    "Comparar as duas versões": ("todos", "sem_alerta"),
    "Todos os município-anos": ("todos",),
    "Sem os casos com alerta de rendimento": ("sem_alerta",),
}
VERSOES_QUEDAS = {
    "Comparar as duas versões": ("todos", "sem_marcacoes"),
    "Todos os pares de anos": ("todos",),
    "Sem os pares marcados": ("sem_marcacoes",),
}


@st.cache_resource
def garantir_banco() -> Path:
    # O banco não é versionado (decisão 013). Se faltar, é recriado do CSV
    # tratado, que está no repositório; nada é baixado.
    if not BANCO.exists():
        banco.executar()
    return BANCO


@st.cache_data
def consultar(arquivo_sql: str) -> pd.DataFrame:
    return banco.consultar(garantir_banco(), arquivo_sql)


@st.cache_resource
def carregar_mapa() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    return figuras.preparar_mapa(malha.carregar_malha(), consultar("03_crescimento.sql"))


def titulo_ou_descricao(funcao: Callable[..., str], dados, descricao: str) -> str:
    """Título com a conclusão, se ela vale para o recorte exibido; senão, descritivo."""
    try:
        return funcao(dados)
    except (figuras.ConclusaoNaoSustentada, KeyError):
        return descricao


def mostrar(fig: Figure) -> None:
    st.pyplot(fig)
    plt.close(fig)


def secao_evolucao(evolucao: pd.DataFrame, periodo: str) -> None:
    st.header("1. Evolução da área, da produção e do rendimento")
    st.write("Como evoluíram área colhida, produção e produtividade da cana na região?")
    mostrar(figuras.area_e_producao(evolucao, titulo_ou_descricao(
        figuras.titulo_area_producao, evolucao,
        f"Área colhida e produção da região, {periodo}")))

    escolha = st.radio("Versão do rendimento", list(VERSOES_RENDIMENTO), horizontal=True,
                       key="versao_rendimento",
                       help="Alerta de rendimento: município-ano com rendimento abaixo da metade "
                            "ou acima do dobro da mediana do próprio município (decisão 008).")
    mostrar(figuras.rendimento_regiao(
        figuras.rendimento_por_versao(evolucao),
        titulo_ou_descricao(figuras.titulo_rendimento, evolucao,
                            f"Rendimento da região, {periodo}"),
        VERSOES_RENDIMENTO[escolha],
    ))

    regiao, entorno = carregar_mapa()
    mostrar(figuras.mapa_area_colhida(regiao, entorno, figuras.titulo_mapa(regiao)))
    st.caption("O mapa usa a média de 2023–2025 e não muda com o intervalo de anos.")


def secao_municipio(series: pd.DataFrame, evolucao: pd.DataFrame, periodo: str,
                    padrao: str) -> None:
    st.header("Um município comparado com a região")
    nomes = sorted(series["municipio"].unique())
    nome = st.selectbox("Município", nomes, index=nomes.index(padrao))
    excluir = st.checkbox("Excluir os anos com alerta de rendimento", value=False,
                          help="No município, o rendimento desses anos sai do gráfico; na "
                               "região, usa-se o rendimento sem os casos com alerta.")
    serie = series[series["municipio"] == nome].set_index("ano").reindex(evolucao.index)
    rendimento_regiao = evolucao["rendimento_t_ha"]
    if excluir:
        serie = serie.assign(rendimento_t_ha=serie["rendimento_t_ha"].where(
            serie["alerta_rendimento"] == 0))
        rendimento_regiao = evolucao["rendimento_sem_alerta_t_ha"]
    mostrar(figuras.municipio_vs_regiao(
        serie, rendimento_regiao, f"{nome}: área, produção e rendimento, {periodo}"))

    tabela = serie.assign(
        participacao_area_pct=100 * serie["area_colhida_ha"] / evolucao["area_colhida_ha"],
        participacao_producao_pct=100 * serie["producao_t"] / evolucao["producao_t"],
    ).reset_index()
    colunas = ["ano", "area_colhida_ha", "producao_t", "rendimento_t_ha",
               "participacao_area_pct", "participacao_producao_pct",
               "alerta_rendimento", "repete_ano_anterior", "zero_intermitente"]
    with st.expander("Dados do município"):
        st.dataframe(graficos.formatar_tabela(tabela[colunas], {
            "area_colhida_ha": 0, "producao_t": 0, "rendimento_t_ha": 1,
            "participacao_area_pct": 1, "participacao_producao_pct": 1,
        }), hide_index=True)


def secao_concentracao() -> None:
    st.header("2. Concentração e crescimento por município")
    st.write("Quais municípios concentram a produção e quais mais cresceram ou encolheram? "
             "Estes gráficos usam períodos fixos e não mudam com o intervalo de anos.")
    produtores = consultar("02_maiores_produtores.sql")
    mostrar(figuras.maiores_produtores(produtores, figuras.titulo_maiores_produtores(produtores)))
    crescimento = consultar("03_crescimento.sql")
    mostrar(figuras.variacao_area_municipios(crescimento,
                                             figuras.titulo_variacao_area(crescimento)))
    st.caption("A variação compara as médias de 2001–2003 e 2023–2025 (decisão 015).")


def secao_regiao_estado(inicio: int, fim: int, periodo: str) -> None:
    st.header("3. Rendimento da região e do restante do estado")
    st.write("A produtividade da região acompanha a média do estado de São Paulo?")
    comparacao = consultar("04_regiao_vs_estado.sql")
    comparacao = comparacao[comparacao["ano"].between(inicio, fim)]
    diferencas = figuras.por_versao(comparacao, "diferenca_t_ha", figuras.NOMES_COMPARACAO)

    nomes = {nome: versao for versao, nome in figuras.NOMES_COMPARACAO.items()}
    escolha = st.radio("Versão", list(nomes), horizontal=True, key="versao_comparacao",
                       help="Sem alerta de rendimento: decisão 008. Sem valores repetidos: "
                            "sem os município-anos com área e produção iguais às do ano "
                            "anterior (decisão 009). A exclusão vale para os dois grupos.")
    versao = comparacao[comparacao["versao"] == nomes[escolha]].set_index("ano")
    # O título com a conclusão é conferido nas três versões, qualquer que seja
    # a exibida.
    mostrar(figuras.regiao_vs_estado(versao, titulo_ou_descricao(
        figuras.titulo_regiao_estado, diferencas,
        f"Rendimento da região e do restante do estado, {periodo}")))
    mostrar(figuras.robustez_diferenca(diferencas, figuras.titulo_robustez(diferencas)))
    st.caption(f"Diferenças de até {config.LIMIAR_RENDIMENTO_T_HA} t/ha não são tratadas como "
               "relevantes (decisão 014).")


def secao_quedas(inicio: int, fim: int, periodo: str) -> None:
    st.header("4. Anos de queda generalizada de produtividade")
    st.write("Em quais anos houve queda generalizada de produtividade?")
    quedas = consultar("05_quedas_produtividade.sql")
    quedas = quedas[quedas["ano"].between(inicio, fim)]
    escolha = st.radio("Versão", list(VERSOES_QUEDAS), horizontal=True, key="versao_quedas",
                       help="Sem os pares marcados: sem os pares de anos com alerta de "
                            "rendimento em algum dos dois anos ou com valores repetidos do ano "
                            "anterior (decisão 016).")
    versoes = VERSOES_QUEDAS[escolha]
    proporcao = figuras.por_versao(quedas, "em_queda_pct", versoes)
    variacao = figuras.por_versao(quedas, "variacao_rendimento_regiao_t_ha", versoes)
    descricao = f"Municípios com queda de rendimento, {escolha.lower()}, {periodo}"
    # A queda só é generalizada quando passa da metade nas duas versões
    # (decisão 016); com uma versão só, o título descreve o gráfico.
    titulo = (titulo_ou_descricao(figuras.titulo_quedas, proporcao, descricao)
              if len(versoes) == 2 else descricao)
    mostrar(figuras.quedas_produtividade(proporcao, variacao, titulo))
    st.caption("Queda generalizada: mais da metade dos municípios comparados com queda de "
               f"mais de {config.LIMIAR_RENDIMENTO_T_HA} t/ha sobre o ano anterior, nas duas "
               "versões (decisão 016). Nenhuma causa é atribuída aos anos identificados.")


def rodape() -> None:
    st.divider()
    data = coleta.ler_data_coleta()
    st.caption(
        "Fonte: IBGE, Produção Agrícola Municipal (tabela 1612 do SIDRA); malha municipal "
        f"do IBGE. Dados coletados em {data:%d/%m/%Y}. Código, decisões metodológicas e "
        f"limitações dos dados: [repositório do projeto]({config.URL_REPOSITORIO})."
    )


def main() -> None:
    st.set_page_config(page_title="Cana-de-açúcar no Noroeste Paulista", layout="centered")
    st.title("Cana-de-açúcar no Noroeste Paulista")
    st.write(f"Região intermediária de {config.RECORTE_NOME} (100 municípios), "
             f"{config.ANO_INICIAL}–{config.ANO_FINAL}. Os títulos dos gráficos afirmam a "
             "conclusão quando ela vale para o recorte exibido; caso contrário, descrevem o "
             "gráfico.")

    evolucao_completa = consultar("01_evolucao_regional.sql").set_index("ano")
    inicio, fim = st.sidebar.slider(
        "Intervalo de anos", config.ANO_INICIAL, config.ANO_FINAL,
        (config.ANO_INICIAL, config.ANO_FINAL),
    )
    if fim - inicio < 2:
        st.sidebar.warning("Escolha um intervalo de pelo menos três anos.")
        st.stop()
    periodo = f"{inicio}–{fim}"
    evolucao = evolucao_completa.loc[inicio:fim]

    secao_evolucao(evolucao, periodo)
    produtores = consultar("02_maiores_produtores.sql")
    secao_municipio(consultar("06_series_municipais.sql"), evolucao, periodo,
                    padrao=produtores["municipio"].iloc[0])
    secao_concentracao()
    secao_regiao_estado(inicio, fim, periodo)
    secao_quedas(inicio, fim, periodo)
    rodape()


main()
