"""Compila (PlatformIO + ESP-IDF) e gera pessoa_esp32c6.bin (imagem unica, grava em 0x0).

Uso: python compilar.py          compila
     python compilar.py COM8     compila e grava (substitui o programa da placa)
Gravar so o binario pronto: python -m esptool --chip esp32c6 --port COM8 write-flash 0x0 pessoa_esp32c6.bin
"""
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "pessoa_esp32c6.bin")
pio = [sys.executable, "-m", "platformio", "run", "-d", AQUI]
subprocess.run(pio, check=True)
obj = os.path.join(AQUI, ".pio", "build", "esp32c6")
subprocess.run([sys.executable, "-m", "esptool", "--chip", "esp32c6", "merge-bin", "-o", SAIDA,
                "0x0", os.path.join(obj, "bootloader.bin"), "0x8000", os.path.join(obj, "partitions.bin"),
                "0x10000", os.path.join(obj, "firmware.bin")], check=True)
if len(sys.argv) > 1:
    subprocess.run([sys.executable, "-m", "esptool", "--chip", "esp32c6", "--port", sys.argv[1],
                    "write-flash", "0x0", SAIDA], check=True)
