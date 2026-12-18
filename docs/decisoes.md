# Registro de decisões

Cada entrada traz data, o que foi decidido, alternativas consideradas e motivo.
Os números citados vêm de `notebooks/00_inspecao_brutos.py`.

---

## 001. Recorte regional de "Noroeste Paulista"

- **Data:** 2026-12-16
- **Status:** decidido, confirmado pelo autor em 2026-12-16

### Contexto

O IBGE oferece duas divisões regionais para os municípios, ambas disponíveis
na API de Localidades:

- **Mesorregião geográfica** (divisão de 1989/1990, substituída em 2017).
  A mesorregião de São José do Rio Preto tem 109 municípios.
- **Região geográfica intermediária** (divisão de 2017, vigente).
  A região intermediária de São José do Rio Preto tem 100 municípios.

Os dois recortes têm 96 municípios em comum.

- **Só na mesorregião (13):** Auriflama, Gastão Vidigal, General Salgado,
  Guzolândia, Magda, Monções, Nova Castilho, Nova Luzitânia e Zacarias, que
  na divisão de 2017 vão para a região intermediária de Araçatuba. Cajobi,
  Guaraci, Olímpia e Severínia vão para a de Ribeirão Preto (região imediata
  de Barretos).
- **Só na região intermediária (4):** Fernando Prestes, Pirangi e Vista
  Alegre do Alto, vindos da mesorregião de Ribeirão Preto, e Suzanápolis,
  vinda da mesorregião de Araçatuba.

Peso na produção de cana, pela soma dos municípios com valor numérico:

| Recorte | 2001 (% do estado) | 2025 (% do estado) |
|---|---|---|
| Mesorregião | 9,6 | 20,7 |
| Região intermediária | 8,8 | 18,5 |
| Só na mesorregião | 1,5 | 2,9 |
| Só na região intermediária | 0,7 | 0,7 |

A diferença entre os recortes cresceu de 0,8 para 2,2 pontos percentuais da
produção estadual. Em 2025, os municípios que só estão na mesorregião somam
12,1 milhões de toneladas.

Nenhum município dos dois recortes tem o símbolo `...` (dado não disponível)
no período de 2001 a 2025, então a escolha não esbarra em lacunas.

### Alternativas

**Mesorregião de São José do Rio Preto**

- Prós: é o recorte que a literatura e a imprensa costumam chamar de Noroeste
  Paulista. Vigorou durante a maior parte da série analisada. Inclui Olímpia e
  a microrregião de Auriflama, áreas canavieiras de peso.
- Contras: o IBGE a substituiu em 2017 e não a usa em publicações novas.
  Divulgações futuras por região exigiriam reagregar município a município.

**Região intermediária de São José do Rio Preto**

- Prós: é a divisão oficial vigente. Foi definida pela rede urbana, com
  municípios agrupados pela influência de São José do Rio Preto, critério
  fácil de explicar. É compatível com as publicações atuais do IBGE.
- Contras: deixa de fora Olímpia e a microrregião de Auriflama, que fazem
  parte do que comumente se entende por Noroeste Paulista. É menos conhecida
  fora do meio técnico.

**Região Administrativa de São José do Rio Preto (governo estadual)**

- Considerada, mas descartada: não está na API do IBGE, e a lista de
  municípios teria de ser mantida à mão.

Nos dois recortes, o conjunto de municípios é fixo e vale para todos os anos.
A PAM traz os mesmos 642 municípios em cada ano de 2001 a 2025, então nenhum
município entra ou sai da série no meio do período.

### Recomendação

Usar a **região intermediária de São José do Rio Preto**. É a divisão oficial
vigente, tem um critério de formação objetivo e é a que o IBGE vai continuar
usando. O código deve manter o recorte em `src/config.py`, para que a troca
pela mesorregião seja uma linha. Se o autor preferir, as perguntas 1 e 2 podem
ser repetidas com a mesorregião como verificação de sensibilidade.

### Decisão

Confirmada a **região intermediária de São José do Rio Preto** (100
municípios). O recorte está em `src/config.py` (`RECORTE_COLUNA` e
`RECORTE_NOME`) e define a coluna `noroeste` do arquivo tratado. O arquivo
mantém também a coluna `mesorregiao`, para a verificação de sensibilidade.

---

## 002. Período analisado

- **Data:** 2026-12-16
- **Status:** decidido
- **Decisão:** de 2001 a 2025, com os anos fixos em `src/config.py`
  (`ANO_INICIAL`, `ANO_FINAL`).
- **Alternativas:** usar `last 25` na URL do SIDRA, que sempre traz os 25
  anos mais recentes.
- **Motivo:** o projeto pede os últimos 25 anos, e 2025 é o último ano nos
  metadados da tabela 1612 em 2026-12-16. Com os anos fixos, a coleta
  reproduz o mesmo resultado depois que o IBGE publicar 2026. Ampliar o
  período passa a ser uma decisão registrada, não um efeito colateral.

---

## 003. Tratamento dos símbolos de dado ausente do IBGE

- **Data:** 2026-12-16
- **Status:** decidido

### Fonte da convenção

Seção "Convenções" das notas técnicas da PAM 2024 (v. 51):
https://biblioteca.ibge.gov.br/visualizacao/periodicos/66/pam_2024_v51_br_notas_tecnicas.pdf
(a página de ajuda do SIDRA não aceita acesso automatizado; o PDF traz a
mesma lista de símbolos).

| Símbolo | Significado segundo o IBGE | Valor tratado | `situacao_*` |
|---|---|---|---|
| `-` | zero não resultante de arredondamento | 0 | `zero_absoluto` |
| `..` | não se aplica dado numérico | ausente | `nao_se_aplica` |
| `...` | dado numérico não disponível | ausente | `nao_disponivel` |
| `x` | omitido para evitar a individualização da informação | ausente | `omitido` |
| `0` | zero resultante de arredondamento de um valor positivo | 0 | `zero_arredondado` |
| número | valor informado | o número | `numerico` |

### Decisão

- Cada variável ganha uma coluna `situacao_<variavel>` com a origem do valor.
  Assim é possível contar, depois da limpeza, quantos valores eram ausentes,
  quantos eram zero absoluto e quantos eram zero por arredondamento.
- Um símbolo que não esteja na tabela acima interrompe a limpeza com erro.
- O `x` é aceito em maiúscula e minúscula: as notas usam minúscula, e tabelas
  do SIDRA costumam mostrar maiúscula.

### Alternativas

- Converter tudo que não é número em ausente (`errors="coerce"`). Descartada:
  o `-` é informação (não houve colheita) e trataria municípios sem cana
  como lacunas.
- Uma única coluna de "dado ausente" em vez de uma por variável. Descartada:
  nos brutos, a contagem de `-` difere entre variáveis no mesmo município e
  ano (ver `notebooks/00_inspecao_brutos.py`).

### Consequências a observar

- Nos dados de 2001 a 2025 só aparecem `-`, `...` e o zero numérico; não há
  `..` nem `x`. As contagens por variável são registradas no log de
  `python -m src.limpeza`.
- O rendimento com `-` vira 0 t/ha nos anos sem colheita. Uma média simples de
  `rendimento_t_ha` entre municípios ou anos é puxada para baixo por esses
  zeros; o rendimento de uma região deve ser calculado como soma da produção
  dividida pela soma da área. **Revisto na decisão 007:** o rendimento sem
  área colhida passou a ser ausente.

---

## 004. Unidades das variáveis

- **Data:** 2026-12-16
- **Status:** decidido
- **Decisão:** a unidade é lida da coluna "Unidade de Medida" da resposta do
  SIDRA e convertida pela tabela `UNIDADES` de `src/limpeza.py`. O rendimento
  chega em quilogramas por hectare e é dividido por 1000 para t/ha. Área (ha),
  produção (t) e valor (mil reais) não mudam. A unidade vai no nome da coluna.
- **Alternativas:** fixar o fator de conversão por código de variável.
  Descartada: se o IBGE mudar a unidade de uma variável, a conversão erraria
  em silêncio. Com a leitura da unidade, uma unidade não prevista, ou duas
  unidades na mesma variável, interrompem a limpeza.
- **Motivo:** t/ha é a unidade usual de produtividade da cana e deixa o
  rendimento na mesma escala de produção (t) e área (ha). A conversão é feita
  por divisão, e não por multiplicação por 0,001, porque a multiplicação gera
  resíduos de ponto flutuante (75100 × 0,001 = 75,10000000000001).

---

## 005. Valor da produção em termos nominais

- **Data:** 2026-12-16
- **Status:** deflação pendente
- **Decisão:** nesta etapa o valor da produção fica nominal, na coluna
  `valor_nominal_mil_reais`. Ele não pode ser comparado entre anos antes da
  correção pela inflação.
- **Sugestão para a etapa de análise:** deflacionar pelo **IPCA** (IBGE),
  levando todos os anos a reais do último ano da série.
- **Alternativas:**
  - IPCA: índice oficial de inflação ao consumidor. O resultado se lê como
    poder de compra em reais de hoje, interpretação fácil de explicar.
  - IGP-DI (FGV): 60% do índice vem dos preços ao produtor (IPA), que incluem
    produtos agropecuários. É usado em séries de preços agrícolas, mas,
    por conter preços do próprio setor, parte da variação de preço da cana
    seria descontada junto com a inflação.
- **Motivo da pendência:** a deflação exige uma nova fonte (série do índice)
  e só é necessária quando o valor for comparado entre anos.

---

## 006. Municípios mantidos no arquivo tratado

- **Data:** 2026-12-16
- **Status:** decidido
- **Decisão:** o arquivo tratado tem todos os municípios de SP presentes na
  PAM, não só os do recorte, porque o estado é a base de comparação da
  pergunta 3. A junção com as localidades parte da PAM: um código da PAM
  sem par nas localidades ficaria no arquivo sem região. Os três municípios
  das localidades que não aparecem na PAM (Diadema, Ilha Comprida e São
  Caetano do Sul) não ganham linhas.
- **Alternativas:** criar linhas vazias para esses três municípios.
  Descartada: seriam 75 linhas com todos os valores ausentes, que se
  confundiriam com o `...` do IBGE nas contagens de dados ausentes.
- **Motivo:** nenhum dos três está no recorte, e a ausência deles na PAM é
  apontada pela verificação `codigos_sem_par` a cada execução.

---

## 007. Rendimento sem área colhida

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** quando a área colhida é zero, `rendimento_t_ha` fica ausente
  (NaN), mesmo que o IBGE informe `-`. A coluna `situacao_rendimento`
  continua `zero_absoluto`, para que o símbolo original possa ser rastreado.
- **Alternativas:** manter 0 t/ha, como na convenção literal do `-`
  (decisão 003). Descartada: o rendimento é a razão entre produção e área
  colhida, e sem área a razão é indefinida. Um zero entraria em médias e
  medianas como produtividade nula.
- **Consequência:** a verificação de anos faltantes passou a usar as colunas
  `situacao_*` em vez dos NaN, para não confundir esses anos com dado ausente.
  Nos dados de 2001 a 2025, todo `-` no rendimento ocorre em município-ano
  com área colhida zero (contagens no log de `python -m src.limpeza`).

---

## 008. Marcação de rendimentos implausíveis (`alerta_rendimento`)

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** nenhum rendimento é excluído ou corrigido. A coluna booleana
  `alerta_rendimento` marca o município-ano cujo rendimento é menor que 0,5
  vez ou maior que 2 vezes a mediana do rendimento do próprio município na
  série de 2001 a 2025. Os limites estão em `LIMITES_ALERTA_RENDIMENTO`, em
  `src/limpeza.py`. A mediana ignora os anos sem área colhida (decisão 007).
- **Alternativas:**
  - Limites fixos (abaixo de 40 ou acima de 130 t/ha), usados apenas para
    dimensionar o problema na primeira revisão. Descartados: a produtividade
    normal varia entre municípios, e um limite fixo marca municípios
    inteiros em vez de anos fora do padrão.
  - Excluir ou substituir os casos. Descartado: não há como saber, só com a
    PAM, se o erro está na área, na produção ou em nenhuma das duas.
- **Uso nas análises:** as análises das perguntas 3 e 4 serão feitas com e
  sem os casos marcados (análise de sensibilidade).

---

## 009. Marcação de valores repetidos (`repete_ano_anterior`)

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** a coluna booleana `repete_ano_anterior` marca o município-ano
  cuja área colhida e cuja produção são idênticas às do ano imediatamente
  anterior. Os valores não são alterados. O caso é tratado como limitação da
  fonte (ver "Limitações dos dados" no README).
- **Critério:** exige área colhida positiva. Dois anos seguidos com área zero
  repetem a ausência de cana e não indicam estimativa repetida, por isso não
  são marcados.
- **Alternativas:** marcar só a área, ou só a produção. Descartado: repetir os
  dois valores ao mesmo tempo é o sinal mais forte de que o informante
  repetiu a estimativa do ano anterior, e mudanças reais raramente deixam os
  dois idênticos.
- **Consequência para as análises:** um valor repetido esconde a variação do
  ano, inclusive quedas de produtividade (pergunta 4).

---

## 010. Marcação de zeros no meio da série (`zero_intermitente`)

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** a área zero no meio da série é mantida como zero, conforme o
  IBGE informa. A coluna booleana `zero_intermitente` marca o município-ano
  com área colhida zero que tem área positiva em algum ano anterior e em
  algum ano posterior do mesmo município.
- **Critério:** zeros no início da série (antes da primeira colheita) e no
  fim (depois da última) não são marcados, porque podem ser entrada ou saída
  real da cultura. Valores ausentes não contam como zero.
- **Alternativas:** substituir o zero por ausente ou interpolar. Descartado:
  a PAM informa zero absoluto (`-`), e não há outra fonte no projeto para
  saber se houve colheita.
- **Consequência para as análises:** somas regionais e séries por município
  incluem esses zeros. Uma queda de área seguida de recuperação deve ser
  conferida contra esta marcação antes de ser interpretada.

---

## 011. Inconsistências menores fora do recorte

- **Data:** 2026-12-16
- **Status:** decidido pelo autor: só documentar, sem corrigir nem marcar
- **Casos:** nenhum está no recorte.
  - Natividade da Serra, 2006: rendimento informado de 90 t/ha contra
    86,4 t/ha calculado (432 t em 5 ha). Único caso da verificação
    `rendimento_divergente` no log de `python -m src.limpeza`.
  - Águas de São Pedro, 2010: área e produção com `-` (zero absoluto), mas
    valor da produção com `0`, que pela convenção é um valor positivo
    arredondado para zero.
  - Igaratá (2002), Itapura (2004) e Tupi Paulista (2004): área e produção
    com `0` (positivo arredondado), mas rendimento com `-` (zero absoluto).
- **Como reencontrar:** os quatro últimos são os município-anos do arquivo
  tratado com alguma coluna `situacao_*` igual a `zero_arredondado`.
- **Motivo:** os casos envolvem valores de no máximo alguns hectares, ficam
  fora do recorte e não mudam totais estaduais de forma perceptível.

---

## 012. Coleta não baixa de novo os dados existentes

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** `python -m src.coleta` e `python -m src.pipeline` não baixam
  nada se todos os arquivos de `dados/brutos/` já existirem. Para baixar de
  novo, use `--atualizar`. Se faltar algum arquivo, a coleta é refeita por
  inteiro, para que os JSONs, os CSVs e o `LEIAME.md` venham da mesma data.
- **Alternativas:** baixar sempre (comportamento anterior). Descartada: cada
  execução do pipeline sobrescreveria os brutos versionados e a data da
  coleta, e o IBGE pode revisar o ano anterior a cada divulgação. Os
  resultados mudariam sem uma decisão explícita.

---

## 013. Banco SQLite fora do controle de versão

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** `dados/tratados/cana.sqlite` está no `.gitignore`. O banco é
  derivado do CSV tratado, que é versionado, e é recriado do zero a cada
  execução de `python -m src.banco` (ou do pipeline).
- **Alternativas:** versionar o `.sqlite`. Descartada: é um arquivo binário,
  o Git não mostra diferenças entre versões, e cada recriação geraria uma
  versão nova mesmo sem mudança nos dados. Ter duas cópias versionadas dos
  mesmos dados abre espaço para que fiquem diferentes.
- **Consequência:** quem clona o repositório precisa rodar
  `python -m src.banco` antes de usar as consultas de `sql/`.

---

## 014. Precisão do rendimento e limiar de relevância

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** diferenças de rendimento abaixo de 2 t/ha não são tratadas
  como relevantes, e o rendimento é exibido com no máximo 1 casa decimal nos
  gráficos, tabelas e textos. Os valores do CSV e do banco não são
  arredondados. Desde a decisão 018, as consultas de `sql/` também não
  arredondam.
- **Motivo:** a maior parte dos rendimentos municipais vem em números
  inteiros de t/ha e boa parte das áreas em múltiplos de 100 ha (ver
  "Limitações dos dados" no README), o que sugere valores estimados. Com essa
  precisão, mais casas decimais e diferenças pequenas transmitiriam uma
  exatidão que a fonte não tem.
- **Alternativas:** testar a significância estatística das diferenças.
  Descartada por ora: os erros da estimativa da PAM não são publicados por
  município, então não há base para um intervalo de confiança.

---

## 015. Crescimento da área por médias trienais

- **Data:** 2026-12-16
- **Status:** decidido pelo autor
- **Decisão:** a variação da área colhida de cada município compara a média
  de 2001-2003 com a média de 2023-2025 (`sql/03_crescimento.sql`). A
  variação absoluta (ha) é calculada para todos os municípios; a percentual,
  só para os de média inicial igual ou maior que 1.000 ha.
- **Alternativas:** comparar 2001 com 2025. Descartada: a primeira versão da
  consulta mostrou municípios com bases de 80 e 100 ha em 2001, e um valor
  atípico ou repetido num único ano mudava a posição no ranking.
- **Motivo do corte de 1.000 ha:** sobre bases pequenas a variação
  percentual chega a dezenas de milhares por cento e não ajuda a comparar
  municípios.

---

## 016. Critério de queda generalizada de produtividade

- **Data:** 2026-12-16
- **Status:** decidido, confirmado pelo autor em 2026-12-17
- **Leitura dos resultados:** um ano é tratado como queda generalizada quando
  passa do critério nas duas versões (com todos os pares e sem os pares
  marcados). Quando passa só na versão sem os pares marcados, é tratado como
  caso frágil.
- **Proposta:** um município está em queda num ano quando seu rendimento cai
  mais de 2 t/ha em relação ao ano anterior (limiar da decisão 014). A queda
  é generalizada quando atinge mais da metade dos municípios do recorte com
  área colhida e rendimento nos dois anos (`sql/05_quedas_produtividade.sql`).
- **Sensibilidade:** a consulta também calcula a proporção sem os pares com
  `alerta_rendimento` em algum dos dois anos ou com `repete_ano_anterior` no
  ano corrente. Um valor repetido tem variação zero por construção e dilui
  as quedas.
- **Alternativas:**
  - Usar só a variação do rendimento regional. Descartada como critério
    único: uma queda forte em poucos municípios grandes pareceria
    generalizada.
  - Queda relativa (por exemplo, mais de 5%) em vez de 2 t/ha. Com
    rendimentos em torno de 80 t/ha, 2 t/ha equivale a cerca de 2,5%; o
    limiar absoluto foi mantido para seguir a decisão 014.
  - Outro corte de proporção (dois terços, por exemplo). A metade é o corte
    mais simples de explicar; o gráfico mostra a proporção de todos os anos,
    então outro corte pode ser lido diretamente.

---

## 017. Malha municipal pela API do IBGE em vez do geobr

- **Data:** 2026-12-17
- **Status:** decidido, aceito pelo autor em 2026-12-17
- **Decisão:** a malha municipal de SP para os mapas vem da API de Malhas do
  IBGE (`src/malha.py`), na qualidade de traçado "intermediaria". A resposta
  é gravada como veio em `dados/brutos/malha_municipios_sp.geojson` e só é
  baixada de novo com `python -m src.malha --atualizar`.
- **Motivo:** o geobr 2.1.1, versão atual, falha com o duckdb 2.x, do qual
  depende (usa um método que o duckdb removeu). O duckdb 1.x não tem pacote
  para Python 3.15, e o geobr 1.0.0 tem a mesma dependência. A API do IBGE
  é a fonte oficial da malha que o geobr redistribui, e o projeto já usa o
  mesmo serviço para as localidades.
- **Alternativas:** fixar versões antigas do Python ou do duckdb só para o
  mapa; corrigir o geobr localmente. Descartadas: mais frágeis que uma
  requisição direta à fonte oficial.
- **Verificação:** a malha tem 645 municípios, e todos os 100 do recorte têm
  geometria.

---

## 018. Nada é arredondado na camada de cálculo

- **Data:** 2026-12-17
- **Status:** decidido pelo autor
- **Decisão:** CSV tratado, banco e consultas de `sql/` guardam e devolvem os
  valores sem arredondamento. O arredondamento acontece só na exibição
  (`graficos.formatar_numero` e `graficos.formatar_tabela`), e comparações
  com limiares, contagens e verificações de títulos usam os valores exatos.
  Um teste (`tests/test_banco.py`) falha se alguma consulta usar `ROUND`.
- **Motivo:** arredondar antes de comparar muda resultados perto do limiar.
  A verificação do título da figura 03 conferia uma diferença já arredondada
  para 3,0 t/ha, que poderia vir de 2,96; o valor exato é 3,01.
- **Efeito:** retirados os `ROUND` das cinco consultas. Um resultado mudou: na
  versão sem valores repetidos da pergunta 3, a diferença de 2015 é de
  2,004 t/ha; arredondada, dava 2,0 e não passava do limiar de 2 t/ha. A
  contagem de anos acima do limiar nessa versão passou de 14 para 15. As
  saídas dos outros notebooks não mudaram.
- **Alternativas:** manter o arredondamento a 1 casa nas consultas, como
  estava (decisão 014). Descartada pelo motivo acima.

---

## 019. Python 3.12 para o deploy no Streamlit Community Cloud

- **Data:** 2026-12-17
- **Status:** decidido; deploy a cargo do autor
- **Decisão:** o dashboard é publicado com Python 3.12, escolhido em
  "Advanced settings" no diálogo de deploy. O `requirements.txt` fixa as
  mesmas versões para 3.12 e 3.15; as duas foram testadas.
- **Contexto:** a documentação do Community Cloud (docs.streamlit.io,
  consultada em 2026-12-17) diz que a plataforma aceita as versões do Python
  que ainda recebem correções de segurança, com 3.12 como padrão, e que a
  versão é escolhida só naquele diálogo; não menciona `runtime.txt` nem
  `.python-version`. Por isso o projeto não tem arquivo de runtime: ele não
  teria efeito. A documentação não confirma que a 3.15, lançada há pouco,
  aparece na lista.
- **Verificação com Python 3.12.10 (Windows):** instalação do
  `requirements.txt`, 36 testes, os quatro notebooks com saídas de texto e
  figuras idênticas às da 3.15, e o servidor do Streamlit respondendo. Para
  o Linux da plataforma (Debian 11, glibc 2.31), o pip resolveu todos os
  pacotes fixados em wheels para Python 3.12 e glibc 2.31, sem compilação.
  O app não foi executado em Linux.
- **Efeitos:**
  - O contourpy 1.4.0, dependência do matplotlib, exige Python 3.12 ou
    superior; com as versões fixadas, o projeto deixa de instalar em 3.11.
  - O Streamlit depende do pyarrow, que volta ao ambiente. Com ele, o
    pandas 3 guarda texto em pyarrow; os testes e as saídas dos notebooks
    não mudaram.
  - A decisão 017 continua valendo: com 3.12 o geobr voltaria a ser
    instalável, mas a API de Malhas é a fonte oficial e evita a dependência.
- **Alternativas:** publicar com 3.15. Descartada por não haver confirmação
  de que a plataforma a oferece; 3.12 é o padrão documentado.

## 020. Fonte Source Sans 3 incluída no projeto

- **Data:** 2026-12-18
- **Status:** decidido
- **Decisão:** as figuras usam a Source Sans 3, cujos arquivos TTF (Regular
  e Bold) ficam em `src/fontes/` e são registrados no matplotlib por
  `src/graficos.py`. O dashboard usa a fonte padrão do Streamlit, que é a
  mesma família.
- **Contexto:** as figuras pediam Segoe UI, que só existe no Windows. No
  Linux do Streamlit Community Cloud o matplotlib cairia na DejaVu Sans, e
  figuras e interface teriam fontes diferentes; os PNGs também mudariam
  conforme a máquina que roda os notebooks.
- **Licença:** SIL Open Font License 1.1, que permite redistribuir os
  arquivos; o texto da licença está em `src/fontes/LICENCA_OFL.md`. Fonte
  dos arquivos: repositório adobe-fonts/source-sans no GitHub, ramo
  `release`.
- **Efeitos:** todas as figuras de `relatorios/figuras/` foram regeneradas
  com a nova fonte. Nenhum número mudou.
- **Alternativas:** apontar o tema do Streamlit para "Segoe UI, Arial".
  Descartada: a interface seguiria as fontes de quem abre a página, e as
  figuras, as do servidor, então as duas não coincidiriam no Cloud.

## 021. Dashboard mostra todos os dados por padrão; versões vão para ajustes

- **Data:** 2026-12-18
- **Status:** decidido
- **Decisão:** cada gráfico do dashboard mostra por padrão uma versão só,
  com todos os dados. As versões sem os casos marcados (decisões 008, 009 e
  016) ficam num expansor "Ajustes metodológicos" no fim de cada aba, com
  rótulos que dizem quantos valores saem ("Excluindo 7 valores de
  rendimento implausíveis"). As legendas das figuras usam os mesmos nomes
  simples ("Todos os dados", "Sem rendimentos implausíveis", "Sem valores
  repetidos"), também nos notebooks.
- **Contexto:** com as versões lado a lado na tela principal, o leitor via
  primeiro a análise de sensibilidade, e não o resultado; e os rótulos
  usavam termos internos ("município-anos", nomes de colunas).
- **O que não muda:** nenhum cálculo. As conclusões dos títulos continuam
  conferidas em todas as versões, qualquer que seja a exibida: a queda
  generalizada só é afirmada quando passa da metade nas duas versões
  (decisão 016), e o título só afirma os anos se o gráfico exibido mostrar
  os mesmos anos acima da linha. As contagens dos rótulos vêm de
  `sql/01_evolucao_regional.sql`, `sql/05_quedas_produtividade.sql`,
  `sql/06_series_municipais.sql` e `sql/07_casos_marcados.sql`, esta
  criada só para isso.
- **Alternativas:** manter a comparação das versões como padrão. Descartada
  porque a tela principal deve mostrar o resultado; a comparação continua
  disponível, na opção "Comparar" de cada ajuste. Os notebooks e o README
  seguem mostrando as versões lado a lado.
