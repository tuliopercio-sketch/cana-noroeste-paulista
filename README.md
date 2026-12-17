# Panorama da cana-de-açúcar no Noroeste Paulista

Análise de dados públicos do IBGE sobre a cana-de-açúcar nos municípios do
Noroeste Paulista, de 2001 a 2025.

## Pergunta central

Como evoluíram área colhida, produção e produtividade da cana no Noroeste
Paulista nos últimos 25 anos, quais municípios puxaram essa evolução, e a
produtividade da região acompanha a média do estado de São Paulo?

As perguntas detalhadas estão em [CLAUDE.md](CLAUDE.md).

## Fontes

- IBGE, Produção Agrícola Municipal (PAM), tabela 1612 do SIDRA, com área
  colhida, quantidade produzida, rendimento médio e valor da produção da
  cana-de-açúcar nos municípios de SP.
- IBGE, API de Localidades, com municípios de SP e suas divisões regionais
  (micro e mesorregião, regiões imediata e intermediária).
- IBGE, API de Malhas, com a malha municipal de SP, usada só no mapa.

Os códigos usados estão em [src/config.py](src/config.py). As URLs e a data da
coleta estão em [dados/brutos/LEIAME.md](dados/brutos/LEIAME.md).

## Limitações dos dados

Os números abaixo se referem aos 100 municípios do recorte, de 2001 a 2025
(2.500 município-anos), e saem do log de `python -m src.limpeza`. Nenhum valor
foi excluído ou corrigido: os casos estão marcados em colunas booleanas do
arquivo tratado, descritas em [docs/dicionario_dados.md](docs/dicionario_dados.md).

- **Rendimentos fora do padrão do município** (`alerta_rendimento`): 7
  município-anos têm rendimento abaixo da metade ou acima do dobro da mediana
  do próprio município. As análises de produtividade (perguntas 3 e 4) serão
  feitas com e sem esses casos.
- **Valores repetidos** (`repete_ano_anterior`): 427 município-anos repetem
  exatamente a área colhida e a produção do ano anterior, o que sugere
  estimativa repetida pelo informante. É uma limitação da fonte: nesses anos a
  PAM não registra variação, inclusive eventuais quedas de produtividade.
- **Zeros no meio da série** (`zero_intermitente`): 23 município-anos têm área
  colhida zero entre anos com área positiva. Foram mantidos como zero, como o
  IBGE informa.
- **Valores redondos**: em 2025, 85 dos 98 municípios do recorte com área
  colhida têm rendimento inteiro em t/ha e 70 têm área múltipla de 100 ha (em
  2001, 56 e 34 de 62). O padrão sugere valores estimados, e não medidos, e
  limita a precisão das comparações de rendimento: diferenças abaixo de
  2 t/ha não são tratadas como relevantes (decisão 014). O ano de 2005 foge
  do padrão: só 1 dos 73 municípios com área tem rendimento inteiro e 3 têm
  área múltipla de 100 ha. As notas técnicas das publicações da PAM de 2005
  e 2006 não registram mudança de método nem revisão que explique a
  diferença; fica registrado como observação, sem causa atribuída.
- **Variações grandes concentradas entre 2006 e 2009**: das 295 variações de
  área colhida acima de 50% entre anos consecutivos, 139 têm como ano final
  2006, 2007, 2008 ou 2009. No mesmo período estão 4 dos 7 alertas de
  rendimento e 12 dos 23 zeros intermitentes. Fica registrado como
  observação: só com a PAM não é possível dizer se a concentração reflete
  mudança real na área ou na forma de estimar os dados.

## Como reproduzir

Requer Python 3.11 ou superior; testado com Python 3.15.2 no Windows. A partir
da raiz do projeto:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/macOS
pip install -r requirements.txt
python -m src.pipeline          # coleta, limpeza e banco
```

A coleta grava em `dados/brutos/` as respostas das APIs, em JSON e em CSV.
Esses arquivos já estão versionados, então a análise pode ser reproduzida mesmo
que a API mude. Se eles já existem, o pipeline não baixa de novo; para
atualizá-los, use `python -m src.pipeline --atualizar`. Cada etapa também
roda isolada:

```
python -m src.limpeza           # gera o CSV tratado a partir dos brutos
python -m src.banco             # recria o banco SQLite a partir do CSV
pytest
```

A limpeza grava `dados/tratados/cana_municipios_sp.csv`, descrito em
[docs/dicionario_dados.md](docs/dicionario_dados.md). O banco
`dados/tratados/cana.sqlite` não é versionado: é recriado a partir do CSV.
As consultas de `sql/` rodam sobre ele, em qualquer cliente SQLite.

A malha municipal vem da API de Malhas do IBGE (`src/malha.py`), e não do
pacote geobr: a versão atual do geobr (2.1.1) falha com o duckdb 2.x, do qual
depende, e o duckdb 1.x não tem pacote para Python 3.15 (decisão 017).

### Notebooks

Há um notebook por pergunta do [CLAUDE.md](CLAUDE.md), de
`notebooks/01_evolucao_regional.ipynb` a `notebooks/04_quedas_produtividade.ipynb`.
Eles leem o banco pelas consultas de `sql/`, então rode o pipeline antes. Para
executar um notebook e gravar as saídas, a partir da raiz:

```
jupyter execute --inplace notebooks/01_evolucao_regional.ipynb
```

Também é possível abri-los no Jupyter ou no VS Code, com o kernel do `.venv`.
Cada execução regrava as figuras em `relatorios/figuras/`. O mapa usa a malha
de `dados/brutos/malha_municipios_sp.geojson`, que já está versionada; para
baixá-la de novo, use `python -m src.malha --atualizar`.

## Estrutura

```
dados/brutos/      respostas das APIs, como vieram
dados/tratados/    dados limpos
src/               código do pipeline
sql/               consultas, uma por pergunta
notebooks/         inspeção dos brutos (00) e análise, um por pergunta (01 a 04)
relatorios/figuras gráficos exportados pelos notebooks
docs/              registro de decisões e dicionário de dados
tests/             testes da limpeza
```

## Status

Etapa 4 de 5: notebooks de análise concluídos, em revisão. Recorte regional:
região intermediária de São José do Rio Preto (ver
[docs/decisoes.md](docs/decisoes.md)).
