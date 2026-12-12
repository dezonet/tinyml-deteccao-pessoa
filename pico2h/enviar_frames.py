"""Injeta frames de um video no Pico 2 H pela USB serial e mostra os eventos.

Usa ffmpeg para extrair frames 96x96 em tons de cinza e envia ao firmware (main.c).

Uso:
    python enviar_frames.py --porta COM5 --video ..\\videos\\pessoa_atravessa.webm --fps 10
Requer: pip install pyserial  e  ffmpeg no PATH.
"""
import argparse, subprocess, sys, time
import serial

PIX = 96 * 96


def frames_do_video(caminho, fps):
    cmd = ["ffmpeg", "-loglevel", "error", "-i", caminho,
           "-vf", f"fps={fps},scale=96:96,format=gray",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    proc = subprocess.run(cmd, check=True, capture_output=True)
    dados = proc.stdout
    n = len(dados) // PIX
    return [dados[i * PIX:(i + 1) * PIX] for i in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--porta", required=True, help="ex.: COM5")
    ap.add_argument("--video", required=True)
    ap.add_argument("--fps", type=float, default=10.0)
    ap.add_argument("--baud", type=int, default=115200)  # ignorado pela USB CDC, mantido por compatibilidade
    args = ap.parse_args()

    quadros = frames_do_video(args.video, args.fps)
    print(f"{len(quadros)} frames extraidos de {args.video}")

    with serial.Serial(args.porta, args.baud, timeout=2) as com:
        time.sleep(2.0)   # o Pico reinicia a porta ao abrir
        com.reset_input_buffer()
        com.write(b"\xaa\x55R")
        com.readline()
        intervalo = 1.0 / args.fps
        for quadro in quadros:
            t0 = time.time()
            com.write(b"\xaa\x55F" + quadro)
            linha = com.readline().decode("utf-8", errors="replace").strip()
            if linha:
                print(linha)
            espera = intervalo - (time.time() - t0)
            if espera > 0:
                time.sleep(espera)


if __name__ == "__main__":
    sys.exit(main())
