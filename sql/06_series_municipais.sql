-- Apoio às perguntas 1 e 2 no dashboard: série de cada município da região.
--
-- Área, produção e rendimento de cada município da região (noroeste = 1) em
-- todos os anos, com as marcações de qualidade (decisões 008, 009 e 010),
-- para comparar um município com o total da região (consulta 01). Valores
-- sem arredondamento; a exibição arredonda (decisão 018).
SELECT
    p.cod_municipio,
    m.nome AS municipio,
    p.ano,
    p.area_colhida_ha,
    p.producao_t,
    p.rendimento_t_ha,
    p.alerta_rendimento,
    p.repete_ano_anterior,
    p.zero_intermitente
FROM producao AS p
JOIN municipios AS m USING (cod_municipio)
WHERE m.noroeste = 1
ORDER BY m.nome, p.ano;
