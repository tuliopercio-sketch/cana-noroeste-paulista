# Registro de decisões

Cada entrada traz data, o que foi decidido, alternativas consideradas e motivo.
Os números citados vêm de `notebooks/01_inspecao_brutos.py`.

---

## 001. Recorte regional de "Noroeste Paulista"

- **Data:** 2026-12-16
- **Status:** pendente, aguardando confirmação do autor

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

Pendente.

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
