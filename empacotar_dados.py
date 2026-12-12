"""Junta os registros e o resultado do teste em contribuicoes/<apelido>-<placa>/ (e um .zip).

Uso: python empacotar_dados.py APELIDO PLACA CHIP VARIANTE FLASH_KB RAM_KB
  ex.: python empacotar_dados.py ana pico2 RP2350 float 46 205      (VARIANTE: float ou int8)
Nao inclui imagens nem videos. Revise os arquivos antes de enviar: o repositorio e publico.
"""
import glob
import json
import os
import re
import shutil
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) != 7 or not all(re.fullmatch(r"[A-Za-z0-9_-]{1,30}", a) for a in sys.argv[1:]):
    sys.exit(__doc__)
apelido, placa, chip, variante, flash_kb, ram_kb = sys.argv[1:]
if variante not in ("float", "int8") or not (flash_kb.isdigit() and ram_kb.isdigit()):
    sys.exit(__doc__)

nome = placa + ("-int8" if variante == "int8" else "")
resultado = os.path.join(RAIZ, "pico2h", "teste", f"resultado_{nome}.csv")
logs = glob.glob(os.path.join(RAIZ, "logs", "sessao_*.jsonl"))
# so sessoes em que ESTA placa respondeu
marca = f'"placa":"{placa}","p_placa"'
# as sessoes INT8 levam "variante":"int8"; as float nao
logs = [p for p, t in ((p, open(p, encoding="utf-8").read()) for p in logs)
        if marca in t and ('"variante":"int8"' in t) == (variante == "int8")]
resumo = resultado[:-4] + ".json"
if not (os.path.exists(resultado) and os.path.exists(resumo)):
    sys.exit(f"Falta {resultado}: rode pico2h/teste/teste_placa.py primeiro.")

destino = os.path.join(RAIZ, "contribuicoes", f"{apelido}-{nome}")
os.makedirs(destino, exist_ok=True)
for origem in [resultado, resumo] + logs:
    shutil.copy(origem, destino)
with open(os.path.join(destino, "info.json"), "w", encoding="utf-8") as f:
    json.dump({"apelido": apelido, "placa": placa, "chip": chip, "variante": variante,
               "flash_kb": int(flash_kb), "ram_kb": int(ram_kb), "sessoes": len(logs)}, f)
shutil.make_archive(destino, "zip", destino)
print(f"{len(logs)} sessoes + resultado em {destino} e {destino}.zip")
