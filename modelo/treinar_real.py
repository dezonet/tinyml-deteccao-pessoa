"""Treina o mesmo modelo de treinar.py com frames reais da PIROPO (camera conv_2B)
somados a cenas sinteticas. As sequencias test1..test3 ficam FORA do treino.

PIROPO: uso livre apenas para pesquisa; citar del-Blanco et al., Signal Processing:
Image Communication, 2021. Nao redistribuir os videos.

Uso: python treinar_real.py [pasta_dos_videos]
"""
import csv
import subprocess
import sys

import numpy as np

import treinar

PASTA = sys.argv[1] if len(sys.argv) > 1 else "PIROPO"
IMG = treinar.IMG
rng = np.random.default_rng(1)
sintetico = treinar.gerar_dataset


def frames(nome):
    cru = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{PASTA}/{nome}.webm",
                          "-vf", f"scale={IMG}:{IMG},format=gray", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(cru, np.uint8).reshape(-1, IMG, IMG, 1).astype(np.float32) / 255


def rotulos(nome):
    with open(f"{PASTA}/groundTruth_{nome}.csv") as f:
        return np.array([any(c.strip() not in ("0", "") for c in r[1:])
                         for r in csv.reader(f) if r], np.float32)


def variar(x):
    """Espelho, brilho, contraste e deslocamento aleatorios."""
    s = x.copy()
    for i in range(len(s)):
        q = s[i, :, :, 0]
        if rng.random() < 0.5:
            q = q[:, ::-1]
        q = np.roll(q, tuple(rng.integers(-6, 7, 2)), axis=(0, 1))
        q = (q - 0.5) * rng.uniform(0.7, 1.3) + 0.5 + rng.uniform(-0.15, 0.15)
        s[i, :, :, 0] = np.clip(q, 0, 1)
    return s


def carregar():
    tr, va = [], []
    for nome in ("conv2B_training", "conv2B_training_seats", "conv2B_training_bg"):
        x = frames(nome)
        y = np.zeros(len(x), np.float32) if nome.endswith("_bg") else rotulos(nome)
        n = min(len(x), len(y))
        x, y = x[:n], y[:n]
        # validacao: blocos contiguos (frames vizinhos sao quase iguais)
        bloco = (np.arange(n) // 100) % 7 == 6
        tr.append((x[~bloco], y[~bloco]))
        va.append((x[bloco], y[bloco]))
    xtr = np.concatenate([a for a, _ in tr]); ytr = np.concatenate([b for _, b in tr])
    xva = np.concatenate([a for a, _ in va]); yva = np.concatenate([b for _, b in va])
    # equilibra as classes
    pos, neg = np.where(ytr == 1)[0], np.where(ytr == 0)[0]
    m = max(len(pos), len(neg))
    idx = np.concatenate([rng.choice(pos, m), rng.choice(neg, m)])
    xs, ys = sintetico(3000)
    xtr = np.concatenate([variar(xtr[idx]), variar(xtr[idx]), xs])
    ytr = np.concatenate([ytr[idx], ytr[idx], ys])
    ordem = rng.permutation(len(xtr))
    print(f"treino: {len(xtr)} amostras | validacao real: {len(xva)} frames")
    return (xtr[ordem], ytr[ordem]), (xva, yva)


if __name__ == "__main__":
    treino, validacao = carregar()
    treinar.gerar_dataset = lambda n: treino if n == 4000 else validacao
    treinar.OUT = treinar.os.path.join(treinar.os.path.dirname(treinar.OUT), "saida_real")
    treinar.main(epocas=40)
