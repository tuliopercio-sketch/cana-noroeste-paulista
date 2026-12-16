import math

import pandas as pd
import pytest

from src import config
from src.limpeza import (
    anular_rendimento_sem_area,
    converter_simbolos,
    converter_unidades,
    marcar_alerta_rendimento,
    marcar_repete_ano_anterior,
    marcar_zero_intermitente,
    para_formato_largo,
    preparar_longo,
    verificar_rendimento,
)

AREA = config.VARIAVEIS_PAM["area_colhida"]
PRODUCAO = config.VARIAVEIS_PAM["quantidade_produzida"]
RENDIMENTO = config.VARIAVEIS_PAM["rendimento_medio"]
VALOR = config.VARIAVEIS_PAM["valor_producao"]

UNIDADE = {
    AREA: "Hectares",
    PRODUCAO: "Toneladas",
    RENDIMENTO: "Quilogramas por Hectare",
    VALOR: "Mil Reais",
}


def pam_bruta(linhas: list[tuple[str, str, int, str]]) -> pd.DataFrame:
    """Monta uma resposta do SIDRA em miniatura: (município, ano, variável, valor)."""
    return pd.DataFrame(
        [
            {
                "Município (Código)": municipio,
                "Ano": ano,
                "Variável (Código)": str(variavel),
                "Unidade de Medida": UNIDADE[variavel],
                "Valor": valor,
            }
            for municipio, ano, variavel, valor in linhas
        ]
    )


# Símbolos do IBGE


@pytest.mark.parametrize(
    ("bruto", "valor", "situacao"),
    [
        ("-", 0.0, "zero_absoluto"),
        ("..", None, "nao_se_aplica"),
        ("...", None, "nao_disponivel"),
        ("X", None, "omitido"),
        ("x", None, "omitido"),
        ("0", 0.0, "zero_arredondado"),
        ("80000", 80000.0, "numerico"),
    ],
)
def test_converte_cada_simbolo(bruto, valor, situacao):
    resultado = converter_simbolos(pd.Series([bruto])).iloc[0]
    if valor is None:
        assert math.isnan(resultado["valor"])
    else:
        assert resultado["valor"] == valor
    assert resultado["situacao"] == situacao


def test_simbolo_desconhecido_interrompe():
    with pytest.raises(ValueError, match="fora da convenção"):
        converter_simbolos(pd.Series(["10", "*"]))


# Unidades


def test_converte_rendimento_de_kg_ha_para_t_ha():
    longo = pd.DataFrame(
        {"codigo_variavel": [RENDIMENTO], "unidade": ["Quilogramas por Hectare"], "valor": [75100.0]}
    )
    resultado = converter_unidades(longo).iloc[0]
    assert resultado["coluna"] == "rendimento_t_ha"
    assert resultado["valor"] == 75.1


def test_rendimento_ja_em_t_ha_nao_e_convertido():
    longo = pd.DataFrame(
        {"codigo_variavel": [RENDIMENTO], "unidade": ["Toneladas por Hectare"], "valor": [75.1]}
    )
    assert converter_unidades(longo).iloc[0]["valor"] == 75.1


def test_unidade_nao_prevista_interrompe():
    longo = pd.DataFrame(
        {"codigo_variavel": [AREA], "unidade": ["Acres"], "valor": [10.0]}
    )
    with pytest.raises(ValueError, match="Unidade não prevista"):
        converter_unidades(longo)


# Formato largo


def test_formato_largo_tem_uma_linha_por_municipio_e_ano():
    linhas = [
        (municipio, ano, variavel, valor)
        for municipio in ["3500105", "3500204"]
        for ano in ["2001", "2002"]
        for variavel, valor in [(AREA, "100"), (PRODUCAO, "8000"), (RENDIMENTO, "80000"), (VALOR, "-")]
    ]
    largo = para_formato_largo(preparar_longo(pam_bruta(linhas)))

    assert len(largo) == 4
    assert not largo.duplicated(["codigo_municipio", "ano"]).any()
    assert list(largo.columns) == [
        "codigo_municipio", "ano",
        "area_colhida_ha", "producao_t", "rendimento_t_ha", "valor_nominal_mil_reais",
        "situacao_area_colhida", "situacao_producao", "situacao_rendimento",
        "situacao_valor_nominal",
    ]
    assert largo["codigo_municipio"].str.fullmatch(r"\d{7}").all()
    assert largo["ano"].dtype == "int64"
    assert (largo["rendimento_t_ha"] == 80.0).all()
    assert (largo["valor_nominal_mil_reais"] == 0).all()
    assert (largo["situacao_valor_nominal"] == "zero_absoluto").all()


def test_rendimento_sem_area_colhida_vira_nan_e_mantem_situacao():
    linhas = [
        ("3500105", "2001", AREA, "-"),
        ("3500105", "2001", PRODUCAO, "-"),
        ("3500105", "2001", RENDIMENTO, "-"),
        ("3500105", "2001", VALOR, "-"),
    ]
    largo = anular_rendimento_sem_area(para_formato_largo(preparar_longo(pam_bruta(linhas))))
    linha = largo.iloc[0]

    assert math.isnan(linha["rendimento_t_ha"])
    assert linha["situacao_rendimento"] == "zero_absoluto"
    assert linha["area_colhida_ha"] == 0
    assert linha["producao_t"] == 0


def test_formato_largo_recusa_municipio_ano_variavel_repetido():
    linhas = [("3500105", "2001", AREA, "100"), ("3500105", "2001", AREA, "200")]
    with pytest.raises(ValueError):
        para_formato_largo(preparar_longo(pam_bruta(linhas)))


# Marcações


def test_alerta_rendimento_usa_a_mediana_do_proprio_municipio():
    tabela = pd.DataFrame(
        {
            "codigo_municipio": ["3500105"] * 6 + ["3500204"] * 2,
            # Mediana do primeiro município: 80. Limites: abaixo de 40 ou acima de 160.
            "rendimento_t_ha": [80.0, 80.0, 80.0, 39.0, 161.0, float("nan"), 30.0, 30.0],
        }
    )
    assert marcar_alerta_rendimento(tabela).tolist() == [
        False, False, False, True, True, False, False, False,
    ]


def test_repete_ano_anterior_exige_ano_consecutivo_e_area_positiva():
    tabela = pd.DataFrame(
        {
            "codigo_municipio": ["3500105"] * 6 + ["3500204"],
            "ano": [2001, 2002, 2003, 2004, 2005, 2007, 2001],
            "area_colhida_ha": [100.0, 100.0, 100.0, 0.0, 0.0, 0.0, 100.0],
            "producao_t": [8000.0, 8000.0, 8100.0, 0.0, 0.0, 0.0, 8000.0],
        }
    )
    # 2002 repete 2001; 2003 muda a produção; 2005 repete zero; o outro município não conta.
    assert marcar_repete_ano_anterior(tabela).tolist() == [
        False, True, False, False, False, False, False,
    ]


def test_zero_intermitente_so_marca_zero_entre_anos_com_area():
    tabela = pd.DataFrame(
        {
            "codigo_municipio": ["3500105"] * 6 + ["3500204"] * 2,
            "ano": [2001, 2002, 2003, 2004, 2005, 2006, 2001, 2002],
            # Zero no início e no fim da série não é intermitente; NaN não é zero.
            "area_colhida_ha": [0.0, 100.0, 0.0, float("nan"), 50.0, 0.0, 100.0, 0.0],
        }
    )
    assert marcar_zero_intermitente(tabela).tolist() == [
        False, False, True, False, False, False, False, False,
    ]


# Verificação do rendimento


def test_verificacao_de_rendimento_aponta_so_diferencas_acima_de_1_porcento():
    tabela = pd.DataFrame(
        {
            "codigo_municipio": ["3500105", "3500204", "3500303", "3500402"],
            "municipio": ["Coerente", "Divergente", "Arredondado", "Sem area"],
            "ano": [2001] * 4,
            "area_colhida_ha": [100.0, 100.0, 3.0, 0.0],
            "producao_t": [8000.0, 8200.0, 250.0, 0.0],
            # 250 / 3 = 83,333...; 83,333 t/ha é o rendimento arredondado para kg/ha inteiro
            "rendimento_t_ha": [80.0, 80.0, 83.333, float("nan")],
        }
    )
    resultado = verificar_rendimento(tabela)

    assert resultado["municipio"].tolist() == ["Divergente"]
    assert resultado["diferenca_relativa"].iloc[0] == pytest.approx(80 / 82 - 1)
