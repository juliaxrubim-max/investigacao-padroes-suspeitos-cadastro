-- Mesmo local físico com vários estabelecimentos e documentos distintos.
-- A chave de local normaliza CEP, número e complemento (minúsculo, sem espaços extras).
WITH base AS (
  SELECT
    id_contato, cpf, nome_estabelecimento,
    cep || '|' || CAST(numero AS VARCHAR) || '|' || LOWER(TRIM(COALESCE(complemento, ''))) AS chave_local
  FROM tentativas_cadastro
)
SELECT
  chave_local,
  COUNT(DISTINCT cpf)                  AS documentos,
  COUNT(DISTINCT id_contato)           AS contatos,
  COUNT(DISTINCT LOWER(nome_estabelecimento)) AS nomes_distintos
FROM base
GROUP BY chave_local
HAVING COUNT(DISTINCT cpf) >= 3
ORDER BY documentos DESC, contatos DESC
LIMIT 50;
