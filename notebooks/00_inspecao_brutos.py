# %% [markdown]
# # Inspeção dos dados brutos
#
# Pergunta: o que a coleta trouxe, antes de qualquer tratamento?
# Nada aqui altera os arquivos de `dados/brutos/`. Os números citados em
# `docs/decisoes.md` saem deste script.
#
# Executar com: python notebooks/00_inspecao_brutos.py (a partir da raiz)

# %%
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from src import config

pam = pd.read_csv(config.DIR_BRUTOS / "pam_1612_cana_sp.csv", dtype=str)
loc = pd.read_csv(config.DIR_BRUTOS / "localidades_municipios_sp.csv", dtype=str)

# %% [markdown]
# ## Estrutura dos arquivos

# %%
for nome, df in [("PAM", pam), ("Localidades", loc)]:
    print(f"\n{nome}: {len(df)} linhas x {df.shape[1]} colunas")
    print(df.dtypes.to_string())

# %% [markdown]
# ## Anos e unidades por variável

# %%
anos = sorted(pam["Ano"].unique())
print(f"Anos: {anos[0]} a {anos[-1]} ({len(anos)} anos)")
print(pam.groupby(["Variável (Código)", "Variável"])["Unidade de Medida"].unique().to_string())
print(f"Municípios na PAM: {pam['Município (Código)'].nunique()}")
por_ano = pam.groupby("Ano")["Município (Código)"].nunique()
print(f"Municípios por ano: mínimo {por_ano.min()}, máximo {por_ano.max()}")

# %% [markdown]
# ## Símbolos não numéricos na coluna de valor

# %%
numerico = pd.to_numeric(pam["Valor"], errors="coerce").notna()
simbolos = pam.loc[~numerico, "Valor"].value_counts()
print(f"Valores numéricos: {numerico.sum()} de {len(pam)}")
print(simbolos.to_string())
print("\nSímbolos por variável:")
print(pd.crosstab(pam.loc[~numerico, "Variável"], pam.loc[~numerico, "Valor"]).to_string())

print("\n'...' por ano (linhas das 4 variáveis):")
print(pam.loc[pam["Valor"] == "...", "Ano"].value_counts().sort_index().to_string())

# %% [markdown]
# A contagem de "-" difere entre variáveis. Quais município-anos têm "-" em
# uma variável e valor nas outras?

# %%
largo = pam.pivot_table(
    index=["Município", "Ano"], columns="Variável", values="Valor", aggfunc="first"
)
qtd_traco = (largo == "-").sum(axis=1)
print(largo[qtd_traco.between(1, 3)].to_string())

# %% [markdown]
# ## Municípios ausentes na PAM

# %%
ausentes = set(loc["id"]) - set(pam["Município (Código)"])
print(loc.loc[loc["id"].isin(ausentes), ["id", "nome"]].to_string(index=False))

# %% [markdown]
# ## Recortes regionais: mesorregião x região intermediária de São José do Rio Preto

# %%
col_meso = "microrregiao.mesorregiao.nome"
col_inter = "regiao-imediata.regiao-intermediaria.nome"
nome_regiao = "São José do Rio Preto"

meso = loc[loc[col_meso] == nome_regiao]
inter = loc[loc[col_inter] == nome_regiao]
print(f"Mesorregião de {nome_regiao}: {len(meso)} municípios")
print(f"Região intermediária de {nome_regiao}: {len(inter)} municípios")
print(f"Em comum: {len(set(meso['id']) & set(inter['id']))}")

colunas = ["nome", col_meso, "microrregiao.nome", col_inter, "regiao-imediata.nome"]
so_meso = meso[~meso["id"].isin(inter["id"])]
so_inter = inter[~inter["id"].isin(meso["id"])]
print(f"\nSó na mesorregião ({len(so_meso)}):")
print(so_meso[colunas].sort_values("nome").to_string(index=False))
print(f"\nSó na região intermediária ({len(so_inter)}):")
print(so_inter[colunas].sort_values("nome").to_string(index=False))

# %% [markdown]
# ## Onde aparece "..." (dado não disponível)

# %%
com_meso = pam.merge(
    loc[["id", col_meso, col_inter]], left_on="Município (Código)", right_on="id"
)
indisponivel = com_meso[com_meso["Valor"] == "..."]
print(f"Municípios com '...': {indisponivel['Município'].nunique()}")
print(indisponivel.groupby(col_meso)["Município"].nunique().sort_values(ascending=False).to_string())

na_regiao = (indisponivel[col_meso] == nome_regiao) | (indisponivel[col_inter] == nome_regiao)
print(f"\nLinhas com '...' na união dos dois recortes: {na_regiao.sum()}")

# %% [markdown]
# ## Composição interna dos dois recortes

# %%
print(meso["microrregiao.nome"].value_counts().to_string())
print()
print(inter["regiao-imediata.nome"].value_counts().to_string())

# %% [markdown]
# ## Peso dos municípios divergentes na produção de cana
#
# Conversão numérica só em memória, para dimensionar a diferença entre os
# recortes. O tratamento definitivo dos símbolos fica para a limpeza.

# %%
producao = pam[pam["Variável (Código)"] == "214"].assign(
    t=lambda d: pd.to_numeric(d["Valor"], errors="coerce")
)
for ano in ["2001", "2025"]:
    do_ano = producao[producao["Ano"] == ano].set_index("Município (Código)")["t"]
    total_sp = do_ano.sum()
    print(f"\nProdução de cana em {ano} (t), soma dos municípios")
    for rotulo, ids in [
        ("Estado", do_ano.index),
        ("Mesorregião", meso["id"]),
        ("Região intermediária", inter["id"]),
        ("Só na mesorregião", so_meso["id"]),
        ("Só na região intermediária", so_inter["id"]),
    ]:
        soma = do_ano.reindex(ids).sum()
        print(f"  {rotulo:<28}{soma:>15,.0f}  ({soma / total_sp:6.1%} do estado)")
