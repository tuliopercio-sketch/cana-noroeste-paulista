-- Pergunta 3 do CLAUDE.md: a produtividade da região acompanha a média do
-- estado de São Paulo?
--
-- Rendimento por ano da região (noroeste = 1) e do restante do estado
-- (noroeste = 0), cada um como soma da produção dividida pela soma da área
-- colhida. Município-anos sem dado (NULL, símbolo "..." do IBGE) ficam fora.
--
-- Com e sem alertas: as colunas *_sem_alerta excluem os município-anos com
-- alerta_rendimento = 1 (decisão 008), nos dois grupos.
-- Rendimentos com 1 casa decimal; diferenças abaixo de 2 t/ha não são
-- tratadas como relevantes (decisão 014).
WITH somas AS (
    SELECT
        p.ano,
        SUM(p.producao_t)      FILTER (WHERE m.noroeste = 1) AS producao_regiao,
        SUM(p.area_colhida_ha) FILTER (WHERE m.noroeste = 1) AS area_regiao,
        SUM(p.producao_t)      FILTER (WHERE m.noroeste = 0) AS producao_restante,
        SUM(p.area_colhida_ha) FILTER (WHERE m.noroeste = 0) AS area_restante,
        SUM(p.producao_t)      FILTER (WHERE m.noroeste = 1 AND p.alerta_rendimento = 0) AS producao_regiao_sa,
        SUM(p.area_colhida_ha) FILTER (WHERE m.noroeste = 1 AND p.alerta_rendimento = 0) AS area_regiao_sa,
        SUM(p.producao_t)      FILTER (WHERE m.noroeste = 0 AND p.alerta_rendimento = 0) AS producao_restante_sa,
        SUM(p.area_colhida_ha) FILTER (WHERE m.noroeste = 0 AND p.alerta_rendimento = 0) AS area_restante_sa
    FROM producao AS p
    JOIN municipios AS m USING (cod_municipio)
    WHERE p.area_colhida_ha IS NOT NULL
      AND p.producao_t IS NOT NULL
    GROUP BY p.ano
),
rendimentos AS (
    SELECT
        ano,
        producao_regiao / area_regiao             AS regiao,
        producao_restante / area_restante         AS restante,
        producao_regiao_sa / area_regiao_sa       AS regiao_sa,
        producao_restante_sa / area_restante_sa   AS restante_sa
    FROM somas
)
SELECT
    ano,
    ROUND(regiao, 1)                    AS rendimento_regiao_t_ha,
    ROUND(restante, 1)                  AS rendimento_restante_t_ha,
    ROUND(regiao - restante, 1)         AS diferenca_t_ha,
    ROUND(regiao_sa, 1)                 AS rendimento_regiao_sem_alerta_t_ha,
    ROUND(restante_sa, 1)               AS rendimento_restante_sem_alerta_t_ha,
    ROUND(regiao_sa - restante_sa, 1)   AS diferenca_sem_alerta_t_ha
FROM rendimentos
ORDER BY ano;
