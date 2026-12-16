# Dicionário de dados

## `dados/tratados/cana_municipios_sp.csv`

Gerado por `python -m src.limpeza` a partir de `dados/brutos/`. Uma linha por
município e ano, de 2001 a 2025, para todos os municípios de SP presentes na
PAM. Produto: cana-de-açúcar (tabela 1612, categoria 2696).

Fontes:

- **PAM**: IBGE/SIDRA, tabela 1612, Produção Agrícola Municipal,
  lavouras temporárias.
- **Localidades**: IBGE, API de Localidades, municípios de SP.

Ao ler o CSV, passe `dtype={"codigo_municipio": str}` para manter o código
como texto.

| Coluna | Tipo | Unidade | Fonte | Descrição |
|---|---|---|---|---|
| `codigo_municipio` | texto (7 dígitos) | | PAM | Código IBGE do município, com dígito verificador. Chave junto com `ano`. |
| `municipio` | texto | | Localidades | Nome do município, sem a sigla da UF. |
| `ano` | inteiro | | PAM | Ano civil de referência da pesquisa. |
| `area_colhida_ha` | decimal | hectares | PAM, variável 216 | Área efetivamente colhida no ano. 0 quando o IBGE informa `-` ou `0`; ausente quando informa `..`, `...` ou `x`. |
| `producao_t` | decimal | toneladas | PAM, variável 214 | Quantidade produzida (colhida) no ano. Mesmo tratamento de símbolos. |
| `rendimento_t_ha` | decimal | toneladas por hectare | PAM, variável 112 | Rendimento médio informado pelo IBGE, convertido de kg/ha. Ausente quando a área colhida é zero, porque a razão é indefinida (decisão 007); nesses casos `situacao_rendimento` mantém `zero_absoluto`. Para regiões ou períodos, use soma da produção dividida por soma da área. |
| `valor_nominal_mil_reais` | decimal | mil reais correntes | PAM, variável 215 | Valor da produção em reais de cada ano, sem correção pela inflação. Não comparar entre anos sem deflacionar (decisão 005). |
| `situacao_area_colhida` | texto | | derivada da PAM | Origem do valor de `area_colhida_ha`. Valores abaixo. |
| `situacao_producao` | texto | | derivada da PAM | Origem do valor de `producao_t`. |
| `situacao_rendimento` | texto | | derivada da PAM | Origem do valor de `rendimento_t_ha`. |
| `situacao_valor_nominal` | texto | | derivada da PAM | Origem do valor de `valor_nominal_mil_reais`. |
| `microrregiao` | texto | | Localidades | Microrregião geográfica (divisão de 1989/1990). |
| `mesorregiao` | texto | | Localidades | Mesorregião geográfica (divisão de 1989/1990). |
| `regiao_imediata` | texto | | Localidades | Região geográfica imediata (divisão de 2017). |
| `regiao_intermediaria` | texto | | Localidades | Região geográfica intermediária (divisão de 2017). |
| `noroeste` | booleano | | derivada | Verdadeiro para os municípios da região intermediária de São José do Rio Preto (decisão 001; recorte em `src/config.py`). |
| `alerta_rendimento` | booleano | | derivada | Verdadeiro quando `rendimento_t_ha` é menor que 0,5 vez ou maior que 2 vezes a mediana do município na série (decisão 008). Marcação apenas; o valor não é alterado. |
| `repete_ano_anterior` | booleano | | derivada | Verdadeiro quando área colhida (positiva) e produção são idênticas às do ano anterior no mesmo município (decisão 009). Marcação apenas. |
| `zero_intermitente` | booleano | | derivada | Verdadeiro quando a área colhida é zero e o município tem área positiva em algum ano anterior e em algum ano posterior (decisão 010). Marcação apenas. |

### Valores das colunas `situacao_*`

Conforme as convenções das notas técnicas da PAM (decisão 003).

| Valor | Símbolo original | Significado | Valor numérico |
|---|---|---|---|
| `numerico` | número diferente de zero | valor informado | o número |
| `zero_absoluto` | `-` | zero não resultante de arredondamento | 0 |
| `zero_arredondado` | `0` | zero resultante de arredondamento de valor positivo | 0 |
| `nao_se_aplica` | `..` | não se aplica dado numérico | ausente |
| `nao_disponivel` | `...` | dado numérico não disponível | ausente |
| `omitido` | `x` | omitido para não identificar o informante | ausente |

## `dados/tratados/cana.sqlite`

Gerado por `python -m src.banco` a partir do CSV tratado, recriado do zero a
cada execução e fora do controle de versão (decisão 013). Os valores são os
mesmos do CSV; mudam só a organização em duas tabelas e os tipos.

Tipos: as tabelas são `STRICT`, então o SQLite recusa valores de tipo
diferente do declarado. Valores ausentes do CSV são `NULL`. As colunas
booleanas do CSV (`noroeste` e as três marcações) são `INTEGER` com 0 ou 1.
As colunas `situacao_*` só aceitam os valores listados na seção anterior.

### Tabela `municipios`

Uma linha por município presente na PAM.

| Coluna | Tipo SQLite | Coluna no CSV |
|---|---|---|
| `cod_municipio` | TEXT, chave primária, 7 caracteres | `codigo_municipio` |
| `nome` | TEXT | `municipio` |
| `microrregiao` | TEXT | `microrregiao` |
| `mesorregiao` | TEXT | `mesorregiao` |
| `regiao_imediata` | TEXT | `regiao_imediata` |
| `regiao_intermediaria` | TEXT | `regiao_intermediaria` |
| `noroeste` | INTEGER (0 ou 1) | `noroeste` |

### Tabela `producao`

Uma linha por município e ano. Chave primária (`cod_municipio`, `ano`);
`cod_municipio` é chave estrangeira para `municipios`; índice em `ano`.

| Coluna | Tipo SQLite | Coluna no CSV |
|---|---|---|
| `cod_municipio` | TEXT | `codigo_municipio` |
| `ano` | INTEGER | `ano` |
| `area_colhida_ha` | REAL | `area_colhida_ha` |
| `producao_t` | REAL | `producao_t` |
| `rendimento_t_ha` | REAL | `rendimento_t_ha` |
| `valor_nominal_mil_reais` | REAL | `valor_nominal_mil_reais` |
| `situacao_area_colhida` | TEXT | `situacao_area_colhida` |
| `situacao_producao` | TEXT | `situacao_producao` |
| `situacao_rendimento` | TEXT | `situacao_rendimento` |
| `situacao_valor_nominal` | TEXT | `situacao_valor_nominal` |
| `alerta_rendimento` | INTEGER (0 ou 1) | `alerta_rendimento` |
| `repete_ano_anterior` | INTEGER (0 ou 1) | `repete_ano_anterior` |
| `zero_intermitente` | INTEGER (0 ou 1) | `zero_intermitente` |
