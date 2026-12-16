-- Contatos que tentaram cadastrar mais de um documento, em faixas.
WITH por_contato AS (
  SELECT id_contato,
         COUNT(DISTINCT cpf) AS documentos,
         COUNT(*)            AS tentativas
  FROM tentativas_cadastro
  GROUP BY id_contato
)
SELECT
  CASE WHEN documentos = 1 THEN '1'
       WHEN documentos = 2 THEN '2'
       WHEN documentos BETWEEN 3 AND 5 THEN '3-5'
       ELSE '6+' END         AS faixa_documentos,
  COUNT(*)                   AS contatos,
  SUM(tentativas)            AS tentativas
FROM por_contato
GROUP BY 1
ORDER BY MIN(documentos);
