"""Demonstracao para filmar: envia os videos de exemplo a placa, em laco. Nao grava nada.

Uso: python demo.py [PORTA] [--passo 5]     (--passo 1 envia todos os quadros; Ctrl+C encerra)
"""
import argparse
import os
import subprocess
import time

import imageio_ffmpeg
import numpy as np
import serial
from serial.tools import list_ports

RAIZ = os.path.dirname(os.path.abspath(__file__))
VIDS = {0x2E8A, 0x303A, 0x10C4, 0x1A86, 0x0403, 0x2341, 0x0483, 0x239A}
ap = argparse.ArgumentParser()
ap.add_argument("porta", nargs="?")
ap.add_argument("--passo", type=int, default=5)
a = ap.parse_args()
porta = a.porta or next((p.device for p in list_ports.comports() if p.vid in VIDS), None)
if not porta:
    raise SystemExit("Placa nao encontrada.")


def quadros(nome):
    cru = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i",
                          os.path.join(RAIZ, "videos", nome), "-vf", "scale=96:96",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    rgb = np.frombuffer(cru, np.uint8).reshape(-1, 9216, 3).astype(float)
    return np.floor(rgb @ [0.299, 0.587, 0.114] + 0.5).astype(np.uint8)[::a.passo]


cenas = {"pessoa_atravessa.webm": "PESSOA ATRAVESSA", "corredor_vazio.webm": "CORREDOR VAZIO",
         "pessoa_entra_e_sai.webm": "ENTRA E SAI", "pessoa_para.webm": "PESSOA PARA"}
videos = {n: quadros(n) for n in cenas}
with serial.Serial(porta, 115200, timeout=20) as com:
    time.sleep(2.0)
    com.reset_input_buffer()


    def pedir(dados):
        com.write(b"\xaa\x55" + dados)
        if not com.readline():
            raise SystemExit("a placa nao respondeu")

    pedir(b"D")                                 # abertura animada
    try:
        while True:
            for nome, qs in videos.items():
                print(nome, flush=True)
                pedir(b"T" + cenas[nome].ljust(20).encode())
                for q in qs:
                    pedir(b"F" + q.tobytes())
    except KeyboardInterrupt:
        com.write(b"\xaa\x55R")
        print("fim")
