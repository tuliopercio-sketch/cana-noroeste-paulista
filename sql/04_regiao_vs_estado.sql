-- Pergunta 3 do CLAUDE.md: a produtividade da região acompanha a média do
-- estado de São Paulo?
--
-- Rendimento por ano da região (noroeste = 1) e do restante do estado
-- (noroeste = 0), cada um como soma da produção dividida pela soma da área
-- colhida, e a diferença região menos restante. Município-anos sem dado
-- (NULL, símbolo "..." do IBGE) ficam fora.
--
-- Robustez da diferença, uma linha por versão e ano:
--   todos          todos os município-anos
--   sem_alerta     sem os marcados com alerta_rendimento (decisão 008)
--   sem_repeticao  sem os marcados com repete_ano_anterior (decisão 009)
-- A exclusão vale para os dois grupos. Rendimentos e diferença com 1 casa
-- decimal; diferenças abaixo de 2 t/ha não são tratadas como relevantes
-- (decisão 014).
WITH base AS (
    SELECT
        p.ano,
        m.noroeste,
        p.producao_t,
        p.area_colhida_ha,
        p.alerta_rendimento,
        p.repete_ano_anterior
    FROM producao AS p
    JOIN municipios AS m USING (cod_municipio)
    WHERE p.area_colhida_ha IS NOT NULL
      AND p.producao_t IS NOT NULL
),
versoes AS (
    SELECT 'todos' AS versao, * FROM base
    UNION ALL
    SELECT 'sem_alerta', * FROM base WHERE alerta_rendimento = 0
    UNION ALL
    SELECT 'sem_repeticao', * FROM base WHERE repete_ano_anterior = 0
),
rendimentos AS (
    SELECT
        versao,
        ano,
        SUM(producao_t) FILTER (WHERE noroeste = 1)
            / SUM(area_colhida_ha) FILTER (WHERE noroeste = 1) AS regiao,
        SUM(producao_t) FILTER (WHERE noroeste = 0)
            / SUM(area_colhida_ha) FILTER (WHERE noroeste = 0) AS restante
    FROM versoes
    GROUP BY versao, ano
)
SELECT
    versao,
    ano,
    ROUND(regiao, 1)            AS rendimento_regiao_t_ha,
    ROUND(restante, 1)          AS rendimento_restante_t_ha,
    ROUND(regiao - restante, 1) AS diferenca_t_ha
FROM rendimentos
ORDER BY versao, ano;
