-- Pergunta 1 do CLAUDE.md: como evoluíram área colhida, produção e
-- produtividade da cana na região nos últimos 25 anos?
--
-- Região: municípios com noroeste = 1 (região intermediária de São José do
-- Rio Preto, decisão 001). O rendimento da região é a soma da produção
-- dividida pela soma da área colhida, e não a média dos rendimentos
-- municipais, que daria o mesmo peso a municípios grandes e pequenos.
--
-- Com e sem alertas: rendimento_t_ha usa todos os município-anos;
-- rendimento_sem_alerta_t_ha exclui os marcados com alerta_rendimento
-- (decisão 008). Área e produção totais usam todos os município-anos.
-- Rendimento com 1 casa decimal (decisão 014).
SELECT
    p.ano,
    COUNT(*) FILTER (WHERE p.area_colhida_ha > 0)        AS municipios_com_area,
    SUM(p.area_colhida_ha)                               AS area_colhida_ha,
    SUM(p.producao_t)                                    AS producao_t,
    ROUND(SUM(p.producao_t) / SUM(p.area_colhida_ha), 1) AS rendimento_t_ha,
    SUM(p.alerta_rendimento)                             AS casos_alerta,
    ROUND(
        SUM(p.producao_t) FILTER (WHERE p.alerta_rendimento = 0)
        / SUM(p.area_colhida_ha) FILTER (WHERE p.alerta_rendimento = 0),
        1
    )                                                    AS rendimento_sem_alerta_t_ha
FROM producao AS p
JOIN municipios AS m USING (cod_municipio)
WHERE m.noroeste = 1
  AND p.area_colhida_ha IS NOT NULL
  AND p.producao_t IS NOT NULL
GROUP BY p.ano
ORDER BY p.ano;
