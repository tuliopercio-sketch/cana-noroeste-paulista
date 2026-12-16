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
