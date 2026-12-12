"""Compila a inferencia C (zig cc no PC), roda 40 casos e compara com o Keras.

Uso (a partir da pasta pico2h):
    python gerar_pesos_h.py
    python teste\\teste_pico2h.py
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PICO = os.path.dirname(HERE)
SIM = os.path.join(os.path.dirname(PICO), "simulador")
exe = os.path.join(HERE, "test_host.exe")

casos = json.load(open(os.path.join(SIM, "casos_teste.json"), encoding="utf-8"))
bin_path = os.path.join(HERE, "casos.bin")
np.array([c["x"] for c in casos], dtype=np.float32).tofile(bin_path)

srcs = [os.path.join(HERE, "test_host.c"), os.path.join(PICO, "modelo.c")]
subprocess.run([sys.executable, "-m", "ziglang", "cc", "-O2", "-I", PICO, *srcs, "-o", exe], check=True)
saida = subprocess.run([exe, bin_path, str(len(casos))], check=True, capture_output=True, text=True).stdout
probs_c = np.array([float(x) for x in saida.split()])

esperado = np.array([c["p_keras"] for c in casos])
dif = float(np.max(np.abs(probs_c - esperado)))
concord = int(np.sum((probs_c >= 0.5) == (esperado >= 0.5)))
print(f"casos: {len(casos)}")
print(f"diferenca maxima (C vs Keras): {dif:.2e}")
print(f"concordancia de classe: {concord}/{len(casos)}")
if dif > 1e-3 or concord != len(casos):
    print("FALHA")
    sys.exit(1)
print("OK: inferencia C bate com o Keras")
