-- Funil por etapa em usuários únicos (e não em sessões), com conversão entre etapas.
WITH por_etapa AS (
  SELECT etapa, MIN(ordem_etapa) AS ordem, COUNT(DISTINCT id_contato) AS usuarios
  FROM eventos_jornada
  GROUP BY etapa
)
SELECT
  etapa,
  usuarios,
  ROUND(100.0 * usuarios / FIRST_VALUE(usuarios) OVER (ORDER BY ordem), 1)        AS pct_do_inicio,
  ROUND(100.0 * usuarios / LAG(usuarios) OVER (ORDER BY ordem), 1)               AS pct_da_etapa_anterior
FROM por_etapa
ORDER BY ordem;
