"""Extrai do pessoa_cnn_int8.tflite os pesos e as constantes de quantizacao e grava pesos_int8.h.

Uso: python gerar_int8_h.py
"""
import math
import os

import numpy as np
import tensorflow as tf

AQUI = os.path.dirname(os.path.abspath(__file__))
TFLITE = os.path.join(AQUI, "..", "modelo", "saida", "pessoa_cnn_int8.tflite")


def multiplicador(real):
    """real = m * 2^(shift - 31), como o QuantizeMultiplier do TFLite."""
    fr, shift = math.frexp(real)
    m = int(round(fr * (1 << 31)))
    if m == (1 << 31):
        m, shift = m // 2, shift + 1
    return m, shift


it = tf.lite.Interpreter(model_path=TFLITE)
it.allocate_tensors()
det = {d["index"]: d for d in it.get_tensor_details()}
ops = [o for o in it._get_ops_details() if o["op_name"] != "DELEGATE"]
assert [o["op_name"] for o in ops] == ["CONV_2D"] * 3 + ["MEAN", "FULLY_CONNECTED", "LOGISTIC"]
esc = lambda i: det[i]["quantization_parameters"]["scales"].astype(np.float64)
zp = lambda i: int(det[i]["quantization_parameters"]["zero_points"][0])
dado = lambda i: it.get_tensor(i)

saida = ["/* Gerado por gerar_int8_h.py a partir de pessoa_cnn_int8.tflite. Nao editar. */", "#include <stdint.h>"]


def vetor(tipo, nome, v):
    v = np.asarray(v).ravel()
    corpo = ",\n  ".join(", ".join(str(int(a)) for a in v[i:i + 16]) for i in range(0, len(v), 16))
    saida.append(f"static const {tipo} {nome}[{len(v)}] = {{\n  {corpo}\n}};")


# entrada: mesma conta do treino, round(x / escala + zp) com x = pixel / 255
ent = ops[0]["inputs"][0]
vetor("int8_t", "LUT_ENTRADA", np.clip(np.round(np.arange(256) / 255.0 / esc(ent)[0] + zp(ent)), -128, 127))

for n, op in enumerate(ops[:3], 1):
    x, w, b = (int(i) for i in op["inputs"])
    y = int(op["outputs"][0])
    pesos = dado(w)                                  # [saida, k, k, entrada]
    vetor("int8_t", f"W{n}", pesos)
    vetor("int32_t", f"B{n}", dado(b))
    mults = [multiplicador(float(esc(x)[0] * s / esc(y)[0])) for s in esc(w)]
    vetor("int32_t", f"M{n}", [m for m, _ in mults])
    vetor("int8_t", f"S{n}", [s for _, s in mults])
    saida.append(f"#define ZX{n} ({zp(x)})\n#define ZY{n} ({zp(y)})")

# media global (QuantizedMeanOrSum do TFLite)
x, y = int(ops[3]["inputs"][0]), int(ops[3]["outputs"][0])
num = int(det[x]["shape"][1] * det[x]["shape"][2])
sh = num.bit_length() - 1
m, s = multiplicador(float(esc(x)[0] / esc(y)[0]) * (1 << sh) / num)
saida.append(f"#define MEDIA_M {m}\n#define MEDIA_S {s - sh}\n#define MEDIA_ZX ({zp(x)})\n#define MEDIA_ZY ({zp(y)})")

x, w, b = (int(i) for i in ops[4]["inputs"])
y = int(ops[4]["outputs"][0])
vetor("int8_t", "WD", dado(w))
m, s = multiplicador(float(esc(x)[0] * esc(w)[0] / esc(y)[0]))
saida.append(f"#define BD ({int(dado(b)[0])})\n#define MD {m}\n#define SD {s}\n#define ZXD ({zp(x)})\n#define ZYD ({zp(y)})")

# sigmoide tabelada: uma saida para cada entrada int8
q = np.arange(-128, 128)
p = 1.0 / (1.0 + np.exp(-(q - zp(y)) * esc(y)[0]))
z = int(ops[5]["outputs"][0])
vetor("int8_t", "LUT_SIGMOIDE", np.clip(np.round(p / esc(z)[0]) + zp(z), -128, 127))

open(os.path.join(AQUI, "pesos_int8.h"), "w").write("\n".join(saida) + "\n")
print("pesos_int8.h gerado")
