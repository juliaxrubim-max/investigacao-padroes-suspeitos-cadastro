-- Nos casos suspeitos, o que a validação existente barrava e o que avançava?
WITH suspeitos AS (
  SELECT id_contato
  FROM tentativas_cadastro
  GROUP BY id_contato
  HAVING COUNT(DISTINCT cpf) > 1
)
SELECT
  t.resultado_validacao,
  COUNT(*)                     AS tentativas,
  COUNT(DISTINCT t.id_contato) AS contatos,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM tentativas_cadastro t
JOIN suspeitos USING (id_contato)
GROUP BY 1
ORDER BY tentativas DESC;
