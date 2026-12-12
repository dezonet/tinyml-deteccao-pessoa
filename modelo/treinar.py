"""Treina um classificador minusculo de presenca de pessoa (96x96 cinza).

Saidas (em modelo/saida/):
  - pessoa_cnn.keras        modelo float (referencia)
  - pessoa_cnn_int8.tflite  modelo quantizado INT8 para TFLite Micro / Pico 2 H
  - pesos.json              pesos float para o simulador web (mesma arquitetura)
  - model_data.h            array C do .tflite (para incluir no firmware)

AVISO: os dados sao SINTETICOS (silhuetas em corredor). A acuracia medida aqui
vale so para o pipeline. Para o trabalho, treine com imagens reais do grupo.

Uso: python treinar.py
"""
import json
import os
import numpy as np
import tensorflow as tf

SEED = 0
IMG = 96
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saida")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(SEED)


def gerar_cena(com_pessoa: bool) -> np.ndarray:
    """Cena 96x96 em tons de cinza [0,1]. Pessoa = silhueta escura."""
    y = np.linspace(0.25, 0.6, IMG)[:, None]
    img = np.repeat(y, IMG, axis=1)
    img += rng.normal(0, 0.03, (IMG, IMG))
    img += rng.uniform(-0.08, 0.08)  # variacao de iluminacao
    if com_pessoa:
        cx = rng.uniform(15, IMG - 15)
        escala = rng.uniform(0.7, 1.2)
        base = IMG * 0.9
        yy, xx = np.mgrid[0:IMG, 0:IMG]
        cabeca = (xx - cx) ** 2 + (yy - (base - 46 * escala)) ** 2 < (7 * escala) ** 2
        tronco = ((xx - cx) / (9 * escala)) ** 2 + ((yy - (base - 30 * escala)) / (20 * escala)) ** 2 < 1
        mascara = cabeca | tronco
        img[mascara] = rng.uniform(0.05, 0.2)
    return np.clip(img, 0, 1).astype(np.float32)


def gerar_dataset(n: int):
    x = np.zeros((n, IMG, IMG, 1), np.float32)
    y = np.zeros((n,), np.float32)
    for i in range(n):
        rotulo = i % 2
        x[i, :, :, 0] = gerar_cena(bool(rotulo))
        y[i] = rotulo
    idx = rng.permutation(n)
    return x[idx], y[idx]


def construir():
    return tf.keras.Sequential([
        tf.keras.layers.Input((IMG, IMG, 1)),
        tf.keras.layers.Conv2D(8, 3, strides=2, padding="same", activation="relu"),
        tf.keras.layers.Conv2D(16, 3, strides=2, padding="same", activation="relu"),
        tf.keras.layers.Conv2D(16, 3, strides=2, padding="same", activation="relu"),
        tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dense(1, activation="sigmoid"),
    ])


def main(epocas=12):
    xtr, ytr = gerar_dataset(4000)
    xva, yva = gerar_dataset(800)
    modelo = construir()
    modelo.compile(optimizer=tf.keras.optimizers.Adam(1e-3),
                   loss="binary_crossentropy", metrics=["accuracy"])
    modelo.fit(xtr, ytr, validation_data=(xva, yva), epochs=epocas, batch_size=64, verbose=2)
    loss, acc = modelo.evaluate(xva, yva, verbose=0)
    print(f"validacao float: acuracia={acc:.3f}")
    modelo.save(os.path.join(OUT, "pessoa_cnn.keras"))

    # --- quantizacao INT8 (representative dataset = parte do treino)
    def representativo():
        for i in range(200):
            yield [xtr[i:i + 1]]

    conv = tf.lite.TFLiteConverter.from_keras_model(modelo)
    conv.optimizations = [tf.lite.Optimize.DEFAULT]
    conv.representative_dataset = representativo
    conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    conv.inference_input_type = tf.int8
    conv.inference_output_type = tf.int8
    tflite = conv.convert()
    caminho_tflite = os.path.join(OUT, "pessoa_cnn_int8.tflite")
    with open(caminho_tflite, "wb") as f:
        f.write(tflite)
    print(f"tflite int8: {len(tflite)} bytes")

    # --- acuracia do INT8 na validacao
    interp = tf.lite.Interpreter(model_content=tflite)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    outp = interp.get_output_details()[0]
    s_in, z_in = inp["quantization"]
    s_out, z_out = outp["quantization"]
    acertos = 0
    for i in range(len(xva)):
        q = np.round(xva[i] / s_in + z_in).clip(-128, 127).astype(np.int8)
        interp.set_tensor(inp["index"], q[None])
        interp.invoke()
        p = (interp.get_tensor(outp["index"])[0, 0].astype(np.float32) - z_out) * s_out
        acertos += int((p > 0.5) == (yva[i] > 0.5))
    print(f"validacao INT8: acuracia={acertos / len(xva):.3f}")

    # --- pesos float para o simulador web
    pesos = {"img": IMG, "camadas": []}
    for camada in modelo.layers:
        if isinstance(camada, tf.keras.layers.Conv2D):
            w, b = camada.get_weights()
            pesos["camadas"].append({"tipo": "conv", "stride": camada.strides[0],
                                     "filtros": int(w.shape[3]),
                                     "w": w.flatten().round(6).tolist(),
                                     "b": b.round(6).tolist(),
                                     "kernel": int(w.shape[0])})
        elif isinstance(camada, tf.keras.layers.Dense):
            w, b = camada.get_weights()
            pesos["camadas"].append({"tipo": "dense", "w": w.flatten().round(6).tolist(),
                                     "b": b.round(6).tolist()})
    with open(os.path.join(OUT, "pesos.json"), "w") as f:
        json.dump(pesos, f)

    # --- array C para o firmware
    linhas = [f"// Gerado por treinar.py a partir de pessoa_cnn_int8.tflite ({len(tflite)} bytes)",
              "#include <stdint.h>", "alignas(16) const unsigned char g_model_data[] = {"]
    for i in range(0, len(tflite), 12):
        linhas.append("  " + ", ".join(f"0x{b:02x}" for b in tflite[i:i + 12]) + ",")
    linhas.append("};")
    linhas.append(f"const unsigned int g_model_data_len = {len(tflite)};")
    with open(os.path.join(OUT, "model_data.h"), "w") as f:
        f.write("\n".join(linhas) + "\n")
    print("arquivos gerados em", OUT)


if __name__ == "__main__":
    main()
