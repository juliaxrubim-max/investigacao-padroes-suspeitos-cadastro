-- Consulta completa: uma linha por contato, com indicadores de risco e prioridade de revisão.
-- É uma regra simples e explicável (sem ML): cada sinal soma pontos.
WITH base AS (
  SELECT
    *,
    cep || '|' || CAST(numero AS VARCHAR) || '|' || LOWER(TRIM(COALESCE(complemento, ''))) AS chave_local
  FROM tentativas_cadastro
),
por_contato AS (
  SELECT
    id_contato,
    MIN(data_sessao)                                   AS primeira_tentativa,
    MAX(data_sessao)                                   AS ultima_tentativa,
    COUNT(*)                                           AS tentativas,
    COUNT(DISTINCT cpf)                                AS documentos,
    COUNT(DISTINCT chave_local)                        AS locais,
    SUM(CASE WHEN resultado_validacao <> 'aprovado' THEN 1 ELSE 0 END) AS tentativas_barradas,
    SUM(CASE WHEN resultado_validacao = 'aprovado' THEN 1 ELSE 0 END)  AS tentativas_aprovadas
  FROM base
  GROUP BY id_contato
),
locais_compartilhados AS (
  -- locais usados por 3+ documentos distintos, considerando todos os contatos
  SELECT chave_local
  FROM base
  GROUP BY chave_local
  HAVING COUNT(DISTINCT cpf) >= 3
),
contato_em_local_compartilhado AS (
  SELECT DISTINCT b.id_contato
  FROM base b
  JOIN locais_compartilhados l USING (chave_local)
),
pontuado AS (
  SELECT
    p.*,
    CASE WHEN c.id_contato IS NOT NULL THEN 1 ELSE 0 END AS em_local_compartilhado,
    (CASE WHEN p.documentos >= 2 THEN 1 ELSE 0 END)
  + (CASE WHEN p.documentos >= 5 THEN 2 ELSE 0 END)
  + (CASE WHEN c.id_contato IS NOT NULL THEN 2 ELSE 0 END)
  + (CASE WHEN p.tentativas_barradas > 0 AND p.tentativas_aprovadas > 0 THEN 1 ELSE 0 END) AS pontuacao
  FROM por_contato p
  LEFT JOIN contato_em_local_compartilhado c USING (id_contato)
)
SELECT
  id_contato, primeira_tentativa, tentativas, documentos, locais,
  tentativas_barradas, tentativas_aprovadas, em_local_compartilhado, pontuacao,
  CASE WHEN pontuacao >= 4 THEN 'alta'
       WHEN pontuacao >= 2 THEN 'media'
       ELSE 'baixa' END AS prioridade_revisao
FROM pontuado
WHERE pontuacao >= 2
ORDER BY pontuacao DESC, documentos DESC;
