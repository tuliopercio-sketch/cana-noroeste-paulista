-- Pergunta 4 do CLAUDE.md: em quais anos houve queda generalizada de
-- produtividade?
--
-- Para cada ano, compara o rendimento de cada município da região
-- (noroeste = 1) com o do ano anterior. Entram só municípios com área
-- colhida e rendimento nos dois anos. Um município está "em queda" quando
-- o rendimento cai mais de 2 t/ha, o limiar de relevância da decisão 014.
-- A queda é tratada como generalizada quando atinge mais da metade dos
-- municípios comparados (decisão 016).
--
-- variacao_rendimento_regiao_t_ha é a variação do rendimento do conjunto
-- comparado (soma da produção / soma da área), nos mesmos municípios nos
-- dois anos.
--
-- Versões, uma linha por versão e ano:
--   todos          todos os pares de anos comparáveis
--   sem_marcacoes  sem os pares com alerta_rendimento em algum dos dois anos
--                  ou com repete_ano_anterior no ano corrente (um valor
--                  repetido tem variação zero e dilui as quedas)
--
-- Valores sem arredondamento; a exibição arredonda (decisão 018).
WITH regiao AS (
    SELECT p.*
    FROM producao AS p
    JOIN municipios AS m USING (cod_municipio)
    WHERE m.noroeste = 1
      AND p.area_colhida_ha > 0
      AND p.producao_t IS NOT NULL
      AND p.rendimento_t_ha IS NOT NULL
),
pares AS (
    SELECT
        atual.ano,
        atual.producao_t,
        atual.area_colhida_ha,
        anterior.producao_t      AS producao_anterior_t,
        anterior.area_colhida_ha AS area_anterior_ha,
        atual.rendimento_t_ha - anterior.rendimento_t_ha AS variacao_t_ha,
        (atual.alerta_rendimento = 1
         OR anterior.alerta_rendimento = 1
         OR atual.repete_ano_anterior = 1) AS marcado
    FROM regiao AS atual
    JOIN regiao AS anterior
      ON anterior.cod_municipio = atual.cod_municipio
     AND anterior.ano = atual.ano - 1
),
versoes AS (
    SELECT 'todos' AS versao, * FROM pares
    UNION ALL
    SELECT 'sem_marcacoes', * FROM pares WHERE NOT marcado
)
SELECT
    versao,
    ano,
    COUNT(*)                                             AS municipios_comparados,
    SUM(variacao_t_ha < -2)                              AS municipios_em_queda,
    100.0 * SUM(variacao_t_ha < -2) / COUNT(*)           AS em_queda_pct,
    SUM(producao_t) / SUM(area_colhida_ha)
        - SUM(producao_anterior_t) / SUM(area_anterior_ha)
                                                         AS variacao_rendimento_regiao_t_ha
FROM versoes
GROUP BY versao, ano
ORDER BY versao, ano;
