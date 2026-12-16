-- O comportamento era pontual ou recorrente? Contatos suspeitos por mês de primeira tentativa.
WITH suspeitos AS (
  SELECT id_contato, MIN(data_sessao) AS primeira_tentativa, COUNT(DISTINCT cpf) AS documentos
  FROM tentativas_cadastro
  GROUP BY id_contato
  HAVING COUNT(DISTINCT cpf) > 1
),
total AS (
  SELECT DATE_TRUNC('month', MIN(data_sessao)) AS mes, id_contato
  FROM tentativas_cadastro GROUP BY id_contato
)
SELECT
  t.mes,
  COUNT(*)                                       AS contatos_novos,
  COUNT(s.id_contato)                            AS contatos_suspeitos,
  ROUND(100.0 * COUNT(s.id_contato) / COUNT(*), 2) AS pct_suspeitos
FROM total t
LEFT JOIN suspeitos s USING (id_contato)
GROUP BY t.mes
ORDER BY t.mes;
