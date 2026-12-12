"""Envia os 40 casos de teste (em uint8) ao Pico e compara com o mesmo modelo.c
compilado no PC, usando exatamente os mesmos bytes. Grava resultado_placa.csv.

Uso: python teste_placa.py [PORTA]    (sem porta, procura uma placa pelo VID USB)
Serve para qualquer placa que fale o protocolo de docs/PROTOCOLO.md.
"""
import csv, json, os, re, subprocess, sys, time
import numpy as np
import serial
from serial.tools import list_ports

HERE = os.path.dirname(os.path.abspath(__file__))
PICO = os.path.dirname(HERE)
CAB = b"\xaa\x55"
# Raspberry Pi, Espressif, CP210x, CH340, FTDI, Arduino, STMicro, Adafruit
VIDS = {0x2E8A, 0x303A, 0x10C4, 0x1A86, 0x0403, 0x2341, 0x0483, 0x239A}

porta = sys.argv[1] if len(sys.argv) > 1 else next(
    (p.device for p in list_ports.comports() if p.vid in VIDS), None)
if not porta:
    sys.exit("Placa nao encontrada. Grave o firmware ou informe a porta.")

casos = json.load(open(os.path.join(PICO, "..", "simulador", "casos_teste.json")))
x = np.array([c["x"] for c in casos], np.float32)
q = np.clip(np.round(x * 255), 0, 255).astype(np.uint8)


def referencia(variante):
    """O mesmo codigo C no PC, sobre os mesmos bytes (float ou INT8, conforme a placa)."""
    int8 = variante == "int8"
    fontes = ("test_int8.c", "modelo_int8.c") if int8 else ("test_host.c", "modelo.c")
    exe = os.path.join(HERE, "test_int8.exe" if int8 else "test_host.exe")
    bin_path = os.path.join(HERE, "casos.bin")
    (q if int8 else q.astype(np.float32) / 255.0).tofile(bin_path)
    subprocess.run([sys.executable, "-m", "ziglang", "cc", "-O2", "-I", PICO, os.path.join(HERE, fontes[0]),
                    os.path.join(PICO, fontes[1]), "-o", exe], check=True)
    args = [exe, bin_path] + ([] if int8 else [str(len(q))])
    return [float(v) for v in subprocess.run(args, check=True, capture_output=True, text=True).stdout.split()]


def pedir(com, dados):
    com.write(dados)
    limite = time.time() + 15               # ignora linhas que nao sao resposta JSON
    while True:
        linha = com.readline().decode("utf-8", "replace").strip()
        if linha.startswith("{") or not linha or time.time() > limite:
            break
    if not linha.startswith("{"):
        sys.exit("a placa nao respondeu")
    return json.loads(linha)


linhas = []
with serial.Serial(porta, 115200, timeout=15) as com:
    time.sleep(2.0)                         # algumas placas reiniciam ao abrir a porta
    com.reset_input_buffer()
    ident = pedir(com, CAB + b"I")
    placa = re.sub(r"[^A-Za-z0-9_-]", "", str(ident.get("placa", ""))) or "desconhecida"
    print("porta", porta, "->", ident)
    int8 = ident.get("variante") == "int8"
    ref = referencia(ident.get("variante"))
    nome = placa + ("-int8" if int8 else "")
    pedir(com, CAB + b"R")
    for i, quadro in enumerate(q):
        r = pedir(com, CAB + b"F" + quadro.tobytes())
        if r.get("soma") != int(quadro.sum()):
            sys.exit(f"caso {i}: frame corrompido {r}")
        linhas.append((i, ref[i], r["p"], abs(r["p"] - ref[i]), r["lat_us"]))

with open(os.path.join(HERE, f"resultado_{nome}.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["caso", "p_pc", "p_placa", "diferenca", "latencia_us"])
    w.writerows(linhas)
lat = np.array([l[4] for l in linhas])
dif = max(l[3] for l in linhas)
iguais = sum((l[1] >= .5) == (l[2] >= .5) for l in linhas)
print(f"casos: {len(linhas)} | mesma classe: {iguais} | diferenca maxima: {dif:.2e}")
print(f"latencia: mediana {np.median(lat)/1000:.1f} ms | min {lat.min()/1000:.1f} | max {lat.max()/1000:.1f}")
# criterio de aprovacao, fixado antes de medir (o mesmo do teste no PC)
# INT8: a saida e inteira (multiplos de 1/256), entao tem de ser identica
passou = bool(iguais == len(linhas) and dif <= (1e-6 if int8 else 1e-3))
git = subprocess.run(["git", "-C", PICO, "rev-parse", "HEAD"], capture_output=True, text=True)
with open(os.path.join(HERE, f"resultado_{nome}.json"), "w") as f:
    json.dump({"identificacao": ident, "passou": passou, "mesma_classe": int(iguais), "casos": len(linhas),
               "diferenca_maxima": float(dif), "latencia_us": {"mediana": float(np.median(lat)),
               "min": int(lat.min()), "max": int(lat.max())}, "commit": git.stdout.strip()}, f, indent=2)
if not passou:
    sys.exit("FALHA: a placa nao bate com o codigo no PC")
print("OK: a placa bate com o codigo no PC")
