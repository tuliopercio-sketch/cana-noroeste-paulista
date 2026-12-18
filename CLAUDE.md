# Panorama da cana-de-açúcar no Noroeste Paulista

Projeto de análise de dados públicos sobre a cana-de-açúcar nos municípios do
Noroeste Paulista. Autor: Túlio. Objetivo: portfólio de análise de dados no agro.

Este arquivo define como o projeto é conduzido. Siga-o em todas as sessões.

## Perguntas que o projeto responde

1. Como evoluíram área colhida, produção e produtividade da cana na região
   nos últimos 25 anos?
2. Quais municípios concentram a produção e quais mais cresceram ou encolheram?
3. A produtividade da região acompanha a média do estado de São Paulo?
4. Em quais anos houve queda generalizada de produtividade?
   (gancho para um projeto futuro cruzando dados de clima)

Qualquer análise nova precisa responder a uma dessas perguntas ou a uma
pergunta nova registrada aqui. Não produza gráficos sem pergunta.

## Fontes

- IBGE / SIDRA, tabela 1612 (Produção Agrícola Municipal, lavouras temporárias)
- IBGE, API de Localidades (municípios e divisões regionais)
- IBGE, API de Malhas (malha municipal), apenas na etapa de mapas

Códigos de tabela, variáveis e classificações ficam em `src/config.py`,
nunca espalhados pelo código. Antes de usar um código, confirme-o nos
metadados da API: https://apisidra.ibge.gov.br/desctabapi.aspx?c=1612

## Estrutura

```
dados/brutos/      resposta das APIs, salva como veio. Nunca editar.
dados/tratados/    saída da limpeza (CSV e SQLite)
src/               código do pipeline, um módulo por etapa
sql/               consultas ao SQLite, um arquivo por pergunta
notebooks/         exploração e análise; importam de src/, não reimplementam
relatorios/figuras gráficos finais exportados
docs/              dicionário de dados e registro de decisões
tests/             testes da limpeza
```

## Etapas do pipeline

1. `src/coleta.py`      baixa dados brutos
2. `src/limpeza.py`     trata valores, unidades e formato; grava em `dados/tratados/`
3. `src/banco.py`       carrega no SQLite
4. notebooks de análise
5. dashboard (Streamlit)

Cada etapa é executável isoladamente e o pipeline inteiro roda com um comando
(`python -m src.pipeline`). Trabalhe uma etapa por vez e pare ao fim de cada
uma para revisão do autor.

## Padrões de código

- Python 3.12+, pandas, requests. Dependências fixadas em `requirements.txt`
  (pipeline e dashboard) e `requirements-dev.txt` (notebooks e testes).
- Nomes de variáveis, colunas e funções em português, snake_case, sem acento.
- Colunas tratadas com unidade no nome: `area_colhida_ha`, `producao_t`,
  `rendimento_t_ha`, `valor_mil_reais`.
- Use `logging`, não `print`, nos módulos de `src/`.
- Funções pequenas, com type hints. Docstring só quando o porquê não for óbvio.
- Comentários explicam decisões, nunca o que a linha faz.
- Requisições com timeout, tratamento de erro e mensagem clara.
- Nada de caminhos absolutos; use `pathlib` a partir da raiz do projeto.

## Decisões

Toda escolha que muda o resultado vai para `docs/decisoes.md`, com data,
o que foi decidido, alternativas consideradas e motivo. Exemplos: recorte
regional usado, tratamento dos símbolos do IBGE (`-`, `..`, `...`, `X`),
período analisado, conversão de unidades.

## Estilo de escrita (README, notebooks, commits, docs)

- Português claro e direto, tom de relatório técnico.
- Sem emojis, sem badges decorativos, sem frases de efeito
  ("projeto incrível", "poderosa ferramenta", "mergulhe nos dados").
- Sem seções genéricas de template (Contribuindo, Licença longa, Agradecimentos)
  e sem listas de "funcionalidades".
- Nunca escreva conclusões que os dados ainda não mostraram. Números citados
  no texto precisam vir de código que está no repositório.
- Notebooks contam uma história: pergunta, dado, gráfico, leitura do gráfico.
  Células de teste e saídas enormes são removidas antes do commit.
- Commits pequenos, no imperativo, em português:
  `Adiciona coleta da PAM`, `Trata símbolos de dado ausente do SIDRA`.

## Como trabalhar comigo

- Explique cada decisão técnica relevante em uma ou duas frases, para que eu
  consiga defendê-la numa entrevista.
- Se um dado contradiz o esperado, mostre o dado e pergunte antes de "corrigir".
- Prefira o simples e legível ao engenhoso.
