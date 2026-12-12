"""Converte modelo/saida/pesos.json em pico2h/pesos_modelo.h (floats em C).

Mesma arquitetura e mesma ordem de pesos do simulador (JS) e do treino (Keras).
Uso: python gerar_pesos_h.py
"""
import json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
pesos = json.load(open(os.path.join(ROOT, "..", "modelo", "saida", "pesos.json"), encoding="utf-8"))

def arr(nome, valores):
    corpo = ",\n  ".join(", ".join(f"{v:.8e}f" for v in valores[i:i + 6]) for i in range(0, len(valores), 6))
    return f"static const float {nome}[{len(valores)}] = {{\n  {corpo}\n}};\n"

linhas = ["/* Gerado por gerar_pesos_h.py a partir de modelo/saida/pesos.json. NAO editar a mao. */",
          "#ifndef PESOS_MODELO_H", "#define PESOS_MODELO_H", ""]
convs = [c for c in pesos["camadas"] if c["tipo"] == "conv"]
dense = [c for c in pesos["camadas"] if c["tipo"] == "dense"][0]
for i, c in enumerate(convs, 1):
    linhas.append(f"/* conv{i}: kernel {c['kernel']}x{c['kernel']}, stride {c['stride']}, filtros {c['filtros']} */")
    linhas.append(arr(f"CONV{i}_W", c["w"]))
    linhas.append(arr(f"CONV{i}_B", c["b"]))
linhas.append(f"/* dense: {len(dense['w'])} pesos */")
linhas.append(arr("DENSE_W", dense["w"]))
linhas.append(arr("DENSE_B", dense["b"]))
linhas += ["#endif /* PESOS_MODELO_H */", ""]

with open(os.path.join(ROOT, "pesos_modelo.h"), "w", encoding="utf-8") as f:
    f.write("\n".join(linhas))
print("ok: pesos_modelo.h gerado")
