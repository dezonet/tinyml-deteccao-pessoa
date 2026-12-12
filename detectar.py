"""Mostra as placas ligadas a este computador: portas seriais e unidades de gravacao."""
import os
import string
import sys

from serial.tools import list_ports

FABRICANTES = {0x2E8A: "Raspberry Pi", 0x303A: "Espressif", 0x10C4: "ponte CP210x", 0x1A86: "ponte CH340",
               0x0403: "ponte FTDI", 0x2341: "Arduino", 0x0483: "STMicroelectronics", 0x239A: "Adafruit"}


def unidades():
    """(caminho, nome) das unidades que placas usam para receber firmware."""
    if sys.platform == "win32":
        import ctypes
        for letra in string.ascii_uppercase[3:]:
            nome = ctypes.create_unicode_buffer(64)
            if ctypes.windll.kernel32.GetVolumeInformationW(f"{letra}:\\", nome, 64, None, None, None, None, 0):
                yield f"{letra}:\\", nome.value
    else:
        for base in ("/Volumes", "/media/" + os.environ.get("USER", ""), "/run/media/" + os.environ.get("USER", "")):
            if os.path.isdir(base):
                for nome in os.listdir(base):
                    yield os.path.join(base, nome), nome


achou = False
for p in list_ports.comports():
    if p.vid in FABRICANTES:
        achou = True
        print(f"porta {p.device}: {FABRICANTES[p.vid]} (VID:PID {p.vid:04X}:{p.pid:04X}) {p.description}")
for caminho, nome in unidades():
    if nome.startswith(("RPI-RP2", "RP2350", "NOD_", "NODE_", "DIS_", "DAPLINK", "MBED")):
        achou = True
        print(f"unidade {caminho}: {nome}")
if not achou:
    print("Nenhuma placa encontrada. Confira se o cabo transmite dados (muitos so carregam).")
