import shutil

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import config

APP = "../app/app.py"


@pytest.fixture(autouse=True)
def limpar_cache():
    st.cache_data.clear()
    st.cache_resource.clear()


def rodar(app: AppTest) -> AppTest:
    app.run()
    assert not app.exception, app.exception
    return app


def test_app_roda_com_o_periodo_completo():
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    assert app.title[0].value == "Cana-de-açúcar no Noroeste Paulista"
    # Nove figuras: quatro da pergunta 1 (com o município), duas da 2, duas da 3 e uma da 4.
    assert len(app.get("image")) == 9


def test_app_roda_com_filtros(tmp_path):
    app = rodar(AppTest.from_file(APP, default_timeout=120))
    app.slider[0].set_value((2010, 2020))
    app.selectbox[0].select("Tanabi")
    app.checkbox[0].check()
    for radio in app.radio:
        radio.set_value(radio.options[-1])
    rodar(app)


def test_app_recria_o_banco_a_partir_do_csv(tmp_path, monkeypatch):
    shutil.copy(config.DIR_TRATADOS / config.ARQUIVO_TRATADO, tmp_path)
    monkeypatch.setattr(config, "DIR_TRATADOS", tmp_path)
    monkeypatch.setattr(config, "RAIZ", tmp_path.parent)
    rodar(AppTest.from_file(APP, default_timeout=120))
    assert (tmp_path / config.ARQUIVO_BANCO).exists()
