"""Dashboard do panorama da cana-de-açúcar no Noroeste Paulista.

Executar a partir da raiz do projeto: streamlit run app/app.py

Os números do texto são calculados a cada execução a partir das consultas de
sql/; nenhum é escrito à mão.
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
from src.graficos import formatar_numero as fmt  # noqa: E402

BANCO = config.DIR_TRATADOS / config.ARQUIVO_BANCO
LIMIAR = config.LIMIAR_RENDIMENTO_T_HA
LARGURA_INTEIRA = (12, 4.2)
URL_SIDRA = "https://sidra.ibge.gov.br/tabela/1612"
URL_DECISOES = f"{config.URL_REPOSITORIO}/blob/main/docs/decisoes.md"
URL_LIMITACOES = f"{config.URL_REPOSITORIO}#limitações-dos-dados"
DEFINICAO_IMPLAUSIVEL = ("Rendimento abaixo da metade ou acima do dobro da mediana do próprio "
                         "município. Esses valores ficam nos gráficos por padrão.")
DEFINICAO_REPETIDO = ("Área e produção idênticas às do ano anterior, o que sugere estimativa "
                      "repetida pelo informante.")


# Dados ----------------------------------------------------------------------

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


# Apoio ----------------------------------------------------------------------

def titulo_ou_descricao(funcao: Callable[..., str], dados, descricao: str) -> str:
    """Título com a conclusão, se ela vale para o recorte exibido; senão, descritivo."""
    try:
        return funcao(dados)
    except (figuras.ConclusaoNaoSustentada, KeyError):
        return descricao


def variacao_em_palavras(inicial: float, final: float) -> str:
    razao = final / inicial
    for vezes, palavra in ((4, "quadruplicou"), (3, "triplicou"), (2, "dobrou")):
        if razao > vezes:
            return f"mais que {palavra}"
    if razao >= 1:
        return f"cresceu {fmt(100 * (razao - 1), 1)}%"
    return f"caiu {fmt(100 * (1 - razao), 1)}%"


def mostrar(fig: Figure) -> None:
    st.pyplot(fig)
    plt.close(fig)


def pergunta(texto: str, resposta: str) -> None:
    st.subheader(texto)
    st.markdown(resposta)


def tabela(dados: pd.DataFrame, casas: dict[str, int], arquivo: str,
           titulo: str | None = None) -> None:
    """Tabela formatada para leitura; o CSV leva os números sem arredondar (decisão 018)."""
    if titulo:
        st.markdown(f"**{titulo}**")
    st.dataframe(graficos.formatar_tabela(dados, casas), hide_index=True)
    st.download_button("Baixar CSV", dados.to_csv(index=False).encode("utf-8"),
                       file_name=f"{arquivo.replace('–', '_')}.csv", mime="text/csv",
                       key=f"csv_{arquivo}")


def escolher_versao(rotulo: str, opcoes: dict[str, str], chave: str, ajuda: str) -> str:
    """Rádio de versões; opcoes vai da versão (valor estável) ao rótulo exibido."""
    return st.radio(rotulo, list(opcoes), format_func=opcoes.get, key=chave, help=ajuda)


# Topo -----------------------------------------------------------------------

def filtros(nomes_municipios: list[str], padrao: str) -> tuple[int, int, str]:
    col_titulo, col_anos, col_municipio = st.columns([5, 3, 2], vertical_alignment="bottom")
    col_titulo.title("Cana-de-açúcar no Noroeste Paulista")
    inicio, fim = col_anos.slider("Intervalo de anos", config.ANO_INICIAL, config.ANO_FINAL,
                                  (config.ANO_INICIAL, config.ANO_FINAL))
    municipio = col_municipio.selectbox("Município (aba Municípios)", nomes_municipios,
                                        index=nomes_municipios.index(padrao))
    return inicio, fim, municipio


def resumo(evolucao: pd.DataFrame, inicio: int, fim: int, n_municipios: int) -> None:
    primeiro, ultimo = evolucao.loc[inicio], evolucao.loc[fim]
    area_0, area_1 = primeiro["area_colhida_ha"], ultimo["area_colhida_ha"]
    rend_0, rend_1 = primeiro["rendimento_t_ha"], ultimo["rendimento_t_ha"]
    st.markdown(
        f"De {inicio} a {fim}, a área colhida de cana nos {n_municipios} municípios "
        f"da região intermediária de {config.RECORTE_NOME} "
        f"{variacao_em_palavras(area_0, area_1)}, de {fmt(area_0 / 1e3)} mil para "
        f"{fmt(area_1 / 1e3)} mil ha; o rendimento por hectare "
        f"{variacao_em_palavras(rend_0, rend_1)}, de {fmt(rend_0, 1)} para {fmt(rend_1, 1)} t/ha."
    )
    variacao_area = 100 * (area_1 / area_0 - 1)
    colunas = st.columns(4)
    colunas[0].metric(f"Área colhida em {fim}", f"{fmt(area_1 / 1e3)} mil ha")
    colunas[1].metric(f"Produção em {fim}", f"{fmt(ultimo['producao_t'] / 1e6, 1)} milhões de t")
    colunas[2].metric(f"Rendimento em {fim}", f"{fmt(rend_1, 1)} t/ha")
    colunas[3].metric(f"Área colhida, {fim} contra {inicio}",
                      f"{'+' if variacao_area > 0 else ''}{fmt(variacao_area, 1)}%")


# Abas -----------------------------------------------------------------------

def aba_visao_geral(evolucao: pd.DataFrame, periodo: str) -> None:
    producao = evolucao["producao_t"]
    rendimento = evolucao["rendimento_t_ha"]
    inicio, fim = evolucao.index.min(), evolucao.index.max()
    pergunta(
        "Como evoluíram área colhida, produção e produtividade da cana na região?",
        f"A produção {variacao_em_palavras(producao[inicio], producao[fim])}, de "
        f"{fmt(producao[inicio] / 1e6, 1)} para {fmt(producao[fim] / 1e6, 1)} milhões de t, e o "
        f"rendimento oscilou entre {fmt(rendimento.min(), 1)} t/ha ({rendimento.idxmin()}) e "
        f"{fmt(rendimento.max(), 1)} t/ha ({rendimento.idxmax()}).",
    )
    graficos_aba = st.container()

    with st.expander("Ver tabela"):
        tabela_aba = st.container()
    with st.expander("Ajustes metodológicos"):
        n = int(evolucao["casos_alerta"].sum())
        opcoes = {"todos": "Todos os dados"}
        if n:
            opcoes |= {"sem_alerta": f"Excluindo {n} valores de rendimento implausíveis",
                       "comparar": "Comparar as duas versões"}
        escolha = escolher_versao("Rendimento da região", opcoes, "versao_rendimento",
                                  DEFINICAO_IMPLAUSIVEL)
        st.caption("Área e produção não mudam: o ajuste vale só para o rendimento."
                   + ("" if n else " Não há valores implausíveis no período."))
    versoes = ("todos", "sem_alerta") if escolha == "comparar" else (escolha,)

    with graficos_aba:
        mostrar(figuras.area_e_producao(evolucao, titulo_ou_descricao(
            figuras.titulo_area_producao, evolucao,
            f"Área colhida e produção da região, {periodo}"), figsize=LARGURA_INTEIRA))
        mostrar(figuras.rendimento_regiao(
            figuras.rendimento_por_versao(evolucao),
            titulo_ou_descricao(figuras.titulo_rendimento, evolucao,
                                f"Rendimento da região, {periodo}"),
            versoes, figsize=LARGURA_INTEIRA,
        ))

    dados = pd.DataFrame({
        "Ano": evolucao.index,
        "Área colhida (ha)": evolucao["area_colhida_ha"].to_numpy(),
        "Produção (t)": producao.to_numpy(),
        "Rendimento, todos os dados (t/ha)": rendimento.to_numpy(),
        "Rendimento, sem valores implausíveis (t/ha)":
            evolucao["rendimento_sem_alerta_t_ha"].to_numpy(),
    })
    if "todos" not in versoes:
        dados = dados.drop(columns="Rendimento, todos os dados (t/ha)")
    if "sem_alerta" not in versoes:
        dados = dados.drop(columns="Rendimento, sem valores implausíveis (t/ha)")
    with tabela_aba:
        tabela(dados, {coluna: (0 if "(t/ha)" not in coluna else 1)
                       for coluna in dados.columns if coluna != "Ano"},
               f"evolucao_regional_{periodo}")


def aba_municipios(series: pd.DataFrame, evolucao: pd.DataFrame, nome: str,
                   periodo: str) -> None:
    produtores = consultar("02_maiores_produtores.sql")
    crescimento = consultar("03_crescimento.sql")
    regiao_mapa, entorno = carregar_mapa()
    ano = int(produtores["ano"].iloc[0])
    maior = produtores.iloc[0]
    n_aumento = int((crescimento["variacao_ha"] > 0).sum())
    pergunta(
        "Quais municípios concentram a produção e quais mais cresceram ou encolheram?",
        f"Em {ano}, o maior produtor, {maior['municipio']}, teve "
        f"{fmt(maior['participacao_pct'], 1)}% da produção da região. Na média de 2023–2025, "
        f"{figuras.municipios_com_metade_da_area(regiao_mapa)} dos {len(crescimento)} municípios "
        f"concentram metade da área colhida, e {n_aumento} ampliaram a área desde 2001–2003.",
    )
    st.caption(f"Os três primeiros gráficos usam períodos fixos e não mudam com o intervalo de "
               f"anos; o de {nome} segue o intervalo escolhido.")
    linha_1 = st.columns(2)
    linha_2 = st.columns(2)

    serie = series[series["municipio"] == nome].set_index("ano").reindex(evolucao.index)
    with st.expander("Ver tabela"):
        tabela_aba = st.container()
    with st.expander("Ajustes metodológicos"):
        n = int(serie["alerta_rendimento"].sum())
        opcoes = {"todos": "Todos os dados"}
        if n:
            opcoes["sem_alerta"] = (f"Excluindo {n} {'valor' if n == 1 else 'valores'} de "
                                    "rendimento implausível" + ("" if n == 1 else "s"))
        escolha = escolher_versao(f"Rendimento de {nome}", opcoes, "versao_municipio",
                                  DEFINICAO_IMPLAUSIVEL)
        st.caption("Com a exclusão, a região é comparada também sem os valores implausíveis. "
                   "Os demais gráficos da aba não usam o rendimento."
                   + ("" if n else f" Não há valores implausíveis de {nome} no período."))

    rendimento_regiao = evolucao["rendimento_t_ha"]
    if escolha == "sem_alerta":
        serie = serie.assign(rendimento_t_ha=serie["rendimento_t_ha"].where(
            serie["alerta_rendimento"] == 0))
        rendimento_regiao = evolucao["rendimento_sem_alerta_t_ha"]

    with linha_1[0]:
        # Mesma altura do gráfico ao lado.
        mostrar(figuras.maiores_produtores(
            produtores, figuras.titulo_maiores_produtores(produtores), figsize=(8, 5.8)))
    with linha_1[1]:
        mostrar(figuras.variacao_area_municipios(crescimento,
                                                 figuras.titulo_variacao_area(crescimento)))
    with linha_2[0]:
        mostrar(figuras.mapa_area_colhida(regiao_mapa, entorno, figuras.titulo_mapa(regiao_mapa)))
    with linha_2[1]:
        mostrar(figuras.municipio_vs_regiao(serie, rendimento_regiao,
                                            f"{nome} e a região, {periodo}"))

    marcacoes = {"alerta_rendimento": "rendimento implausível",
                 "repete_ano_anterior": "repete o ano anterior",
                 "zero_intermitente": "zero no meio da série"}
    observacao = serie[list(marcacoes)].apply(
        lambda linha: "; ".join(texto for coluna, texto in marcacoes.items() if linha[coluna] == 1),
        axis=1)
    with tabela_aba:
        tabela(pd.DataFrame({
            "Posição": produtores["posicao"],
            "Município": produtores["municipio"],
            f"Produção em {ano} (t)": produtores["producao_t"],
            "Participação na região (%)": produtores["participacao_pct"],
            "Participação acumulada (%)": produtores["participacao_acumulada_pct"],
        }), {f"Produção em {ano} (t)": 0, "Participação na região (%)": 1,
             "Participação acumulada (%)": 1},
            f"maiores_produtores_{ano}", f"Maiores produtores em {ano}")
        tabela(pd.DataFrame({
            "Município": crescimento["municipio"],
            "Área média 2001–2003 (ha)": crescimento["area_media_2001_2003_ha"],
            "Área média 2023–2025 (ha)": crescimento["area_media_2023_2025_ha"],
            "Variação (ha)": crescimento["variacao_ha"],
        }), {"Área média 2001–2003 (ha)": 0, "Área média 2023–2025 (ha)": 0, "Variação (ha)": 0},
            "variacao_area_municipios", "Área colhida por município, 2001–2003 e 2023–2025")
        tabela(pd.DataFrame({
            "Ano": serie.index,
            "Área colhida (ha)": serie["area_colhida_ha"].to_numpy(),
            "Produção (t)": serie["producao_t"].to_numpy(),
            "Rendimento (t/ha)": serie["rendimento_t_ha"].to_numpy(),
            "Rendimento da região (t/ha)": rendimento_regiao.to_numpy(),
            "Participação na área da região (%)":
                (100 * serie["area_colhida_ha"] / evolucao["area_colhida_ha"]).to_numpy(),
            "Observação": observacao.to_numpy(),
        }), {"Área colhida (ha)": 0, "Produção (t)": 0, "Rendimento (t/ha)": 1,
             "Rendimento da região (t/ha)": 1, "Participação na área da região (%)": 1},
            f"{nome}_{periodo}", f"{nome}, {periodo}")


def aba_regiao_estado(inicio: int, fim: int, periodo: str) -> None:
    comparacao = consultar("04_regiao_vs_estado.sql")
    comparacao = comparacao[comparacao["ano"].between(inicio, fim)]
    diferencas = figuras.por_versao(comparacao, "diferenca_t_ha", figuras.NOMES_COMPARACAO)
    acima = int((diferencas["todos"] > LIMIAR).sum())
    resposta = (f"No período, com todos os dados, a região rendeu mais de {LIMIAR} t/ha acima do "
                f"restante do estado em {acima} dos {len(diferencas)} anos.")
    try:
        figuras.titulo_regiao_estado(diferencas)
        recentes = diferencas.loc[2022:, "todos"]
        resposta = (f"Desde 2022, a região rende mais que o restante do estado em todos os anos e "
                    f"em todas as versões dos dados; com todos os dados, de "
                    f"{fmt(recentes.min(), 1)} a {fmt(recentes.max(), 1)} t/ha a mais. No período "
                    f"inteiro, a diferença passa de {LIMIAR} t/ha em {acima} dos "
                    f"{len(diferencas)} anos.")
    except (figuras.ConclusaoNaoSustentada, KeyError):
        pass
    pergunta("A produtividade da região acompanha a média do estado de São Paulo?", resposta)
    st.caption("A comparação é com o restante do estado (os municípios de SP fora da região), e "
               f"não com a média de SP, que inclui a própria região. Diferenças de até {LIMIAR} "
               "t/ha não são tratadas como relevantes.")
    linha = st.columns(2)

    with st.expander("Ver tabela"):
        tabela_aba = st.container()
    with st.expander("Ajustes metodológicos"):
        casos = consultar("07_casos_marcados.sql")
        casos = casos[casos["ano"].between(inicio, fim)]
        escolha = escolher_versao(
            "Rendimento da região e do restante do estado",
            {"todos": "Todos os dados",
             "sem_alerta": f"Excluindo {int(casos['casos_alerta'].sum())} valores de rendimento "
                           "implausíveis",
             "sem_repeticao": f"Excluindo {int(casos['casos_repeticao'].sum())} valores "
                              "repetidos do ano anterior",
             "comparar": "Comparar as três versões"},
            "versao_comparacao",
            f"Implausível: {DEFINICAO_IMPLAUSIVEL} Repetido: {DEFINICAO_REPETIDO}",
        )
        st.caption("As contagens somam a região e o restante do estado; a exclusão vale para os "
                   "dois. A conclusão do título é conferida nas três versões, qualquer que seja "
                   "a exibida.")
    versoes = list(diferencas.columns) if escolha == "comparar" else [escolha]
    exibida = "todos" if escolha == "comparar" else escolha

    with linha[0]:
        mostrar(figuras.regiao_vs_estado(
            comparacao[comparacao["versao"] == exibida].set_index("ano"),
            titulo_ou_descricao(figuras.titulo_regiao_estado, diferencas,
                                f"Rendimento da região e do restante do estado, {periodo}")))
    with linha[1]:
        mostrar(figuras.robustez_diferenca(diferencas[versoes],
                                           figuras.titulo_robustez(diferencas[versoes])))

    dados = comparacao[comparacao["versao"].isin(versoes)]
    with tabela_aba:
        tabela(pd.DataFrame({
            "Versão": dados["versao"].map(figuras.NOMES_COMPARACAO),
            "Ano": dados["ano"],
            "Rendimento da região (t/ha)": dados["rendimento_regiao_t_ha"],
            "Rendimento do restante do estado (t/ha)": dados["rendimento_restante_t_ha"],
            "Diferença (t/ha)": dados["diferenca_t_ha"],
        }), {"Rendimento da região (t/ha)": 1, "Rendimento do restante do estado (t/ha)": 1,
             "Diferença (t/ha)": 1}, f"regiao_vs_estado_{periodo}")


def aba_quedas(inicio: int, fim: int, periodo: str) -> None:
    quedas = consultar("05_quedas_produtividade.sql")
    quedas = quedas[quedas["ano"].between(inicio, fim)]
    # A queda só é generalizada quando passa da metade nas duas versões
    # (decisão 016), qualquer que seja a versão exibida.
    proporcao_ambas = figuras.por_versao(quedas, "em_queda_pct", figuras.NOMES_QUEDAS)
    anos = figuras.anos_de_queda(proporcao_ambas)
    if anos:
        percentuais = listar_percentuais(proporcao_ambas["todos"], anos)
        resposta = (f"Em {figuras.listar(anos)}, mais da metade dos municípios comparados teve "
                    f"queda de rendimento de mais de {LIMIAR} t/ha sobre o ano anterior "
                    f"({percentuais}, com todos os dados).")
    else:
        resposta = ("Nenhum ano do período teve queda de rendimento em mais da metade dos "
                    "municípios comparados, com e sem os valores implausíveis ou repetidos.")
    pergunta("Em quais anos houve queda generalizada de produtividade?", resposta)
    st.caption(f"Queda generalizada: mais da metade dos municípios com queda de mais de {LIMIAR} "
               "t/ha sobre o ano anterior, com e sem os valores implausíveis ou repetidos. "
               "Nenhuma causa é atribuída aos anos identificados.")
    grafico_aba = st.container()

    with st.expander("Ver tabela"):
        tabela_aba = st.container()
    with st.expander("Ajustes metodológicos"):
        contagem = quedas.pivot(index="ano", columns="versao", values="municipios_comparados")
        n = int((contagem["todos"] - contagem["sem_marcacoes"]).sum())
        escolha = escolher_versao(
            "Comparações entre anos",
            {"todos": "Todos os dados",
             "sem_marcacoes": f"Excluindo {n} comparações com valores implausíveis ou repetidos",
             "comparar": "Comparar as duas versões"},
            "versao_quedas",
            "Sai a comparação de um município entre dois anos quando o rendimento é implausível "
            "em algum dos dois ou quando o ano repete a área e a produção do anterior.",
        )
    versoes = ("todos", "sem_marcacoes") if escolha == "comparar" else (escolha,)
    proporcao = figuras.por_versao(quedas, "em_queda_pct", versoes)
    variacao = figuras.por_versao(quedas, "variacao_rendimento_regiao_t_ha", versoes)
    descricao = f"Municípios com queda de rendimento, {periodo}"
    # Afirma a conclusão só se o gráfico exibido mostra os mesmos anos acima
    # da metade; com uma versão só, outros anos podem passar da linha.
    titulo = (titulo_ou_descricao(figuras.titulo_quedas, proporcao_ambas, descricao)
              if figuras.anos_de_queda(proporcao) == anos else descricao)
    with grafico_aba:
        mostrar(figuras.quedas_produtividade(proporcao, variacao, titulo, figsize=(12, 5.6)))

    dados = quedas[quedas["versao"].isin(versoes)]
    with tabela_aba:
        tabela(pd.DataFrame({
            "Versão": dados["versao"].map(figuras.NOMES_QUEDAS),
            "Ano": dados["ano"],
            "Municípios comparados": dados["municipios_comparados"],
            "Municípios com queda": dados["municipios_em_queda"],
            "Com queda (%)": dados["em_queda_pct"],
            "Variação do rendimento (t/ha)": dados["variacao_rendimento_regiao_t_ha"],
        }), {"Com queda (%)": 1, "Variação do rendimento (t/ha)": 1},
            f"quedas_produtividade_{periodo}")


def listar_percentuais(proporcao: pd.Series, anos: list[int]) -> str:
    return figuras.listar(f"{fmt(proporcao[ano], 1)}% em {ano}" for ano in anos)


def aba_sobre(series: pd.DataFrame) -> None:
    data = coleta.ler_data_coleta()
    marcados = series[["alerta_rendimento", "repete_ano_anterior", "zero_intermitente"]].sum()
    n_municipios = series["cod_municipio"].nunique()
    st.subheader("Fonte")
    st.markdown(
        f"- IBGE, Produção Agrícola Municipal (PAM), [tabela 1612 do SIDRA]({URL_SIDRA}): área "
        "colhida, produção e rendimento da cana-de-açúcar por município.\n"
        "- IBGE, API de Localidades (divisão regional) e API de Malhas (mapa).\n"
        f"- Dados coletados em {data:%d/%m/%Y}."
    )
    st.subheader("Recorte")
    st.markdown(
        f"Região intermediária de {config.RECORTE_NOME}, {n_municipios} municípios, de "
        f"{config.ANO_INICIAL} a {config.ANO_FINAL}. O rendimento da região é a produção total "
        "dividida pela área total, e não a média dos rendimentos municipais."
    )
    st.subheader("Como ler os gráficos")
    st.markdown(
        "O título de um gráfico afirma uma conclusão só quando ela vale para o intervalo de anos "
        "escolhido; caso contrário, descreve o gráfico. Diferenças de rendimento de até "
        f"{LIMIAR} t/ha não são tratadas como relevantes, porque muitos municípios informam "
        "valores arredondados."
    )
    st.subheader("Limitações")
    st.markdown(
        f"- **Rendimentos implausíveis**: {marcados['alerta_rendimento']} valores municipais "
        "ficam abaixo da metade ou acima do dobro da mediana do próprio município. Nenhum foi "
        "excluído ou corrigido; os ajustes metodológicos de cada aba mostram o resultado sem "
        "eles.\n"
        f"- **Valores repetidos**: em {marcados['repete_ano_anterior']} casos, um município "
        "informou área e produção idênticas às do ano anterior. Nesses anos a fonte não registra "
        "variação, inclusive eventuais quedas de produtividade.\n"
        f"- **Zeros no meio da série**: em {marcados['zero_intermitente']} casos, a área colhida "
        "é zero entre anos com área positiva. Foram mantidos como o IBGE informa.\n"
        "- **Valores redondos**: muitos municípios informam rendimento inteiro e área em "
        "múltiplos de 100 ha, o que sugere valores estimados, e não medidos.\n"
        "- **Valor da produção**: está em reais correntes de cada ano e não foi usado.\n"
        f"\nOs números referem-se aos {n_municipios} municípios de {config.ANO_INICIAL} a "
        f"{config.ANO_FINAL}. Detalhes em [Limitações dos dados]({URL_LIMITACOES}), no README."
    )
    st.subheader("Decisões e código")
    st.markdown(
        f"- [Registro de decisões metodológicas]({URL_DECISOES}): cada escolha que muda o "
        "resultado, com alternativas e motivo.\n"
        f"- [Repositório do projeto]({config.URL_REPOSITORIO}): pipeline, consultas SQL, "
        "notebooks e testes."
    )
    with st.expander("Ver tabela"):
        st.caption("Série completa de todos os municípios da região, sem filtro de anos.")
        tabela(pd.DataFrame({
            "Código IBGE": series["cod_municipio"],
            "Município": series["municipio"],
            "Ano": series["ano"],
            "Área colhida (ha)": series["area_colhida_ha"],
            "Produção (t)": series["producao_t"],
            "Rendimento (t/ha)": series["rendimento_t_ha"],
        }), {"Área colhida (ha)": 0, "Produção (t)": 0, "Rendimento (t/ha)": 1},
            "series_municipais")


# Página ---------------------------------------------------------------------

def main() -> None:
    st.set_page_config(page_title="Cana-de-açúcar no Noroeste Paulista", layout="wide")
    series = consultar("06_series_municipais.sql")
    produtores = consultar("02_maiores_produtores.sql")
    inicio, fim, municipio = filtros(sorted(series["municipio"].unique()),
                                     padrao=produtores["municipio"].iloc[0])
    if fim - inicio < 2:
        st.warning("Escolha um intervalo de pelo menos três anos.")
        st.stop()
    periodo = f"{inicio}–{fim}"
    evolucao = consultar("01_evolucao_regional.sql").set_index("ano").loc[inicio:fim]

    resumo(evolucao, inicio, fim, series["cod_municipio"].nunique())
    abas = st.tabs(["Visão geral", "Municípios", "Região x estado", "Quedas de produtividade",
                    "Sobre os dados"])
    with abas[0]:
        aba_visao_geral(evolucao, periodo)
    with abas[1]:
        aba_municipios(series, evolucao, municipio, periodo)
    with abas[2]:
        aba_regiao_estado(inicio, fim, periodo)
    with abas[3]:
        aba_quedas(inicio, fim, periodo)
    with abas[4]:
        aba_sobre(series)
    st.caption(f"Fonte: IBGE, Produção Agrícola Municipal, tabela 1612. Dados coletados em "
               f"{coleta.ler_data_coleta():%d/%m/%Y}.")


main()
