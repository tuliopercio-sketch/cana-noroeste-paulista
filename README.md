# Panorama da cana-de-açúcar no Noroeste Paulista

Fiz esse projeto porque a cana faz parte do meu dia a dia. Trabalho numa empresa do setor sucroenergético aqui na região e queria entender, com dados, o que aconteceu com a cana no Noroeste Paulista nos últimos 25 anos. Também foi uma forma de colocar em prática o que venho estudando de análise de dados.

Resumindo o que encontrei: a área de cana na região mais que quadruplicou desde 2001, mas o rendimento por hectare praticamente não saiu do lugar. A região cresceu ocupando mais terra, e não produzindo mais em cada hectare.

Usei só dados públicos do IBGE, da Produção Agrícola Municipal (PAM), para os 100 municípios da região intermediária de São José do Rio Preto.

## O que os dados mostram

### A área cresceu muito, o rendimento não

Em 2001 a região colhia 226 mil hectares de cana. Em 2025 foram 941 mil, ou seja, 4,16 vezes mais. A produção foi de 17,5 para 77,6 milhões de toneladas. A maior parte disso aconteceu rápido: 61,2% do aumento líquido da área foi entre 2005 e 2010. Depois de 2013 a área praticamente estabilizou, entre 856 mil e 956 mil hectares.

![Área colhida e produção](relatorios/figuras/01_area_producao_regiao.png)

O rendimento conta outra história. Em 2001 eram 77,2 toneladas por hectare, e em 2025 foram 82,4. É um aumento de 6,7% em 25 anos, enquanto a área subiu 316%. No meio do caminho a série sobe e desce bastante: o melhor ano foi 2007 (89,4 t/ha) e o pior foi 2014 (72,8 t/ha).

![Rendimento da região](relatorios/figuras/01_rendimento_regiao.png)

A cana também não está espalhada por igual. Em 2023–2025, só 23 dos 100 municípios somavam metade da área colhida da região.

![Mapa da área colhida](relatorios/figuras/01_mapa_area_colhida.png)

### Nenhum município domina a produção

Eu esperava que poucos municípios concentrassem quase tudo, mas não é assim. Em 2025 o maior produtor foi Novo Horizonte, com 4,7% da produção da região, e os dez maiores juntos somaram 29,8%.

![Maiores produtores](relatorios/figuras/02_maiores_produtores.png)

Comparando a média de 2001–2003 com a de 2023–2025, 94 municípios aumentaram a área de cana e só 5 diminuíram. O caso mais impressionante é José Bonifácio, que saiu de 767 hectares para mais de 35 mil.

![Variação da área por município](relatorios/figuras/02_variacao_area_municipios.png)

### A região rende mais que o resto do estado

Comparei o rendimento da região com o do restante de São Paulo. A região ficou mais de 2 t/ha acima em 13 dos 25 anos. De 2022 a 2025 a diferença foi de 3,8, 7,8, 3,8 e 6,1 t/ha. Testei essa comparação tirando os valores suspeitos e os valores repetidos (explico isso mais abaixo), e a diferença continuou acima de 2 t/ha em todos esses anos.

![Rendimento da região e do restante do estado](relatorios/figuras/03_rendimento_regiao_estado.png)

### 2014 e 2024 foram anos de queda geral

Considerei que um município teve queda quando o rendimento caiu mais de 2 t/ha em relação ao ano anterior. Em 2014, isso aconteceu em 75% dos municípios, e o rendimento da região caiu 9,9 t/ha. Em 2024 foram 52% dos municípios, com queda de 5,9 t/ha. Ainda não cruzei com dados de clima, então não afirmo o motivo. Mas é o próximo passo.

![Quedas de produtividade](relatorios/figuras/04_quedas_produtividade.png)

## Problemas nos dados

Essa foi a parte mais trabalhosa: coletar os dados e organizar tudo de um jeito que fizesse sentido. Os dados do IBGE têm algumas manias que mudam o resultado se você não prestar atenção.

O IBGE usa símbolos no lugar de números. O "-" quer dizer zero de verdade, enquanto "..." quer dizer que o dado não existe. Se você trata tudo como vazio, os totais ficam errados. Separei cada caso.

Muitos números são redondos. Em vários anos, a maioria dos municípios tem rendimento inteiro e área múltipla de 100 hectares, o que indica estimativa. Por isso não levo a sério diferenças de rendimento menores que 2 t/ha.

Também tem muito valor repetido. Em 427 casos da região, a área e a produção de um ano são idênticas às do ano anterior, o que parece estimativa copiada. Isso pode esconder quedas reais.

Achei alguns valores impossíveis, como Jaci em 2006 com 250 t/ha. Não apaguei nem corrigi nada. Marquei esses casos e rodei as análises com e sem eles, para ver se a conclusão mudava.

Por fim, o valor da produção está em reais de cada ano, sem correção pela inflação. Por isso não usei esse valor para comparar anos.

Todas as decisões que tomei durante o tratamento estão em [docs/decisoes.md](docs/decisoes.md), com o motivo de cada uma.

## Como rodar

Precisa de Python 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

Para montar a base e abrir o dashboard:

```bash
python -m src.pipeline
streamlit run app/app.py
```

O pipeline usa os dados que já estão salvos em `dados/brutos/`. Para baixar tudo de novo do IBGE, rode `python -m src.coleta --atualizar`.

Se for só para rodar o dashboard, o `requirements.txt` basta. O `requirements-dev.txt` traz também o Jupyter e o pytest, para os notebooks e os testes (`pytest`).

## Como o projeto está organizado

```
dados/brutos/       dados do IBGE do jeito que vieram
dados/tratados/     dados limpos (CSV e banco SQLite)
src/                coleta, limpeza, banco e gráficos
sql/                consultas usadas nas análises
notebooks/          uma análise por pergunta
app/                dashboard em Streamlit
relatorios/figuras/ gráficos finais
docs/               decisões e dicionário de dados
tests/              testes
```

## O que quero fazer depois

Quero deixar o dashboard mais bonito e mais interativo. Também quero cruzar esses dados com dados de chuva e temperatura, para entender o que aconteceu em 2014 e 2024.

## Fontes

- IBGE, Produção Agrícola Municipal, tabela 1612 do SIDRA
- IBGE, API de Localidades
- IBGE, API de Malhas Territoriais
