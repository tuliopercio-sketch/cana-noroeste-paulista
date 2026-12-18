import shutil

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import banco, config
from src.graficos import formatar_numero as fmt

APP = "../app/app.py"
ABAS = ["Visão geral", "Municípios", "Região x estado", "Quedas de produtividade",
        "Sobre os dados"]
# Nomes de colunas e jargão que não devem aparecer na interface.
TERMOS_PROIBIDOS = ["município-anos", "alerta_rendimento", "repete_ano_anterior",
                    "zero_intermitente", "_t_ha", "_ha", "sem_alerta", "sem_marcacoes"]
# Última opção de cada ajuste metodológico (valor, não rótulo).
ULTIMAS_VERSOES = {"versao_rendimento": "comparar", "versao_municipio": "sem_alerta",
                   "versao_comparacao": "comparar", "versao_quedas": "comparar"}


@pytest.fixture(autouse=True)
def limpar_cache():
    st.cache_data.clear()
    st.cache_resource.clear()


def rodar(app: AppTest) -> AppTest:
    app.run()
    assert not app.exception, app.exception
    return app


def textos_da_tela(app: AppTest) -> list[str]:
    textos = [e.value for tipo in ("markdown", "caption", "subheader", "title", "warning")
              for e in app.get(tipo)]
    textos += [m.label for m in app.metric] + [m.value for m in app.metric]
    textos += [e.label for e in app.expander] + [t.label for t in app.tabs]
    for radio in app.radio:
        # Em AppTest, options já vem com os rótulos exibidos.
        textos += [radio.label, radio.help or ""] + list(radio.options)
    return textos


def escolher_ultimas_versoes(app: AppTest) -> None:
    for chave, versao in ULTIMAS_VERSOES.items():
        radio = app.radio(key=chave)
        # Sem valores implausíveis no período, o ajuste tem uma opção só.
        if len(radio.options) > 1:
            radio.set_value(versao)


def test_app_roda_com_o_periodo_completo():
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    assert app.title[0].value == "Cana-de-açúcar no Noroeste Paulista"
    assert [aba.label for aba in app.tabs] == ABAS
    # Duas figuras na visão geral, quatro em municípios, duas em região x
    # estado e uma em quedas.
    assert len(app.get("image")) == 9
    # Um CSV por tabela: 1 + 3 + 1 + 1 + 1.
    assert len(app.get("download_button")) == 7


def test_numeros_do_topo_vem_do_banco():
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    evolucao = banco.consultar(config.DIR_TRATADOS / config.ARQUIVO_BANCO,
                               "01_evolucao_regional.sql").set_index("ano")
    ultimo = evolucao.loc[config.ANO_FINAL]
    variacao = 100 * (ultimo["area_colhida_ha"] / evolucao.loc[config.ANO_INICIAL,
                                                                 "area_colhida_ha"] - 1)
    assert [m.value for m in app.metric] == [
        f"{fmt(ultimo['area_colhida_ha'] / 1e3)} mil ha",
        f"{fmt(ultimo['producao_t'] / 1e6, 1)} milhões de t",
        f"{fmt(ultimo['rendimento_t_ha'], 1)} t/ha",
        f"+{fmt(variacao, 1)}%",
    ]


def test_interface_sem_nomes_de_colunas():
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    escolher_ultimas_versoes(app)
    rodar(app)
    for texto in textos_da_tela(app):
        for termo in TERMOS_PROIBIDOS:
            assert termo not in texto, (termo, texto)


def test_padrao_e_todos_os_dados():
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    assert app.radio, "faltam os ajustes metodológicos"
    for radio in app.radio:
        assert radio.value == "todos"
        assert radio.options[0] == "Todos os dados"


def test_app_roda_com_filtros():
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    app.slider[0].set_value((2010, 2020))
    app.selectbox[0].select("Tanabi")
    rodar(app)
    escolher_ultimas_versoes(app)
    rodar(app)
    assert app.metric[0].label == "Área colhida em 2020"


def test_app_avisa_intervalo_curto():
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    app.slider[0].set_value((2010, 2011))
    rodar(app)
    assert app.warning[0].value == "Escolha um intervalo de pelo menos três anos."


def test_app_recria_o_banco_a_partir_do_csv(tmp_path, monkeypatch):
    shutil.copy(config.DIR_TRATADOS / config.ARQUIVO_TRATADO, tmp_path)
    monkeypatch.setattr(config, "DIR_TRATADOS", tmp_path)
    monkeypatch.setattr(config, "RAIZ", tmp_path.parent)
    rodar(AppTest.from_file(APP, default_timeout=120))
    assert (tmp_path / config.ARQUIVO_BANCO).exists()
