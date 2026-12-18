-- Dashboard: quantos município-anos cada versão da consulta 04 exclui, por
-- ano, somando a região e o restante do estado. Serve só para os rótulos dos
-- ajustes metodológicos ("Excluindo N ..."); não entra em nenhum cálculo.
--
-- Mesmo filtro da consulta 04: só município-anos com área colhida e produção.
SELECT
    p.ano,
    SUM(p.alerta_rendimento)   AS casos_alerta,
    SUM(p.repete_ano_anterior) AS casos_repeticao
FROM producao AS p
JOIN municipios AS m USING (cod_municipio)
WHERE p.area_colhida_ha IS NOT NULL
  AND p.producao_t IS NOT NULL
GROUP BY p.ano
ORDER BY p.ano;
