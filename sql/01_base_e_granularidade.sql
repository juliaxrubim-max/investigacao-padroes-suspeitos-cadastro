-- Sessões x usuários únicos por mês: mostra por que contar sessões distorcia o funil.
-- Dialeto: ANSI/DuckDB (testado). No BigQuery, use DATE_TRUNC(data_sessao, MONTH).
SELECT
  DATE_TRUNC('month', data_sessao)            AS mes,
  COUNT(*)                                    AS sessoes,
  COUNT(DISTINCT id_contato)                  AS usuarios_unicos,
  ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT id_contato), 2) AS sessoes_por_usuario
FROM tentativas_cadastro
GROUP BY 1
ORDER BY 1;
