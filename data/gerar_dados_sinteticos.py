"""Gera dados 100% sintéticos para rodar os exemplos de SQL e Python.
Nenhum dado, nome, documento ou regra real. Saída: CSVs em data/."""
import numpy as np
import pandas as pd
from pathlib import Path

rng = np.random.default_rng(7)
OUT = Path(__file__).parent
N_CONTATOS = 9000
INICIO = pd.Timestamp("2025-01-01")
DIAS = 300

ETAPAS = ["inicio", "identificacao", "documento", "endereco", "validacao", "concluido"]
PREFIXOS = ["Mercado", "Padaria", "Farmácia", "Loja", "Bar", "Oficina", "Studio"]
SUFIXOS = ["Central", "Sol", "Bom Preço", "Família", "Express", "do Bairro", "Alfa"]


def cpf_ficticio(i):
    return f"{100000000 + i:011d}"


def nome():
    return f"{rng.choice(PREFIXOS)} {rng.choice(SUFIXOS)}"


def endereco():
    return (f"{rng.integers(0, 400):05d}", int(rng.integers(1, 300)),
            str(rng.choice(["", "", "", "sala 1", "sala 2", "loja A"])))


linhas, eventos = [], []
sid = 0
doc_seq = 0
data_ruido = lambda: INICIO + pd.Timedelta(days=int(rng.integers(0, DIAS)), minutes=int(rng.integers(0, 1440)))

# perfil de cada contato: normal (1 sessão), retentativa (mesmo doc) ou suspeito (vários docs)
perfis = rng.choice(["normal", "retentativa", "suspeito"], N_CONTATOS, p=[0.80, 0.15, 0.05])
# crescimento do comportamento suspeito ao longo do tempo
for c, perfil in enumerate(perfis):
    contato = f"c{c:05d}"
    if perfil == "normal":
        n_sess, n_docs = 1, 1
    elif perfil == "retentativa":
        n_sess, n_docs = int(rng.integers(2, 4)), 1
    else:
        n_docs = int(min(16, rng.geometric(0.22) + 1))
        n_sess = n_docs + int(rng.integers(0, 3))
    docs = []
    for _ in range(n_docs):
        doc_seq += 1
        docs.append(cpf_ficticio(doc_seq))
    base = data_ruido()
    if perfil == "suspeito":  # suspeitos concentrados na segunda metade do período
        base = INICIO + pd.Timedelta(days=int(rng.integers(DIAS // 2, DIAS)), minutes=int(rng.integers(0, 1440)))
    nm, (cep, num, comp) = nome(), endereco()
    for k in range(n_sess):
        sid += 1
        doc = docs[k % len(docs)]
        t = base + pd.Timedelta(minutes=int(k * rng.integers(3, 60)))
        if perfil == "suspeito":
            # mesma operação física com variações de nome e complemento
            nm_s = nm if rng.random() < 0.5 else nm.upper() + " ME"
            comp_s = comp if rng.random() < 0.7 else comp.upper()
            resultado = rng.choice(["aprovado", "barrado_limite", "barrado_documento"], p=[0.55, 0.30, 0.15])
        else:
            nm_s = nm  # retentativa: mesmo estabelecimento
            resultado = rng.choice(["aprovado", "barrado_limite", "barrado_documento"], p=[0.90, 0.02, 0.08])
        linhas.append((sid, contato, t, doc, nm_s, cep, num, comp, resultado))
        # funil: abandono progressivo
        for i, etapa in enumerate(ETAPAS):
            if i > 0 and rng.random() < 0.12:
                break
            eventos.append((sid, contato, etapa, i, t + pd.Timedelta(minutes=i)))

t = pd.DataFrame(linhas, columns=["id_sessao", "id_contato", "data_sessao", "cpf",
                                  "nome_estabelecimento", "cep", "numero", "complemento",
                                  "resultado_validacao"])
e = pd.DataFrame(eventos, columns=["id_sessao", "id_contato", "etapa", "ordem_etapa", "data_evento"])
t.to_csv(OUT / "tentativas_cadastro.csv", index=False)
e.to_csv(OUT / "eventos_jornada.csv", index=False)
print(f"tentativas_cadastro: {len(t)} linhas | eventos_jornada: {len(e)} linhas")
