"""Compila (PlatformIO + ESP-IDF) e gera pessoa_esp32c6.bin (imagem unica, grava em 0x0).

Uso: python compilar.py          compila
     python compilar.py COM8     compila e grava (substitui o programa da placa)
     python compilar.py --int8 [COM8]   o mesmo com o modelo quantizado (pessoa_esp32c6_int8.bin)
Gravar so o binario pronto: python -m esptool --chip esp32c6 --port COM8 write-flash 0x0 pessoa_esp32c6.bin
"""
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
INT8 = "--int8" in sys.argv
PORTAS = [x for x in sys.argv[1:] if x != "--int8"]
ENV = "esp32c6_int8" if INT8 else "esp32c6"
SAIDA = os.path.join(AQUI, "pessoa_esp32c6_int8.bin" if INT8 else "pessoa_esp32c6.bin")
pio = [sys.executable, "-m", "platformio", "run", "-d", AQUI, "-e", ENV]
subprocess.run(pio, check=True)
obj = os.path.join(AQUI, ".pio", "build", ENV)
subprocess.run([sys.executable, "-m", "esptool", "--chip", "esp32c6", "merge-bin", "-o", SAIDA,
                "0x0", os.path.join(obj, "bootloader.bin"), "0x8000", os.path.join(obj, "partitions.bin"),
                "0x10000", os.path.join(obj, "firmware.bin")], check=True)
if PORTAS:
    subprocess.run([sys.executable, "-m", "esptool", "--chip", "esp32c6", "--port", PORTAS[0],
                    "write-flash", "0x0", SAIDA], check=True)
