"""Confere no PC que a versao de pouca RAM responde igual a versao de referencia."""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PICO = os.path.dirname(HERE)
casos = json.load(open(os.path.join(PICO, "..", "simulador", "casos_teste.json")))
q = np.clip(np.round(np.array([c["x"] for c in casos], np.float32) * 255), 0, 255).astype(np.uint8)
ruido = np.random.default_rng(0).integers(0, 256, (20, q.shape[1]), np.uint8)
np.concatenate([q, ruido]).tofile(os.path.join(HERE, "casos.bin"))
exe = os.path.join(HERE, "test_baixa_ram.exe")
fontes = [os.path.join(HERE, "test_baixa_ram.c"), os.path.join(PICO, "modelo.c"),
          os.path.join(PICO, "modelo_baixa_ram.c")]
subprocess.run([sys.executable, "-m", "ziglang", "cc", "-O2", "-I", PICO, *fontes, "-o", exe], check=True)
saida = subprocess.run([exe, os.path.join(HERE, "casos.bin")], check=True, capture_output=True, text=True).stdout
p = np.array([[float(v) for v in l.split()] for l in saida.splitlines()])
dif = float(np.abs(p[:, 0] - p[:, 1]).max())
print(f"quadros: {len(p)} | diferenca maxima: {dif:.2e}")
if len(p) != len(q) + len(ruido) or dif > 1e-6:
    sys.exit("FALHA")
print("OK: versao de pouca RAM igual a referencia")
