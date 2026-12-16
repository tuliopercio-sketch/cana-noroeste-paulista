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

Os códigos usados estão em [src/config.py](src/config.py). As URLs e a data da
coleta estão em [dados/brutos/LEIAME.md](dados/brutos/LEIAME.md).

## Como reproduzir

Requer Python 3.11 ou superior. A partir da raiz do projeto:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/macOS
pip install -r requirements.txt
python -m src.pipeline          # coleta e limpeza
```

A coleta grava em `dados/brutos/` as respostas das APIs, em JSON e em CSV.
Esses arquivos já estão versionados, então a análise pode ser reproduzida mesmo
que a API mude. Se eles já existem, o pipeline não baixa de novo; para
atualizá-los, use `python -m src.pipeline --atualizar`. Para refazer só a
limpeza:

```
python -m src.limpeza
pytest
```

A limpeza grava `dados/tratados/cana_municipios_sp.csv`, descrito em
[docs/dicionario_dados.md](docs/dicionario_dados.md).

## Estrutura

```
dados/brutos/      respostas das APIs, como vieram
dados/tratados/    dados limpos
src/               código do pipeline
notebooks/         inspeção e análise
docs/              registro de decisões e dicionário de dados
tests/             testes da limpeza
```

## Status

Etapa 2 de 5: limpeza concluída. Recorte regional: região intermediária de
São José do Rio Preto (ver [docs/decisoes.md](docs/decisoes.md)).
