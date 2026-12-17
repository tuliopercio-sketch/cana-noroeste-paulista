-- Pergunta 2 do CLAUDE.md: quais municípios concentram a produção?
--
-- Os 10 maiores produtores da região (noroeste = 1) no último ano da série,
-- com a participação de cada um e a acumulada na produção da região.
--
-- Com e sem alertas: o alerta_rendimento trata do rendimento, e a produção
-- de um município não muda ao excluí-lo; a exclusão só o tiraria da lista.
-- Por isso a consulta mostra as marcações como colunas em vez de ter duas
-- versões. A versão sem alertas é esta lista sem as linhas marcadas.
WITH regiao AS (
    SELECT m.nome, p.*
    FROM producao AS p
    JOIN municipios AS m USING (cod_municipio)
    WHERE m.noroeste = 1
      AND p.ano = (SELECT MAX(ano) FROM producao)
),
total AS (
    SELECT SUM(producao_t) AS producao_t FROM regiao
)
SELECT
    RANK() OVER (ORDER BY r.producao_t DESC)                AS posicao,
    r.nome                                                  AS municipio,
    r.ano,
    r.producao_t,
    r.area_colhida_ha,
    ROUND(r.rendimento_t_ha, 1)                             AS rendimento_t_ha,
    ROUND(100.0 * r.producao_t / t.producao_t, 1)           AS participacao_pct,
    ROUND(
        100.0 * SUM(r.producao_t) OVER (
            ORDER BY r.producao_t DESC ROWS UNBOUNDED PRECEDING
        ) / t.producao_t,
        1
    )                                                       AS participacao_acumulada_pct,
    r.alerta_rendimento,
    r.repete_ano_anterior
FROM regiao AS r
CROSS JOIN total AS t
WHERE r.producao_t IS NOT NULL
ORDER BY r.producao_t DESC
LIMIT 10;
