# Investigação de padrões suspeitos no cadastro de estabelecimentos

**Ferramentas:** ![SQL](https://img.shields.io/badge/SQL-336791?style=flat&logo=postgresql&logoColor=white) ![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white) ![pandas](https://img.shields.io/badge/pandas-150458?style=flat&logo=pandas&logoColor=white) ![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?style=flat&logo=duckdb&logoColor=white)

Material de apoio do case publicado no meu portfólio. **Tudo aqui é ilustrativo**: nomes de tabelas, colunas e dados são fictícios e gerados por script. Não há dados, documentos, sistemas ou regras de nenhum cliente. Os exemplos mostram a linha de raciocínio, não o código original.

## Contexto
O indicador de entradas no chatbot de cadastro crescia, mas a conversão não acompanhava e o abandono aumentava. O indicador contava **sessões**, então o mesmo usuário aparecia várias vezes. A investigação mudou a granularidade (sessão → usuário único) e passou a procurar padrões de repetição.

Dois padrões foram investigados:
1. **Um contato tentando vários documentos** em tentativas sucessivas.
2. **Vários estabelecimentos no mesmo local físico**, com nomes e documentos distintos.

O trabalho foi uma análise exploratória em SQL e Python.. As evidências foram encaminhadas ao responsável pela plataforma, que mantém o monitoramento e os bloqueios. Com as áreas de UX, Produto e Desenvolvimento, propôs-se uma checagem no início da jornada.

## Linha de raciocínio
1. Separar sessões de usuários únicos pelo identificador de contato.
2. Medir quantos contatos tentaram mais de um documento e em que faixas.
3. Ver se o comportamento era pontual ou recorrente ao longo do tempo.
4. Agrupar estabelecimentos por uma chave composta de local (CEP, número, complemento).
5. Comparar o que a validação existente barrava com o que avançava.
6. Priorizar a revisão manual com uma pontuação simples e explicável.

## Como rodar
```bash
pip install -r requirements.txt
python data/gerar_dados_sinteticos.py      # cria os CSVs sintéticos em data/
python python/investigacao_completa.py     # roda o pipeline e gera saida/
```
Para rodar o SQL localmente, carregue os CSVs no DuckDB:
```python
import duckdb
con = duckdb.connect()
con.execute("CREATE TABLE tentativas_cadastro AS SELECT * FROM read_csv_auto('data/tentativas_cadastro.csv')")
con.execute("CREATE TABLE eventos_jornada AS SELECT * FROM read_csv_auto('data/eventos_jornada.csv')")
print(con.execute(open('sql/07_investigacao_completa.sql').read()).df())
```
O SQL está em dialeto ANSI/DuckDB. Em outros bancos, ajuste funções de data (por exemplo, `DATE_TRUNC(data_sessao, MONTH)` no BigQuery).

## Estrutura
| Arquivo | O que mostra |
|---|---|
| `sql/01_base_e_granularidade.sql` | Sessões x usuários únicos por mês |
| `sql/02_funil_por_etapa.sql` | Funil por etapa, em usuários únicos |
| `sql/03_contatos_com_multiplos_documentos.sql` | Contatos por faixa de documentos |
| `sql/04_recorrencia_mensal.sql` | Contatos suspeitos ao longo do tempo |
| `sql/05_validacao_barrou_vs_avancou.sql` | Resultado da validação nos casos suspeitos |
| `sql/06_locais_com_multiplos_estabelecimentos.sql` | Locais com vários documentos |
| `sql/07_investigacao_completa.sql` | Uma linha por contato, com pontuação e prioridade |
| `python/investigacao_completa.py` | Pipeline completo: carga, métricas, agrupamento por local, pontuação, gráficos e exportação |
| `data/gerar_dados_sinteticos.py` | Gerador dos dados fictícios |

## Exemplo de saída
![Resumo](docs/resumo-exemplo.png)

## Limitações
- A pontuação é uma regra simples, pensada para priorizar revisão manual, não para decidir bloqueios.
- Não houve acesso a perdas financeiras, então o impacto é medido em volume e qualidade dos indicadores.
- Monitoramento e bloqueios seguem com o responsável pela plataforma.
