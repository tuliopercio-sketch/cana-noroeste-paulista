"""Caminhos e códigos das fontes usadas no projeto.

Códigos do SIDRA conferidos em 2026-12-16 nos metadados da tabela 1612:
https://servicodados.ibge.gov.br/api/v3/agregados/1612/metadados
(a página desctabapi.aspx?c=1612 exige navegador por causa do Cloudflare;
o endpoint acima publica os mesmos metadados em JSON).
"""

from pathlib import Path

# Caminhos
RAIZ = Path(__file__).resolve().parent.parent
DIR_DADOS = RAIZ / "dados"
DIR_BRUTOS = DIR_DADOS / "brutos"
DIR_TRATADOS = DIR_DADOS / "tratados"

# SIDRA: Produção Agrícola Municipal, lavouras temporárias
URL_SIDRA = "https://apisidra.ibge.gov.br/values"
TABELA_PAM = 1612

CODIGO_UF_SP = 35
NIVEL_MUNICIPIO = "n6"
NIVEL_UF = "n3"

VARIAVEIS_PAM = {
    "area_colhida": 216,          # Hectares
    "quantidade_produzida": 214,  # Toneladas
    "rendimento_medio": 112,      # Quilogramas por Hectare
    "valor_producao": 215,        # Mil Reais a partir de 1994
}

CLASSIFICACAO_PRODUTO = 81  # Produto das lavouras temporárias
CATEGORIA_CANA = 2696       # Cana-de-açúcar (não confundir com 40470, cana para forragem)

# Período fixo em vez de "last 25" na URL: a coleta fica reproduzível mesmo
# depois que o IBGE publicar um ano novo. Último ano nos metadados: 2025.
ANO_INICIAL = 2001
ANO_FINAL = 2025

# Blocos de anos mantêm cada consulta bem abaixo do limite de valores da API
# (645 municípios x 4 variáveis x 5 anos = 12.900 valores por bloco).
ANOS_POR_BLOCO = 5

# IBGE: API de Localidades
URL_LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades"

# IBGE: API de Malhas, municípios de SP (decisão 017). "intermediaria" é a
# qualidade média de traçado: suficiente para um mapa regional, com ~1 MB.
URL_MALHAS = "https://servicodados.ibge.gov.br/api/v3/malhas"
QUALIDADE_MALHA = "intermediaria"
ARQUIVO_MALHA = "malha_municipios_sp.geojson"

# Arquivos gravados pela coleta e lidos pela limpeza
ARQUIVO_PAM_BRUTO = "pam_1612_cana_sp.csv"
ARQUIVO_LOCALIDADES_JSON = "localidades_municipios_sp.json"
ARQUIVO_LOCALIDADES_BRUTO = "localidades_municipios_sp.csv"
ARQUIVO_TRATADO = "cana_municipios_sp.csv"
ARQUIVO_BANCO = "cana.sqlite"
DIR_SQL = RAIZ / "sql"

# Recorte do Noroeste Paulista (decisão 001 em docs/decisoes.md).
# Para usar a mesorregião: RECORTE_COLUNA = "mesorregiao".
RECORTE_COLUNA = "regiao_intermediaria"
RECORTE_NOME = "São José do Rio Preto"

TIMEOUT_SEGUNDOS = 120

# Regras de leitura dos resultados (decisões 014 e 016). As consultas de sql/
# repetem o limiar de 2 t/ha no próprio SQL.
LIMIAR_RENDIMENTO_T_HA = 2
LIMIAR_QUEDA_PCT = 50

URL_REPOSITORIO = "https://github.com/tuliopercio-sketch/cana-noroeste-paulista"
