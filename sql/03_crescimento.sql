-- Pergunta 2 do CLAUDE.md: quais municípios mais cresceram ou encolheram?
--
-- Variação da área colhida de cada município da região (noroeste = 1) entre
-- a média dos três primeiros anos da série (2001-2003) e a média dos três
-- últimos (2023-2025). Médias trienais em vez de dois anos isolados reduzem
-- o peso de um valor atípico num dos extremos (decisão 015).
--
-- Devolve todos os municípios do recorte, do maior aumento para a maior
-- queda. A variação absoluta (ha) vale para todos; a percentual só aparece
-- para municípios com média inicial de pelo menos 1.000 ha, porque sobre
-- bases pequenas ela produz percentuais enormes e pouco informativos.
-- Municípios sem os três anos de dado em alguma das janelas ficam fora.
--
-- As colunas anos_com_* contam quantos dos seis anos das duas janelas têm
-- cada marcação (decisões 008, 009 e 010). O alerta_rendimento trata do
-- rendimento e não muda a área, por isso aparece como coluna em vez de uma
-- segunda versão da consulta.
--
-- Valores sem arredondamento; a exibição arredonda (decisão 018).
WITH extremos AS (
    SELECT MIN(ano) AS primeiro, MAX(ano) AS ultimo FROM producao
),
janelas AS (
    SELECT
        p.cod_municipio,
        AVG(p.area_colhida_ha)   FILTER (WHERE p.ano BETWEEN e.primeiro AND e.primeiro + 2) AS media_inicial,
        COUNT(p.area_colhida_ha) FILTER (WHERE p.ano BETWEEN e.primeiro AND e.primeiro + 2) AS anos_inicial,
        AVG(p.area_colhida_ha)   FILTER (WHERE p.ano BETWEEN e.ultimo - 2 AND e.ultimo)     AS media_final,
        COUNT(p.area_colhida_ha) FILTER (WHERE p.ano BETWEEN e.ultimo - 2 AND e.ultimo)     AS anos_final,
        SUM(p.alerta_rendimento)   FILTER (WHERE p.ano <= e.primeiro + 2 OR p.ano >= e.ultimo - 2) AS anos_com_alerta,
        SUM(p.repete_ano_anterior) FILTER (WHERE p.ano <= e.primeiro + 2 OR p.ano >= e.ultimo - 2) AS anos_com_repeticao,
        SUM(p.zero_intermitente)   FILTER (WHERE p.ano <= e.primeiro + 2 OR p.ano >= e.ultimo - 2) AS anos_com_zero_intermitente
    FROM producao AS p
    CROSS JOIN extremos AS e
    GROUP BY p.cod_municipio
)
SELECT
    j.cod_municipio,
    m.nome                                      AS municipio,
    j.media_inicial                             AS area_media_2001_2003_ha,
    j.media_final                               AS area_media_2023_2025_ha,
    j.media_final - j.media_inicial             AS variacao_ha,
    CASE WHEN j.media_inicial >= 1000
         THEN 100.0 * (j.media_final / j.media_inicial - 1)
    END                                         AS variacao_pct,
    j.anos_com_alerta,
    j.anos_com_repeticao,
    j.anos_com_zero_intermitente
FROM janelas AS j
JOIN municipios AS m USING (cod_municipio)
WHERE m.noroeste = 1
  AND j.anos_inicial = 3
  AND j.anos_final = 3
ORDER BY j.media_final - j.media_inicial DESC;
