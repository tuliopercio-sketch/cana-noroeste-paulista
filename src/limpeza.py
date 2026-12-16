"""Etapa 2: trata os dados brutos da PAM e grava em dados/tratados/.

Executar com: python -m src.limpeza (lê dados/brutos/, não baixa nada).
"""

import logging

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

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
