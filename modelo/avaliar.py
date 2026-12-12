"""Mede o modelo float nas sequencias de teste da PIROPO (fora do treino)."""
import os
import tensorflow as tf
from treinar_real import frames, rotulos

m = tf.keras.models.load_model(os.path.join(os.path.dirname(os.path.abspath(__file__)), "saida_real", "pessoa_cnn.keras"))
T = [0, 0, 0, 0]
for i in (1, 2, 3):
    x, y = frames(f"conv2B_test{i}"), rotulos(f"conv2B_test{i}") > 0.5
    n = min(len(x), len(y)); y = y[:n]
    d = m.predict(x[:n], verbose=0)[:, 0] >= 0.5
    c = ((d & y).sum(), (~d & y).sum(), (d & ~y).sum(), (~d & ~y).sum())
    T = [a + b for a, b in zip(T, c)]
    print(f"test{i}: detectou {c[0]}/{c[0]+c[1]} | falso alarme {c[2]}/{c[2]+c[3]}")
vp, fn, fp, vn = T
print(f"TOTAL acerto {(vp+vn)/sum(T):.1%} | deteccao {vp/(vp+fn):.1%} | falso alarme {fp/(fp+vn):.1%}")
