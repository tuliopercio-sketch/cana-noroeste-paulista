# Panorama da cana-de-açúcar no Noroeste Paulista

Análise da cana-de-açúcar nos 100 municípios da região intermediária de São
José do Rio Preto, de 2001 a 2025, com dados da Produção Agrícola Municipal
(PAM) do IBGE. A área colhida na região mais que quadruplicou no período, de
226 mil para 941 mil ha, e 61,2% do aumento ocorreu entre 2005 e 2010; o
rendimento por hectare não acompanhou e terminou 6,7% acima do de 2001. A
produção é distribuída entre muitos municípios, e a região rende mais que o
restante do estado, com diferença acima de 2 t/ha em todos os anos desde
2022. Em 2014 e 2024, mais da metade dos municípios comparados teve queda de
rendimento de mais de 2 t/ha sobre o ano anterior.

## Principais resultados

Os números abaixo saem dos notebooks de `notebooks/`, que leem o banco pelas
consultas de `sql/`. As perguntas estão em [CLAUDE.md](CLAUDE.md).

### 1. Evolução de área, produção e rendimento

A área colhida passou de 226 mil ha em 2001 para 941 mil ha em 2025 (4,16
vezes), e a produção, de 17,5 para 77,6 milhões de t (4,44 vezes). Do aumento
líquido de área, 61,2% ocorreu entre 2005 e 2010. O rendimento da região foi de
77,2 t/ha em 2001 e de 82,4 t/ha em 2025 (+6,7%, contra +316,4% da área) e
oscilou entre 72,8 t/ha (2014) e 89,4 t/ha (2007).

![Área colhida e produção da região](relatorios/figuras/01_area_producao_regiao.png)

![Rendimento da região](relatorios/figuras/01_rendimento_regiao.png)

Ressalva: sem os casos com alerta de rendimento, o rendimento muda no máximo
1,1 t/ha (2007), abaixo do limiar de relevância de 2 t/ha.

### 2. Concentração e crescimento por município

A produção é distribuída: em 2025 nenhum município passou de 5% da produção da
região (o maior, Novo Horizonte, teve 4,7%), e os dez maiores somaram 29,8%. Na
média de 2023–2025, 23 dos 100 municípios concentram metade da área colhida.
Entre as médias de 2001–2003 e 2023–2025, 94 municípios ampliaram a área
colhida e 5 reduziram; os maiores aumentos foram os de José Bonifácio (35,2
mil ha), Palestina (26,8 mil ha) e Tanabi (25,3 mil ha).

![Maiores produtores da região em 2025](relatorios/figuras/02_maiores_produtores.png)

Ressalva: a lista de maiores produtores usa um único ano; em Riolândia, área e
produção de 2025 repetem as de 2024.

### 3. Rendimento da região e do restante do estado

As duas séries sobem e descem juntas, com a região acima na maior parte do
período. A diferença passa de 2 t/ha em 13 dos 25 anos com todos os dados (13
sem os casos com alerta de rendimento e 15 sem os valores repetidos), e 11
anos ficam acima desse limiar nas três versões. De 2022 a 2025 a diferença
passou de 2 t/ha em todos os anos e nas três versões: com todos os dados, 3,8,
7,8, 3,8 e 6,1 t/ha; o menor valor em qualquer versão é 3,0 t/ha (2024, sem
os valores repetidos).

![Rendimento da região e do restante do estado](relatorios/figuras/03_rendimento_regiao_estado.png)

Ressalva: o limiar de 2 t/ha é uma regra de leitura, não um teste estatístico;
a PAM não publica o erro das estimativas municipais.

### 4. Anos de queda generalizada de produtividade

Pelo critério da decisão 016 (mais da metade dos municípios comparados com
queda de rendimento de mais de 2 t/ha, com e sem os pares marcados), houve
queda generalizada em 2014 e 2024. Em 2014, 75,0% dos municípios tiveram queda
(81,5% sem os pares marcados), e o rendimento do conjunto caiu 9,9 t/ha; em
2024, 52,0% (63,0%), com queda de 5,9 t/ha. 2012 e 2021 são casos frágeis: só
passam da metade sem os pares marcados (55,6% e 57,8%; com todos os pares,
46,9% e 48,5%).

![Proporção de municípios com queda de rendimento](relatorios/figuras/04_quedas_produtividade.png)

Ressalva: a análise identifica os anos, sem atribuir causa.

## Limitações dos dados

Os números abaixo se referem aos 100 municípios do recorte, de 2001 a 2025
(2.500 município-anos), e saem do log de `python -m src.limpeza`. Nenhum valor
foi excluído ou corrigido: os casos estão marcados em colunas booleanas do
arquivo tratado, descritas em [docs/dicionario_dados.md](docs/dicionario_dados.md).

- **Rendimentos fora do padrão do município** (`alerta_rendimento`): 7
  município-anos têm rendimento abaixo da metade ou acima do dobro da mediana
  do próprio município. As análises de rendimento (perguntas 1, 3 e 4) foram
  feitas com e sem esses casos.
- **Valores repetidos** (`repete_ano_anterior`): 427 município-anos repetem
  exatamente a área colhida e a produção do ano anterior, o que sugere
  estimativa repetida pelo informante. É uma limitação da fonte: nesses anos a
  PAM não registra variação, inclusive eventuais quedas de produtividade. As
  perguntas 3 e 4 também foram analisadas sem esses casos.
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
- **Valor da produção em termos nominais**: o valor da produção está em mil
  reais correntes de cada ano (decisão 005) e não foi usado nas análises.
- **Comparação com o estado**: a pergunta 3 compara a região com o restante do
  estado (os municípios de SP fora do recorte), não com a média de SP, que
  inclui a própria região.

## Decisões metodológicas

O registro completo, com alternativas e motivos, está em
[docs/decisoes.md](docs/decisoes.md).

- Recorte: região intermediária de São José do Rio Preto, 100 municípios
  (decisão 001).
- Símbolos do IBGE: `-` vira zero; `..`, `...` e `X` viram dado ausente, sem
  imputação (decisão 003).
- Casos suspeitos são marcados, não excluídos nem corrigidos, e as análises de
  rendimento são repetidas sem eles (decisões 008 a 010).
- Diferenças de rendimento de até 2 t/ha não são tratadas como relevantes, e
  nada é arredondado antes das comparações (decisões 014 e 018).
- Queda generalizada: mais da metade dos municípios com queda de rendimento de
  mais de 2 t/ha sobre o ano anterior, com e sem os casos marcados (decisão
  016).

## Como reproduzir

Requer Python 3.12 ou superior; testado com Python 3.12.10 e 3.15.2 no
Windows (decisão 019). A partir da raiz do projeto:

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/macOS
pip install -r requirements-dev.txt
python -m src.pipeline          # coleta, limpeza e banco
```

As dependências estão em dois arquivos, com versões fixadas:
`requirements.txt` tem só o necessário para o pipeline e o dashboard;
`requirements-dev.txt` inclui esse arquivo e acrescenta o Jupyter, o executor
de notebooks (nbclient) e o pytest. Para rodar só o pipeline e o dashboard,
basta `pip install -r requirements.txt`; os notebooks e os testes precisam do
`requirements-dev.txt`.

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

### Fontes

- IBGE, Produção Agrícola Municipal (PAM), tabela 1612 do SIDRA, com área
  colhida, quantidade produzida, rendimento médio e valor da produção da
  cana-de-açúcar nos municípios de SP.
- IBGE, API de Localidades, com municípios de SP e suas divisões regionais
  (micro e mesorregião, regiões imediata e intermediária).
- IBGE, API de Malhas, com a malha municipal de SP, usada só no mapa.

Os códigos usados estão em [src/config.py](src/config.py). As URLs e a data da
coleta estão em [dados/brutos/LEIAME.md](dados/brutos/LEIAME.md).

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

### Dashboard

O dashboard (`app/app.py`, em Streamlit) abre com os números do último ano
do intervalo escolhido e tem uma aba por pergunta, mais uma sobre os dados.
Cada aba começa pela pergunta e pela resposta, calculada a cada execução, e
usa as mesmas figuras dos notebooks. Os filtros de intervalo de anos e de
município ficam no topo. Por padrão os gráficos mostram todos os dados; as
versões sem os casos marcados ficam em "Ajustes metodológicos" (decisão
021), e "Ver tabela" mostra os números de cada gráfico, com download em CSV.
Para rodar localmente, a partir da raiz e com o ambiente ativado:

```
streamlit run app/app.py
```

O dashboard lê o banco SQLite; se ele não existir, é recriado a partir do CSV
tratado, sem baixar nada. Quando o intervalo de anos ou a versão escolhida não
sustentam a conclusão de um título, o gráfico recebe um título descritivo.

Para publicar no Streamlit Community Cloud: arquivo principal `app/app.py`,
Python 3.12 em "Advanced settings" (a plataforma não lê arquivo de versão do
Python; decisão 019). A plataforma instala só o `requirements.txt` da raiz,
sem as dependências de desenvolvimento.

## Estrutura

```
dados/brutos/      respostas das APIs, como vieram
dados/tratados/    dados limpos (CSV; o banco SQLite é gerado a partir dele)
src/               código do pipeline e das figuras; src/fontes/ tem a fonte das figuras
sql/               consultas, uma por pergunta, e as auxiliares do dashboard
notebooks/         inspeção dos brutos (00) e análise, um por pergunta (01 a 04)
relatorios/figuras gráficos exportados pelos notebooks
app/               dashboard em Streamlit
docs/              registro de decisões e dicionário de dados
tests/             testes da limpeza, do banco, das figuras e do dashboard
```

## Próximos passos

- Cruzar os anos de queda generalizada (2014 e 2024) e os casos frágeis (2012
  e 2021) com dados de clima do INMET ou do NASA POWER, para investigar se
  coincidem com déficit hídrico ou temperaturas extremas.
- Deflacionar o valor da produção, hoje em reais correntes de cada ano
  (decisão 005), para comparar valores entre anos.
