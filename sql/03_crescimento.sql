-- Pergunta 2 do CLAUDE.md: quais municípios mais cresceram ou encolheram?
--
-- Variação da área colhida de cada município da região (noroeste = 1)
-- entre o primeiro e o último ano da série. Lista até 10 maiores aumentos
-- (variação positiva) e até 10 maiores quedas (variação negativa), ordenados
-- pela variação em hectares; um grupo pode ter menos de 10 municípios. A
-- variação percentual é só informativa: fica indefinida (NULL) quando a área
-- do primeiro ano é zero.
--
-- A comparação usa dois anos isolados; um valor atípico em um dos extremos
-- muda o resultado. As colunas de marcação indicam se algum dos dois anos
-- foi marcado (decisões 008, 009 e 010).
--
-- Com e sem alertas: o alerta_rendimento trata do rendimento, e a área não
-- muda ao excluir o caso, por isso a marcação aparece como coluna em vez de
-- uma segunda versão.
WITH extremos AS (
    SELECT MIN(ano) AS primeiro, MAX(ano) AS ultimo FROM producao
),
comparacao AS (
    SELECT
        m.nome                                          AS municipio,
        ini.area_colhida_ha                             AS area_primeiro_ano_ha,
        fim.area_colhida_ha                             AS area_ultimo_ano_ha,
        fim.area_colhida_ha - ini.area_colhida_ha       AS variacao_ha,
        CASE WHEN ini.area_colhida_ha > 0
             THEN ROUND(100.0 * (fim.area_colhida_ha / ini.area_colhida_ha - 1), 1)
        END                                             AS variacao_pct,
        MAX(ini.alerta_rendimento, fim.alerta_rendimento)     AS alerta_rendimento,
        MAX(ini.repete_ano_anterior, fim.repete_ano_anterior) AS repete_ano_anterior,
        MAX(ini.zero_intermitente, fim.zero_intermitente)     AS zero_intermitente
    FROM municipios AS m
    CROSS JOIN extremos AS e
    JOIN producao AS ini ON ini.cod_municipio = m.cod_municipio AND ini.ano = e.primeiro
    JOIN producao AS fim ON fim.cod_municipio = m.cod_municipio AND fim.ano = e.ultimo
    WHERE m.noroeste = 1
      AND ini.area_colhida_ha IS NOT NULL
      AND fim.area_colhida_ha IS NOT NULL
),
ordenada AS (
    SELECT
        *,
        ROW_NUMBER() OVER (ORDER BY variacao_ha DESC) AS posicao_aumento,
        ROW_NUMBER() OVER (ORDER BY variacao_ha ASC)  AS posicao_queda
    FROM comparacao
)
SELECT
    CASE WHEN posicao_aumento <= 10 THEN 'maiores aumentos' ELSE 'maiores quedas' END AS grupo,
    CASE WHEN posicao_aumento <= 10 THEN posicao_aumento ELSE posicao_queda END       AS posicao,
    municipio,
    area_primeiro_ano_ha,
    area_ultimo_ano_ha,
    variacao_ha,
    variacao_pct,
    alerta_rendimento,
    repete_ano_anterior,
    zero_intermitente
FROM ordenada
WHERE (posicao_aumento <= 10 AND variacao_ha > 0)
   OR (posicao_queda <= 10 AND variacao_ha < 0)
ORDER BY grupo, posicao;
