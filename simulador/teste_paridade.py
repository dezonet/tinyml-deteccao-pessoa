"""Gera cenas de teste e as probabilidades do Keras, para comparar com o JS do simulador."""
import json, os, sys
import numpy as np
import tensorflow as tf

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "..", "modelo"))
import treinar  # reutiliza o gerador de cenas

modelo = tf.keras.models.load_model(os.path.join(ROOT, "..", "modelo", "saida", "pessoa_cnn.keras"))
casos = []
for i in range(40):
    cena = treinar.gerar_cena(bool(i % 2))
    p = float(modelo.predict(cena[None, :, :, None], verbose=0)[0, 0])
    casos.append({"x": cena.flatten().round(5).tolist(), "p_keras": p})
with open(os.path.join(ROOT, "casos_teste.json"), "w") as f:
    json.dump(casos, f)
print("casos gerados:", len(casos))
