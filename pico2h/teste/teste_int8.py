"""Confere o modelo_int8.c, no PC, contra o interpretador de referencia do TensorFlow Lite.

Criterio, fixado antes de medir: a mesma saida int8 em todos os quadros.
Tambem informa (sem criterio) a diferenca para o modelo float.
"""
import json
import os
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
import tensorflow as tf

AQUI = os.path.dirname(os.path.abspath(__file__))
PICO = os.path.dirname(AQUI)
RAIZ = os.path.dirname(PICO)


def compilar(exe, *opcoes):
    subprocess.run([sys.executable, "-m", "ziglang", "cc", "-O2", "-I", PICO, *opcoes,
                    os.path.join(AQUI, "test_int8.c"), os.path.join(PICO, "modelo_int8.c"), "-o", exe], check=True)


def rodar(exe, quadros):
    arq = os.path.join(AQUI, "casos_int8.bin")
    quadros.tofile(arq)
    return np.array([float(v) for v in subprocess.run([exe, arq], check=True, capture_output=True,
                                                      text=True).stdout.split()])


def quadros_de_teste():
    casos = json.load(open(os.path.join(RAIZ, "simulador", "casos_teste.json")))
    lista = [np.clip(np.round(np.array(c["x"], np.float32) * 255), 0, 255).astype(np.uint8) for c in casos]
    for v in ("corredor_vazio", "pessoa_atravessa", "pessoa_para", "pessoa_entra_e_sai"):
        leitor = imageio_ffmpeg.read_frames(os.path.join(RAIZ, "videos", v + ".webm"), pix_fmt="gray", bits_per_pixel=8,
                                            output_params=["-vf", "scale=96:96"])
        next(leitor)
        lista += [np.frombuffer(b, np.uint8) for b in leitor]
    r = np.random.default_rng(1)
    lista += [np.zeros(9216, np.uint8), np.full(9216, 255, np.uint8)]
    for i in range(600):                      # ruido com brilho e contraste variados
        base, amp = r.integers(0, 256), r.integers(1, 256)
        lista.append(np.clip(r.integers(-amp, amp + 1, 9216) // 2 + base, 0, 255).astype(np.uint8))
    return np.stack([q.reshape(9216) for q in lista])


def referencia(quadros):
    it = tf.lite.Interpreter(
        model_path=os.path.join(RAIZ, "modelo", "saida", "pessoa_cnn_int8.tflite"),
        experimental_op_resolver_type=tf.lite.experimental.OpResolverType.BUILTIN_REF)
    it.allocate_tensors()
    e, s = it.get_input_details()[0], it.get_output_details()[0]
    escala, zero = e["quantization"]
    saidas = []
    for q in quadros:
        x = np.clip(np.round(q.astype(np.float32) / 255.0 / escala + zero), -128, 127).astype(np.int8)
        it.set_tensor(e["index"], x.reshape(e["shape"]))
        it.invoke()
        saidas.append((int(it.get_tensor(s["index"])[0, 0]) + 128) / 256.0)
    return np.array(saidas)


if __name__ == "__main__":
    q = quadros_de_teste()
    ref = referencia(q)
    exe = os.path.join(AQUI, "test_int8.exe")
    for nome, opcoes in (("duplo", ()), ("simples", ("-DARREDONDAMENTO_SIMPLES",))):
        compilar(exe, *opcoes)
        meu = rodar(exe, q)
        dif = np.abs(meu - ref) * 256
        print(f"arredondamento {nome}: {int((dif == 0).sum())} de {len(q)} iguais, diferenca maxima {dif.max():.0f} passos de 1/256")
