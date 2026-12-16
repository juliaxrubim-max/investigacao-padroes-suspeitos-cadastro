"""Investigação de padrões suspeitos no cadastro: pipeline completo em Python.

Roda com os dados sintéticos de data/ (nenhum dado real). Etapas:
  1. Carregar e normalizar
  2. Sessões x usuários únicos
  3. Contatos com múltiplos documentos
  4. Recorrência ao longo do tempo
  5. Agrupamento de estabelecimentos por local físico (chave composta + nomes parecidos)
  6. Pontuação de risco simples e explicável (sem ML)
  7. Exportar evidências e gráficos

Uso:  python python/investigacao_completa.py
"""
from difflib import SequenceMatcher
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "saida"
SAIDA.mkdir(exist_ok=True)


# ---------------------------------------------------------------- 1. carga
def carregar() -> pd.DataFrame:
    df = pd.read_csv(RAIZ / "data" / "tentativas_cadastro.csv", parse_dates=["data_sessao"])
    df["cpf"] = df["cpf"].astype(str).str.zfill(11)
    df["complemento"] = df["complemento"].fillna("")
    df["mes"] = df["data_sessao"].dt.to_period("M").dt.to_timestamp()
    # nome normalizado: minúsculo, sem sufixos comuns e sem espaços duplicados
    df["nome_norm"] = (df["nome_estabelecimento"].str.lower()
                       .str.replace(r"\b(me|ltda|eireli)\b", "", regex=True)
                       .str.replace(r"\s+", " ", regex=True).str.strip())
    # chave composta do local físico
    df["chave_local"] = (df["cep"].astype(str).str.zfill(5) + "|" + df["numero"].astype(str)
                         + "|" + df["complemento"].str.lower().str.strip())
    return df


# ------------------------------------------------ 2. sessões x usuários únicos
def sessoes_vs_usuarios(df: pd.DataFrame) -> pd.DataFrame:
    t = df.groupby("mes").agg(sessoes=("id_sessao", "nunique"),
                              usuarios_unicos=("id_contato", "nunique")).reset_index()
    t["sessoes_por_usuario"] = (t["sessoes"] / t["usuarios_unicos"]).round(2)
    return t


# ------------------------------------------- 3. contatos com vários documentos
def por_contato(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("id_contato").agg(
        primeira_tentativa=("data_sessao", "min"),
        tentativas=("id_sessao", "nunique"),
        documentos=("cpf", "nunique"),
        locais=("chave_local", "nunique"),
        barradas=("resultado_validacao", lambda s: (s != "aprovado").sum()),
        aprovadas=("resultado_validacao", lambda s: (s == "aprovado").sum()),
    ).reset_index()
    g["faixa_documentos"] = pd.cut(g["documentos"], [0, 1, 2, 5, 999],
                                   labels=["1", "2", "3-5", "6+"])
    return g


# ------------------------------------------------------------ 4. recorrência
def recorrencia(contatos: pd.DataFrame) -> pd.DataFrame:
    contatos = contatos.assign(mes=contatos["primeira_tentativa"].dt.to_period("M").dt.to_timestamp(),
                               suspeito=contatos["documentos"] > 1)
    r = contatos.groupby("mes").agg(contatos_novos=("id_contato", "count"),
                                    contatos_suspeitos=("suspeito", "sum")).reset_index()
    r["pct_suspeitos"] = (100 * r["contatos_suspeitos"] / r["contatos_novos"]).round(2)
    return r


# --------------------------------------------------- 5. agrupamento por local
def similaridade(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def locais_compartilhados(df: pd.DataFrame, min_docs: int = 3) -> pd.DataFrame:
    g = df.groupby("chave_local").agg(
        documentos=("cpf", "nunique"),
        contatos=("id_contato", "nunique"),
        nomes=("nome_norm", lambda s: sorted(set(s))),
    ).reset_index()
    g = g[g["documentos"] >= min_docs].copy()
    # nomes diferentes só na forma (maiúscula, sufixo) tendem a ser a mesma operação
    g["similaridade_media_nomes"] = g["nomes"].apply(
        lambda ns: round(sum(similaridade(a, b) for i, a in enumerate(ns) for b in ns[i + 1:])
                         / max(1, len(ns) * (len(ns) - 1) / 2), 2) if len(ns) > 1 else 1.0)
    return g.sort_values(["documentos", "contatos"], ascending=False)


# ----------------------------------------------------------- 6. pontuação
def pontuar(contatos: pd.DataFrame, df: pd.DataFrame, locais: pd.DataFrame) -> pd.DataFrame:
    chaves = set(locais["chave_local"])
    em_local = (df[df["chave_local"].isin(chaves)]["id_contato"].drop_duplicates())
    c = contatos.copy()
    c["em_local_compartilhado"] = c["id_contato"].isin(em_local).astype(int)
    c["pontuacao"] = ((c["documentos"] >= 2).astype(int)
                      + 2 * (c["documentos"] >= 5).astype(int)
                      + 2 * c["em_local_compartilhado"]
                      + ((c["barradas"] > 0) & (c["aprovadas"] > 0)).astype(int))
    c["prioridade_revisao"] = pd.cut(c["pontuacao"], [-1, 1, 3, 99], labels=["baixa", "media", "alta"])
    return c.sort_values(["pontuacao", "documentos"], ascending=False)


# ------------------------------------------------------------- 7. saídas
def graficos(sess: pd.DataFrame, rec: pd.DataFrame, contatos: pd.DataFrame) -> None:
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    ax[0].plot(sess["mes"], sess["sessoes"], label="Sessões")
    ax[0].plot(sess["mes"], sess["usuarios_unicos"], label="Usuários únicos")
    ax[0].set_title("Sessões x usuários únicos"); ax[0].legend()
    ax[1].bar(rec["mes"], rec["pct_suspeitos"], width=20, color="#d64545")
    ax[1].set_title("% de contatos com mais de um documento")
    contatos["faixa_documentos"].value_counts().reindex(["1", "2", "3-5", "6+"]).plot.bar(ax=ax[2], color="#087254")
    ax[2].set_title("Contatos por faixa de documentos"); ax[2].set_yscale("log")
    for a in ax:
        a.tick_params(axis="x", rotation=45)
    fig.tight_layout(); fig.savefig(SAIDA / "resumo.png", dpi=130)


def main() -> None:
    df = carregar()
    sess = sessoes_vs_usuarios(df)
    contatos = por_contato(df)
    rec = recorrencia(contatos)
    locais = locais_compartilhados(df)
    risco = pontuar(contatos, df, locais)

    print("== Sessões x usuários únicos (3 primeiros meses)"); print(sess.head(3).to_string(index=False))
    print("\n== Contatos por faixa de documentos"); print(contatos["faixa_documentos"].value_counts().sort_index().to_string())
    print("\n== Recorrência (% suspeitos por mês)"); print(rec[["mes", "pct_suspeitos"]].to_string(index=False))
    print(f"\n== Locais com 3+ documentos: {len(locais)}")
    print("\n== Prioridade de revisão"); print(risco["prioridade_revisao"].value_counts().to_string())

    risco[risco["pontuacao"] >= 2].to_csv(SAIDA / "contatos_para_revisao.csv", index=False)
    locais.drop(columns="nomes").to_csv(SAIDA / "locais_compartilhados.csv", index=False)
    graficos(sess, rec, contatos)
    print(f"\nArquivos gerados em {SAIDA}")


if __name__ == "__main__":
    main()
