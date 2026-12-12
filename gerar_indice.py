"""Junta as pastas de contribuicoes/ num indice unico para o painel "Dados das placas".

Uso: python gerar_indice.py   (grava contribuicoes/indice.json). O GitHub Pages roda isto a cada push,
e o servidor.py gera o indice na hora.
"""
import glob
import json
import math
import os

RAIZ = os.path.dirname(os.path.abspath(__file__))


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def texto(v):
    return str(v)[:40]


def sessoes(pasta, placa):
    """Para cada video, todos os quadros gravados em ordem de instante: [t, p_sim, p_placa, ms].
    O video roda em laco, entao juntar as passagens cobre melhor as placas lentas."""
    videos, completos = {}, {}
    for arquivo in sorted(glob.glob(os.path.join(pasta, "sessao_*.jsonl"))):
        for linha in open(arquivo, encoding="utf-8"):
            try:
                e = json.loads(linha)
                if e.get("placa") != placa:
                    continue
                q = [e["t"], e["p_sim"], e["p_placa"], e["lat_placa_ms"]]
                if all(num(v) for v in q):
                    videos.setdefault(texto(e["fonte"]), []).append(q)
                    if e.get("modo") == "completo":       # testar_tudo.py: todos os quadros
                        por_arquivo = completos.setdefault(texto(e["fonte"]), {})
                        por_arquivo.setdefault(arquivo, []).append(q)
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    # havendo gravacao completa, vale a mais recente (sem misturar com sessoes parciais)
    for nome, por_arquivo in completos.items():
        videos[nome] = por_arquivo[max(por_arquivo)]
    return {nome: sorted(q)[:3000] for nome, q in videos.items()}


def indice():
    placas = []
    for pasta in sorted(glob.glob(os.path.join(RAIZ, "contribuicoes", "*", ""))):
        try:
            info = json.load(open(os.path.join(pasta, "info.json"), encoding="utf-8"))
            r = json.load(open(glob.glob(os.path.join(pasta, "resultado_*.json"))[0], encoding="utf-8"))
            d = {"apelido": texto(info["apelido"]), "placa": texto(info["placa"]), "chip": texto(info["chip"]),
                 "variante": texto(info["variante"]), "flash_kb": int(info["flash_kb"]),
                 "ram_kb": int(info["ram_kb"]), "passou": bool(r["passou"]), "casos": int(r["casos"]),
                 "mesma_classe": int(r["mesma_classe"]), "diferenca_maxima": float(r["diferenca_maxima"]),
                 "latencia_ms": float(r["latencia_us"]["mediana"]) / 1000,
                 "clk_mhz": float(r["identificacao"].get("clk_hz", 0)) / 1e6}
            d["videos"] = sessoes(pasta, d["placa"])
            placas.append(d)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as erro:
            print("ignorada", os.path.basename(os.path.dirname(pasta)), type(erro).__name__)
    return placas


if __name__ == "__main__":
    with open(os.path.join(RAIZ, "contribuicoes", "indice.json"), "w", encoding="utf-8") as f:
        json.dump(indice(), f, separators=(",", ":"))
    print("contribuicoes/indice.json gerado")
