"""Etapa 2: trata os dados brutos da PAM e grava em dados/tratados/.

Executar com: python -m src.limpeza (lê dados/brutos/, não baixa nada).
"""

import logging

import numpy as np
import pandas as pd

from src import config

log = logging.getLogger(__name__)

# Colunas da resposta do SIDRA, com os nomes que a própria API fornece
COL_MUNICIPIO = "Município (Código)"
COL_ANO = "Ano"
COL_VARIAVEL = "Variável (Código)"
COL_UNIDADE = "Unidade de Medida"
COL_VALOR = "Valor"

NOME_BASE_VARIAVEL = {
    config.VARIAVEIS_PAM["area_colhida"]: "area_colhida",
    config.VARIAVEIS_PAM["quantidade_produzida"]: "producao",
    config.VARIAVEIS_PAM["rendimento_medio"]: "rendimento",
    config.VARIAVEIS_PAM["valor_producao"]: "valor_nominal",
}

# Unidade informada pela API -> (sufixo da coluna, divisor).
# Uma unidade fora desta lista interrompe a limpeza em vez de ser presumida.
# Divisor em vez de fator: 75100 / 1000 dá 75.1, e 75100 * 0.001 dá 75.10000000000001.
UNIDADES = {
    "Hectares": ("ha", 1),
    "Toneladas": ("t", 1),
    "Quilogramas por Hectare": ("t_ha", 1000),
    "Toneladas por Hectare": ("t_ha", 1),
    "Mil Reais": ("mil_reais", 1),
}

COLUNAS_REGIAO = {
    "nome": "municipio",
    "microrregiao.nome": "microrregiao",
    "microrregiao.mesorregiao.nome": "mesorregiao",
    "regiao-imediata.nome": "regiao_imediata",
    "regiao-imediata.regiao-intermediaria.nome": "regiao_intermediaria",
}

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
SITUACOES_AUSENTES = {sit for sit, valor in SIMBOLOS_IBGE.values() if np.isnan(valor)}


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


def padronizar_codigo(codigos: pd.Series) -> pd.Series:
    texto = codigos.astype(str).str.strip().str.zfill(7)
    invalidos = texto[~texto.str.fullmatch(r"\d{7}")]
    if not invalidos.empty:
        raise ValueError(f"Códigos de município inválidos: {sorted(set(invalidos))[:10]}")
    return texto


def converter_unidades(longo: pd.DataFrame) -> pd.DataFrame:
    """Converte cada variável para a unidade do projeto a partir da unidade informada.

    Recebe as colunas codigo_variavel, unidade e valor; devolve também
    variavel (nome base) e coluna (nome final, com a unidade no nome).
    """
    longo = longo.copy()
    for codigo, unidades in longo.groupby("codigo_variavel")["unidade"].unique().items():
        if codigo not in NOME_BASE_VARIAVEL:
            raise ValueError(f"Variável {codigo} não prevista em config.VARIAVEIS_PAM")
        if len(unidades) != 1:
            raise ValueError(f"Variável {codigo} veio com mais de uma unidade: {list(unidades)}")
        unidade = unidades[0]
        if unidade not in UNIDADES:
            raise ValueError(f"Unidade não prevista para a variável {codigo}: {unidade!r}")

        sufixo, divisor = UNIDADES[unidade]
        linhas = longo["codigo_variavel"] == codigo
        longo.loc[linhas, "valor"] = longo.loc[linhas, "valor"] / divisor
        longo.loc[linhas, "variavel"] = NOME_BASE_VARIAVEL[codigo]
        longo.loc[linhas, "coluna"] = f"{NOME_BASE_VARIAVEL[codigo]}_{sufixo}"
        log.info("Variável %s: %r -> %s (dividido por %d)", codigo, unidade, sufixo, divisor)
    return longo


def preparar_longo(pam: pd.DataFrame) -> pd.DataFrame:
    longo = pd.DataFrame(
        {
            "codigo_municipio": padronizar_codigo(pam[COL_MUNICIPIO]),
            "ano": pam[COL_ANO].astype(int),
            "codigo_variavel": pam[COL_VARIAVEL].astype(int),
            "unidade": pam[COL_UNIDADE],
        }
    )
    return converter_unidades(longo.join(converter_simbolos(pam[COL_VALOR])))


def para_formato_largo(longo: pd.DataFrame) -> pd.DataFrame:
    # pivot (e não pivot_table) falha se houver município-ano-variável repetido,
    # em vez de agregar duplicatas em silêncio.
    chave = ["codigo_municipio", "ano"]
    valores = longo.pivot(index=chave, columns="coluna", values="valor")
    situacoes = longo.pivot(index=chave, columns="variavel", values="situacao")

    presentes = set(longo["variavel"])
    ordem = [v for v in NOME_BASE_VARIAVEL.values() if v in presentes]
    nome_coluna = longo.drop_duplicates("variavel").set_index("variavel")["coluna"]
    valores = valores[[nome_coluna[v] for v in ordem]]
    situacoes = situacoes[ordem].add_prefix("situacao_")

    largo = valores.join(situacoes).reset_index()
    largo.columns.name = None
    return largo


def preparar_municipios(localidades: pd.DataFrame) -> pd.DataFrame:
    municipios = localidades.rename(columns={"id": "codigo_municipio", **COLUNAS_REGIAO})
    municipios = municipios[["codigo_municipio", *COLUNAS_REGIAO.values()]].copy()
    municipios["codigo_municipio"] = padronizar_codigo(municipios["codigo_municipio"])

    municipios["noroeste"] = municipios[config.RECORTE_COLUNA] == config.RECORTE_NOME
    if not municipios["noroeste"].any():
        raise ValueError(
            f"Nenhum município em {config.RECORTE_COLUNA} = {config.RECORTE_NOME!r}"
        )
    return municipios


def juntar_municipios(largo: pd.DataFrame, municipios: pd.DataFrame) -> pd.DataFrame:
    # Junção pela PAM: um código sem par nas localidades fica sem região e é
    # apontado pela verificação de códigos, em vez de sumir do arquivo.
    tabela = largo.merge(municipios, on="codigo_municipio", how="left", validate="many_to_one")
    tabela["noroeste"] = tabela["noroeste"].fillna(False).astype(bool)

    primeiras = ["codigo_municipio", "municipio", "ano"]
    return tabela[primeiras + [c for c in tabela.columns if c not in primeiras]]


def anular_rendimento_sem_area(largo: pd.DataFrame) -> pd.DataFrame:
    # Sem área colhida o rendimento é indefinido, não zero (decisão 007).
    # situacao_rendimento continua "zero_absoluto" para rastrear o "-" original.
    largo = largo.copy()
    largo.loc[largo["area_colhida_ha"] == 0, "rendimento_t_ha"] = np.nan
    return largo


# Marcações: colunas booleanas que apontam casos suspeitos sem alterar os valores.

# Razão entre o rendimento do ano e a mediana do município na série (decisão 008)
LIMITES_ALERTA_RENDIMENTO = (0.5, 2.0)


def marcar_alerta_rendimento(tabela: pd.DataFrame) -> pd.Series:
    # Critério relativo ao próprio município, e não um limite fixo em t/ha:
    # a produtividade normal varia entre municípios.
    mediana = tabela.groupby("codigo_municipio")["rendimento_t_ha"].transform("median")
    razao = tabela["rendimento_t_ha"] / mediana
    minimo, maximo = LIMITES_ALERTA_RENDIMENTO
    return (razao < minimo) | (razao > maximo)


def marcar_repete_ano_anterior(tabela: pd.DataFrame) -> pd.Series:
    """Marca área e produção idênticas às do ano imediatamente anterior.

    Espera a tabela ordenada por município e ano. Anos seguidos com área zero
    não são marcados: repetem a ausência de cana, não uma estimativa.
    """
    colunas = ["ano", "area_colhida_ha", "producao_t"]
    anterior = tabela.groupby("codigo_municipio")[colunas].shift()
    return (
        (tabela["ano"] - anterior["ano"] == 1)
        & (tabela["area_colhida_ha"] > 0)
        & (tabela["area_colhida_ha"] == anterior["area_colhida_ha"])
        & (tabela["producao_t"] == anterior["producao_t"])
    )


def marcar_zero_intermitente(tabela: pd.DataFrame) -> pd.Series:
    """Marca área zero entre anos com área positiva no mesmo município.

    Espera a tabela ordenada por município e ano.
    """
    positiva = tabela["area_colhida_ha"] > 0
    municipio = tabela["codigo_municipio"]
    houve_antes = positiva.groupby(municipio).cummax()
    havera_depois = positiva[::-1].groupby(municipio[::-1]).cummax()[::-1]
    return (tabela["area_colhida_ha"] == 0) & houve_antes & havera_depois


def adicionar_marcacoes(tabela: pd.DataFrame) -> pd.DataFrame:
    tabela = tabela.sort_values(["codigo_municipio", "ano"], ignore_index=True)
    tabela["alerta_rendimento"] = marcar_alerta_rendimento(tabela)
    tabela["repete_ano_anterior"] = marcar_repete_ano_anterior(tabela)
    tabela["zero_intermitente"] = marcar_zero_intermitente(tabela)
    return tabela


def colunas_de_marcacao(tabela: pd.DataFrame) -> list[str]:
    return [c for c in tabela.columns if tabela[c].dtype == bool and c != "noroeste"]


def marcacoes_por_ano(tabela: pd.DataFrame) -> pd.DataFrame:
    marcacoes = tabela.groupby("ano")[colunas_de_marcacao(tabela)].sum()
    return marcacoes[marcacoes.sum(axis=1) > 0]


def contar_valores_redondos(tabela: pd.DataFrame) -> pd.DataFrame:
    """Conta, por ano, rendimentos inteiros em t/ha e áreas múltiplas de 100 ha.

    Números redondos em excesso sugerem valores estimados, não medidos
    (limitação registrada no README).
    """
    com_area = tabela[tabela["area_colhida_ha"] > 0]
    return com_area.groupby("ano").agg(
        municipios_com_area=("area_colhida_ha", "size"),
        rendimento_inteiro=("rendimento_t_ha", lambda r: (r == r.round()).sum()),
        area_multipla_de_100=("area_colhida_ha", lambda a: (a % 100 == 0).sum()),
    )


def contar_marcacoes(tabela: pd.DataFrame) -> pd.DataFrame:
    marcacoes = colunas_de_marcacao(tabela)
    return pd.DataFrame(
        {
            "estado": tabela[marcacoes].sum(),
            "recorte": tabela.loc[tabela["noroeste"], marcacoes].sum(),
        }
    )


def tratar(pam: pd.DataFrame, localidades: pd.DataFrame) -> pd.DataFrame:
    largo = anular_rendimento_sem_area(para_formato_largo(preparar_longo(pam)))
    tabela = juntar_municipios(largo, preparar_municipios(localidades))
    return adicionar_marcacoes(tabela)


# Verificações de consistência: apontam casos para revisão e não alteram a tabela.

TOLERANCIA_RENDIMENTO = 0.01
LIMITE_VARIACAO_AREA = 0.5
IDENTIFICACAO = ["codigo_municipio", "municipio", "ano"]


def contar_situacoes(tabela: pd.DataFrame) -> pd.DataFrame:
    colunas = [c for c in tabela.columns if c.startswith("situacao_")]
    contagem = tabela[colunas].apply(lambda coluna: coluna.value_counts()).fillna(0)
    return contagem.astype(int).T.rename(index=lambda c: c.removeprefix("situacao_"))


def verificar_rendimento(
    tabela: pd.DataFrame, tolerancia: float = TOLERANCIA_RENDIMENTO
) -> pd.DataFrame:
    """Compara o rendimento informado com produção / área colhida.

    O IBGE define o rendimento médio como essa razão; a diferença esperada
    vem só do arredondamento do rendimento para kg/ha inteiro.
    """
    casos = tabela[tabela["area_colhida_ha"] > 0].copy()
    casos["rendimento_calculado_t_ha"] = casos["producao_t"] / casos["area_colhida_ha"]
    casos["diferenca_relativa"] = (
        casos["rendimento_t_ha"] / casos["rendimento_calculado_t_ha"] - 1
    )
    fora = casos["diferenca_relativa"].abs() > tolerancia
    colunas = IDENTIFICACAO + [
        "area_colhida_ha", "producao_t", "rendimento_t_ha",
        "rendimento_calculado_t_ha", "diferenca_relativa",
    ]
    return casos.loc[fora, colunas]


def verificar_area_e_producao(tabela: pd.DataFrame) -> pd.DataFrame:
    area, producao = tabela["area_colhida_ha"], tabela["producao_t"]
    incoerente = ((area > 0) & (producao == 0)) | ((area == 0) & (producao > 0))
    colunas = IDENTIFICACAO + [
        "area_colhida_ha", "producao_t", "situacao_area_colhida", "situacao_producao",
    ]
    return tabela.loc[incoerente, colunas]


def verificar_anos_faltantes(
    tabela: pd.DataFrame, municipios_recorte: pd.DataFrame, anos: range
) -> pd.DataFrame:
    """Lista município-ano do recorte sem linha na PAM ou com alguma variável ausente.

    Usa as colunas de situação, e não os NaN: zero absoluto ("-") é a
    informação de que não houve colheita, e o rendimento sem área colhida é
    NaN por decisão do projeto, não por falta de dado.
    """
    grade = municipios_recorte[["codigo_municipio", "municipio"]].merge(
        pd.DataFrame({"ano": list(anos)}), how="cross"
    )
    situacoes = [c for c in tabela.columns if c.startswith("situacao_")]
    completa = grade.merge(
        tabela[["codigo_municipio", "ano", *situacoes]], on=["codigo_municipio", "ano"],
        how="left", indicator=True,
    )
    ausente = completa[situacoes].isin(SITUACOES_AUSENTES)
    completa["motivo"] = ausente.apply(
        lambda linha: "ausente: " + ", ".join(linha.index[linha]), axis=1
    )
    completa.loc[completa["_merge"] == "left_only", "motivo"] = "sem linha na PAM"
    faltante = (completa["_merge"] == "left_only") | ausente.any(axis=1)
    return completa.loc[faltante, IDENTIFICACAO + ["motivo"]]


def verificar_codigos(codigos_pam: pd.Series, codigos_localidades: pd.Series) -> pd.DataFrame:
    so_pam = sorted(set(codigos_pam) - set(codigos_localidades))
    so_localidades = sorted(set(codigos_localidades) - set(codigos_pam))
    return pd.DataFrame(
        {
            "codigo_municipio": so_pam + so_localidades,
            "onde": ["só na PAM"] * len(so_pam) + ["só nas localidades"] * len(so_localidades),
        }
    )


def verificar_variacao_area(
    tabela: pd.DataFrame, limite: float = LIMITE_VARIACAO_AREA
) -> pd.DataFrame:
    """Lista variações da área colhida acima do limite entre anos consecutivos.

    Saídas de zero para área positiva aparecem com variação infinita.
    """
    ordenada = tabela.sort_values(["codigo_municipio", "ano"])
    anterior = ordenada.groupby("codigo_municipio")[["ano", "area_colhida_ha"]].shift()
    ordenada = ordenada.assign(
        area_anterior_ha=anterior["area_colhida_ha"],
        variacao=ordenada["area_colhida_ha"] / anterior["area_colhida_ha"] - 1,
    )
    consecutivo = ordenada["ano"] - anterior["ano"] == 1
    acima = consecutivo & (ordenada["variacao"].abs() > limite)
    colunas = IDENTIFICACAO + ["area_anterior_ha", "area_colhida_ha", "variacao"]
    return ordenada.loc[acima, colunas]


def executar_verificacoes(
    tabela: pd.DataFrame, pam: pd.DataFrame, municipios: pd.DataFrame
) -> dict[str, pd.DataFrame]:
    recorte = tabela[tabela["noroeste"]]
    anos = range(config.ANO_INICIAL, config.ANO_FINAL + 1)
    resultados = {
        "rendimento_divergente": verificar_rendimento(tabela),
        "area_e_producao_incoerentes": verificar_area_e_producao(tabela),
        "anos_faltantes_recorte": verificar_anos_faltantes(
            tabela, municipios[municipios["noroeste"]], anos
        ),
        "codigos_sem_par": verificar_codigos(
            padronizar_codigo(pam[COL_MUNICIPIO]).drop_duplicates(),
            municipios["codigo_municipio"],
        ),
        "variacao_area_recorte": verificar_variacao_area(recorte),
    }
    for nome, casos in resultados.items():
        log.info("Verificação %s: %d casos", nome, len(casos))
        if not casos.empty:
            log.info("\n%s", casos.head(10).to_string(index=False))
    log.info(
        "Variações de área acima do limite no recorte, por ano:\n%s",
        resultados["variacao_area_recorte"].groupby("ano").size().to_string(),
    )
    return resultados


def ler_brutos() -> tuple[pd.DataFrame, pd.DataFrame]:
    caminhos = [
        config.DIR_BRUTOS / config.ARQUIVO_PAM_BRUTO,
        config.DIR_BRUTOS / config.ARQUIVO_LOCALIDADES_BRUTO,
    ]
    faltando = [str(c) for c in caminhos if not c.exists()]
    if faltando:
        raise FileNotFoundError(f"Rode a coleta antes (python -m src.coleta). Faltam: {faltando}")
    # Tudo como texto: a conversão de tipos é feita aqui, não pelo leitor de CSV.
    pam, localidades = (pd.read_csv(c, dtype=str, keep_default_na=False) for c in caminhos)
    return pam, localidades


def executar() -> pd.DataFrame:
    pam, localidades = ler_brutos()
    tabela = tratar(pam, localidades)

    config.DIR_TRATADOS.mkdir(parents=True, exist_ok=True)
    destino = config.DIR_TRATADOS / config.ARQUIVO_TRATADO
    tabela.to_csv(destino, index=False, encoding="utf-8")
    log.info(
        "Arquivo tratado: %d linhas, %d municípios (%d no recorte) em %s",
        len(tabela),
        tabela["codigo_municipio"].nunique(),
        tabela.loc[tabela["noroeste"], "codigo_municipio"].nunique(),
        destino.relative_to(config.RAIZ),
    )
    log.info("Situação dos valores por variável:\n%s", contar_situacoes(tabela).to_string())
    log.info("Município-anos marcados:\n%s", contar_marcacoes(tabela).to_string())
    log.info(
        "Marcações no recorte, por ano:\n%s",
        marcacoes_por_ano(tabela[tabela["noroeste"]]).to_string(),
    )
    log.info(
        "Valores redondos no recorte, por ano:\n%s",
        contar_valores_redondos(tabela[tabela["noroeste"]]).to_string(),
    )
    executar_verificacoes(tabela, pam, preparar_municipios(localidades))
    return tabela


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    executar()
