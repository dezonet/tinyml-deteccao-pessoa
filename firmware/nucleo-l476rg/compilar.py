"""Compila o firmware da Nucleo-L476RG. Precisa do arm-none-eabi-gcc (no PATH ou em C:\\pico).

Uso: python compilar.py            gera pessoa_l476.bin
     python compilar.py E:\\        compila e grava (copia para a unidade NOD_L476RG)
     python compilar.py --int8 [G:\\]   o mesmo com o modelo quantizado (pessoa_l476_int8.bin)
Gravar substitui o programa que esta na placa.
"""
import glob
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PICO2H = os.path.join(AQUI, "..", "..", "pico2h")
gcc = shutil.which("arm-none-eabi-gcc") or next(
    iter(glob.glob(r"C:\pico\tools\arm\**\arm-none-eabi-gcc.exe", recursive=True)), None)
if not gcc:
    sys.exit("arm-none-eabi-gcc nao encontrado (ver docs/FERRAMENTAS.md)")
ferramenta = lambda nome: os.path.join(os.path.dirname(gcc), "arm-none-eabi-" + nome)

int8 = "--int8" in sys.argv
destinos = [x for x in sys.argv[1:] if x != "--int8"]
sufixo = "_int8" if int8 else ""
elf, binario = os.path.join(AQUI, f"pessoa_l476{sufixo}.elf"), os.path.join(AQUI, f"pessoa_l476{sufixo}.bin")
fontes = [os.path.join(AQUI, "main.c"), os.path.join(AQUI, "startup.c"),
          os.path.join(PICO2H, "modelo_int8.c" if int8 else "modelo_baixa_ram.c")]
subprocess.run([gcc, "-mcpu=cortex-m4", "-mthumb", "-mfpu=fpv4-sp-d16", "-mfloat-abi=hard", "-O2",
                "-Wall", *(["-DMODELO_INT8"] if int8 else []), "-ffunction-sections", "-fdata-sections", "-I", PICO2H, *fontes,
                "-T", os.path.join(AQUI, "link.ld"), "-nostartfiles", "--specs=nano.specs",
                "--specs=nosys.specs", "-u", "_printf_float", "-Wl,--gc-sections", "-o", elf, "-lm"],
               check=True)
subprocess.run([ferramenta("objcopy"), "-O", "binary", elf, binario], check=True)
subprocess.run([ferramenta("size"), elf], check=True)
if destinos:
    shutil.copy(binario, destinos[0])
    print("copiado para", destinos[0])
