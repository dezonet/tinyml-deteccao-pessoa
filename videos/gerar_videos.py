"""Gera videos de exemplo sinteticos (corredor com pessoa-silhueta).

Nao sao imagens reais: servem para testar o pipeline e a simulacao.
Uso:  python gerar_videos.py
Saida: videos/*.mp4 (ao lado deste script)
"""
import os
import subprocess
import numpy as np
import cv2

OUT = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 640, 360, 15


def fundo(rng):
    """Corredor simples: gradiente, piso e ruido leve."""
    img = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        v = int(60 + 80 * y / H)
        img[y, :] = (v, v - 5, v - 10)
    # piso
    cv2.rectangle(img, (0, int(H * 0.7)), (W, H), (70, 80, 90), -1)
    # porta ao fundo
    cv2.rectangle(img, (int(W * 0.44), int(H * 0.35)), (int(W * 0.56), int(H * 0.7)), (40, 60, 40), -1)
    noise = rng.integers(-6, 7, img.shape, dtype=np.int16)
    return np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)


def pessoa(img, cx, base_y, escala=1.0):
    """Silhueta simples: cabeca + tronco + pernas."""
    s = escala
    base_y = int(base_y)
    cor = (25, 25, 30)
    cv2.circle(img, (int(cx), int(base_y - 150 * s)), int(14 * s), cor, -1)        # cabeca
    cv2.ellipse(img, (int(cx), int(base_y - 105 * s)), (int(22 * s), int(45 * s)), 0, 0, 360, cor, -1)  # tronco
    cv2.line(img, (int(cx - 8 * s), int(base_y - 60 * s)), (int(cx - 12 * s), base_y), cor, max(2, int(8 * s)))
    cv2.line(img, (int(cx + 8 * s), int(base_y - 60 * s)), (int(cx + 12 * s), base_y), cor, max(2, int(8 * s)))


def escrever(nome, quadros):
    """Grava WebM (VP8): formato aberto que o navegador do simulador reproduz."""
    nome = nome.replace(".mp4", ".webm")
    caminho = os.path.join(OUT, nome)
    tmp = os.path.join(OUT, "_tmp_" + nome + ".avi")
    writer = cv2.VideoWriter(tmp, cv2.VideoWriter_fourcc(*"MJPG"), FPS, (W, H))
    for q in quadros:
        writer.write(q)
    writer.release()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-c:v", "libvpx",
                    "-b:v", "1M", "-pix_fmt", "yuv420p", caminho], check=True)
    os.remove(tmp)
    print(f"ok: {nome} ({len(quadros)} quadros)")


def main():
    rng = np.random.default_rng(42)
    base = fundo(rng)
    dur = 6 * FPS  # 6 s cada

    # 1) corredor vazio
    escrever("corredor_vazio.mp4", [base.copy() for _ in range(dur)])

    # 2) pessoa atravessa da esquerda para a direita
    quadros = []
    for i in range(dur):
        f = base.copy()
        x = -40 + (W + 80) * i / dur
        pessoa(f, x, H * 0.85)
        quadros.append(f)
    escrever("pessoa_atravessa.mp4", quadros)

    # 3) pessoa entra e para no meio
    quadros = []
    for i in range(dur):
        f = base.copy()
        x = min(W * 0.5, -40 + (W * 0.5 + 40) * i / (dur * 0.4))
        pessoa(f, x, H * 0.85)
        quadros.append(f)
    escrever("pessoa_para.mp4", quadros)

    # 4) pessoa aparece e some (metade do video)
    quadros = []
    for i in range(dur):
        f = base.copy()
        if i < dur // 2:
            pessoa(f, W * 0.3 + 20 * np.sin(i / 5), H * 0.85)
        quadros.append(f)
    escrever("pessoa_entra_e_sai.mp4", quadros)


if __name__ == "__main__":
    main()
