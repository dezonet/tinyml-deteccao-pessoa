"""Bateria completa numa placa ja gravada: testa, analisa, registra e empacota.

Uso: python testar_tudo.py --apelido ana --chip ESP32-C6 --flash 208 --ram 98 [--porta COM8]
     --flash e --ram em KB, medidos pelo compilador (nao estimados).

Faz, nesta ordem: paridade de 40 casos, testes do protocolo, todos os quadros dos videos
de exemplo, robustez do modelo (no PC), relatorio e pacote em contribuicoes/<apelido>-<placa>/.
Os logs aparecem no painel "Dados das placas" do simulador. Feche o navegador/serial antes.
"""
import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import time

import imageio_ffmpeg
import numpy as np
import serial
from serial.tools import list_ports

RAIZ = os.path.dirname(os.path.abspath(__file__))
TESTE = os.path.join(RAIZ, "pico2h", "teste")
VIDS = {0x2E8A, 0x303A, 0x10C4, 0x1A86, 0x0403, 0x2341, 0x0483, 0x239A}
CAB = b"\xaa\x55"
N, FPS, LIMIAR, CONFIRMA = 96, 15, 0.5, 3
# nos videos sinteticos a posicao e conhecida (videos/gerar_videos.py): ha pessoa
# quando o centro da silhueta esta dentro da imagem
VERDADE = {
    "corredor_vazio.webm": lambda i: False,
    "pessoa_atravessa.webm": lambda i: 0 <= -40 + 720 * i / 90 <= 640,
    "pessoa_para.webm": lambda i: -40 + 360 * i / 36 >= 0,
    "pessoa_entra_e_sai.webm": lambda i: i < 45,
}

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--apelido", required=True)
ap.add_argument("--chip", required=True)
ap.add_argument("--flash", required=True, type=int)
ap.add_argument("--ram", required=True, type=int)
ap.add_argument("--porta")
a = ap.parse_args()
porta = a.porta or next((p.device for p in list_ports.comports() if p.vid in VIDS), None)
if not porta:
    sys.exit("Placa nao encontrada. Grave o firmware ou informe --porta.")


def etapa(nome):
    print(f"\n== {nome}", flush=True)


etapa("1/5 paridade placa x PC (40 casos)")
subprocess.run([sys.executable, os.path.join(TESTE, "teste_placa.py"), porta], check=True)
exe = os.path.join(TESTE, "test_host.exe")


def referencia(quadros, int8=None):
    """Probabilidade do C de referencia no PC para quadros uint8 (n, 9216)."""
    if INT8 if int8 is None else int8:
        caminho = os.path.join(TESTE, "casos.bin")
        quadros.astype(np.uint8).tofile(caminho)
        r = subprocess.run([os.path.join(TESTE, "test_int8.exe"), caminho], check=True, capture_output=True, text=True)
        return [float(v) for v in r.stdout.split()]
    caminho = os.path.join(TESTE, "casos.bin")
    (quadros.astype(np.float32) / 255.0).tofile(caminho)
    r = subprocess.run([exe, caminho, str(len(quadros))], check=True, capture_output=True, text=True)
    return [float(v) for v in r.stdout.split()]


def linha(com, limite=20):
    fim = time.time() + limite
    while time.time() < fim:
        t = com.readline().decode("utf-8", "replace").strip()
        if t.startswith("{"):
            try:
                return json.loads(t)
            except ValueError:
                continue
    return None


def pedir(com, dados):
    com.write(dados)
    r = linha(com)
    if r is None:
        sys.exit("a placa nao respondeu")
    return r


def enviar(com, quadro):
    r = pedir(com, CAB + b"F" + quadro.tobytes())
    if r.get("soma") != int(quadro.sum()):
        sys.exit(f"quadro corrompido: {r}")
    return r


rng = np.random.default_rng(7)
protocolo = []
with serial.Serial(porta, 115200, timeout=2) as com:
    time.sleep(2.0)
    com.reset_input_buffer()
    ident = pedir(com, CAB + b"I")
    placa = "".join(c for c in str(ident.get("placa", "")) if c.isalnum() or c in "-_") or "desconhecida"
    VARIANTE = "int8" if ident.get("variante") == "int8" else "float"
    INT8 = VARIANTE == "int8"
    TOL = 1e-6 if INT8 else 1e-3

    etapa("2/5 protocolo e casos extremos")

    def anotar(nome, ok, detalhe=""):
        protocolo.append({"teste": nome, "ok": bool(ok), "detalhe": detalhe})
        print(("ok    " if ok else "FALHA ") + nome + (f" ({detalhe})" if detalhe else ""))

    pedir(com, CAB + b"R")
    com.write(CAB + b"F" + bytes(100))              # quadro cortado
    r = linha(com, 5)
    anotar("quadro incompleto e avisado", r and r.get("erro"), json.dumps(r))
    time.sleep(0.6)
    com.reset_input_buffer()
    anotar("volta a responder depois do erro", pedir(com, CAB + b"I").get("id") == "pessoa_cnn")
    anotar("ignora lixo antes do cabecalho", pedir(com, b"xyz\x00\xaa\x01" + CAB + b"I").get("id") == "pessoa_cnn")

    extremos = np.stack([np.zeros(N * N, np.uint8), np.full(N * N, 255, np.uint8),
                         rng.integers(0, 256, N * N, dtype=np.uint8)])
    pedir(com, CAB + b"R")
    for nome, q, ref in zip(("imagem preta", "imagem branca", "ruido puro"), extremos, referencia(extremos)):
        p = enviar(com, q)["p"]
        anotar(nome + ": igual ao PC", abs(p - ref) <= TOL, f"placa {p:.6f} PC {ref:.6f}")

    casos = json.load(open(os.path.join(RAIZ, "simulador", "casos_teste.json")))
    x = np.clip(np.round(np.array([c["x"] for c in casos]) * 255), 0, 255).astype(np.uint8)
    refs = referencia(x)
    alto, baixo = x[int(np.argmax(refs))], x[int(np.argmin(refs))]
    pedir(com, CAB + b"R")
    ev = [enviar(com, q)["evento"] for q in (alto, alto, alto, baixo)]
    anotar("evento liga no 3o quadro e desliga no 1o sem pessoa", ev == [0, 0, 1, 0], str(ev))

    etapa("3/5 videos de exemplo, quadro a quadro")
    agora = dt.datetime.now(dt.timezone.utc)
    hora = lambda: dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    os.makedirs(os.path.join(RAIZ, "logs"), exist_ok=True)
    log = os.path.join(RAIZ, "logs", agora.strftime("sessao_%Y-%m-%dT%H-%M-%S-000Z.jsonl"))
    videos, todos = {}, {}
    with open(log, "w", encoding="utf-8") as saida:
        for nome in VERDADE:
            cru = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i",
                                  os.path.join(RAIZ, "videos", nome), "-vf", f"scale={N}:{N}",
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                 check=True, capture_output=True).stdout
            rgb = np.frombuffer(cru, np.uint8).reshape(-1, N * N, 3).astype(np.float64)
            q = np.floor(rgb @ [0.299, 0.587, 0.114] + 0.5).astype(np.uint8)
            todos[nome] = q
            ref = referencia(q)
            pedir(com, CAB + b"R")
            seguidas, linhas = 0, []
            for i, quadro in enumerate(q):
                t0 = time.perf_counter()
                r = enviar(com, quadro)
                volta = (time.perf_counter() - t0) * 1000
                seguidas = seguidas + 1 if ref[i] >= LIMIAR else 0
                e = {"hora": hora(), "tipo": "quadro", "fonte": nome, "t": round(i / FPS, 3),
                     "p_sim": round(ref[i], 6), "evento_sim": int(seguidas >= CONFIRMA),
                     "placa": placa, "p_placa": r["p"], "lat_placa_ms": r["lat_us"] / 1000,
                     "evento_placa": r["evento"], "passagem": 1, "modo": "completo",
                     "ida_volta_ms": round(volta, 1), "pessoa_real": int(VERDADE[nome](i))}
                if INT8:
                    e["variante"] = "int8"
                saida.write(json.dumps(e, separators=(",", ":")) + "\n")
                saida.flush()
                linhas.append(e)
                print(f"\r{nome}: {i + 1}/{len(q)}", end="", flush=True)
            print()
            videos[nome] = linhas

etapa("4/5 analise")


def resumo(ls):
    lat = np.array([e["lat_placa_ms"] for e in ls])
    volta = np.array([e["ida_volta_ms"] for e in ls])
    dif = max(abs(e["p_sim"] - e["p_placa"]) for e in ls)
    vp = lambda e: e["p_placa"] >= LIMIAR
    cheios = [e for e in ls if e["pessoa_real"]]
    vazios = [e for e in ls if not e["pessoa_real"]]
    primeiro = lambda chave: next((e["t"] for e in ls if e[chave]), None)
    return {"quadros": len(ls),
            "mesma_classe": sum((e["p_sim"] >= LIMIAR) == vp(e) for e in ls),
            "diferenca_maxima": float(dif),
            "latencia_ms": {"mediana": float(np.median(lat)), "min": float(lat.min()),
                            "p95": float(np.percentile(lat, 95)), "max": float(lat.max())},
            "ida_volta_ms_mediana": float(np.median(volta)),
            "com_pessoa": len(cheios), "detectados": sum(map(vp, cheios)),
            "sem_pessoa": len(vazios), "alarmes_falsos": sum(map(vp, vazios)),
            "primeiro_evento_placa_s": primeiro("evento_placa"),
            "primeiro_evento_pc_s": primeiro("evento_sim")}


por_video = {nome: resumo(ls) for nome, ls in videos.items()}
geral = resumo([e for ls in videos.values() for e in ls])

# robustez do modelo: a placa ja se mostrou igual ao PC, entao calcula no PC
q = np.concatenate(list(todos.values()))
base = np.array(referencia(q)) >= LIMIAR
ruido = lambda s: np.clip(q + rng.normal(0, s, q.shape), 0, 255).astype(np.uint8)
variacoes = {"escuro (50% do brilho)": (q * 0.5).astype(np.uint8),
             "claro (+60 niveis)": np.clip(q.astype(int) + 60, 0, 255).astype(np.uint8),
             "ruido sigma 10": ruido(10), "ruido sigma 25": ruido(25),
             "espelhado": q.reshape(-1, N, N)[:, :, ::-1].reshape(len(q), -1)}
robustez = {nome: float(np.mean((np.array(referencia(v)) >= LIMIAR) == base)) for nome, v in variacoes.items()}

passou = all(t["ok"] for t in protocolo) and geral["mesma_classe"] == geral["quadros"] and geral["diferenca_maxima"] <= TOL

etapa("5/5 relatorio e pacote")
subprocess.run([sys.executable, os.path.join(RAIZ, "empacotar_dados.py"), a.apelido, placa, a.chip,
                VARIANTE, str(a.flash), str(a.ram)], check=True)
destino = os.path.join(RAIZ, "contribuicoes", f"{a.apelido}-{placa}" + ("-int8" if INT8 else ""))
analise = {"identificacao": ident, "passou": passou, "log": os.path.basename(log), "protocolo": protocolo,
           "videos": por_video, "geral": geral, "robustez_modelo_pc": robustez}
if INT8:          # quanto a quantizacao muda as respostas em relacao ao modelo float (sem criterio)
    flut, quant = np.array(referencia(q, False)), np.array(referencia(q, True))
    real = np.array([e["pessoa_real"] for ls in videos.values() for e in ls], bool)
    analise["int8_x_float"] = {
        "quadros": len(q), "mesma_classe": int(((flut >= LIMIAR) == (quant >= LIMIAR)).sum()),
        "diferenca_maxima": float(np.abs(flut - quant).max()), "diferenca_media": float(np.abs(flut - quant).mean()),
        "acerto_float": float(((flut >= LIMIAR) == real).mean()), "acerto_int8": float(((quant >= LIMIAR) == real).mean())}
with open(os.path.join(destino, "analise.json"), "w", encoding="utf-8") as f:
    json.dump(analise, f, indent=2)

pct = lambda n, d: f"{100 * n / d:.1f}%" if d else "-"
seg = lambda v: "nunca" if v is None else f"{v:.2f} s"
m = [f"# Análise da placa {placa} ({a.chip}), modelo {VARIANTE}", "",
     f"Resultado: **{'PASSOU' if passou else 'FALHOU'}**. Flash {a.flash} KB, RAM {a.ram} KB.", "",
     "## Protocolo e casos extremos", ""]
m += [f"- {'ok' if t['ok'] else '**FALHA**'}: {t['teste']}" for t in protocolo]
m += ["", "## Vídeos (todos os quadros, 15 por segundo)", "",
      "| Vídeo | Quadros | Mesma classe que o PC | Maior diferença | Inferência (mediana) | Pessoa detectada | Alarme falso | 1º evento placa / PC |",
      "|---|---|---|---|---|---|---|---|"]
for nome, r in list(por_video.items()) + [("**Total**", geral)]:
    ev = "-" if nome == "**Total**" else f"{seg(r['primeiro_evento_placa_s'])} / {seg(r['primeiro_evento_pc_s'])}"
    m.append(f"| {nome} | {r['quadros']} | {r['mesma_classe']} | {r['diferenca_maxima']:.1e} | "
             f"{r['latencia_ms']['mediana']:.1f} ms | {pct(r['detectados'], r['com_pessoa'])} | "
             f"{pct(r['alarmes_falsos'], r['sem_pessoa'])} | {ev} |")
lat = geral["latencia_ms"]["mediana"]
m += ["", f"Só a inferência permite {1000 / lat:.1f} quadros por segundo nesta placa; "
      f"com a transferência pela serial foram {1000 / geral['ida_volta_ms_mediana']:.1f}.", "",
      "## Robustez do modelo (calculada no PC)", "",
      "Fração dos quadros que mantêm a classe depois da alteração:", ""]
m += [f"- {nome}: {100 * v:.1f}%" for nome, v in robustez.items()]
if INT8:
    c = analise["int8_x_float"]
    m += ["", "## INT8 comparado com float (no PC, mesmos quadros)", "",
          f"- mesma classe: {c['mesma_classe']} de {c['quadros']}",
          f"- diferença de probabilidade: média {c['diferenca_media']:.3f}, máxima {c['diferenca_maxima']:.3f}",
          f"- acerto nos vídeos sintéticos: float {100 * c['acerto_float']:.1f}%, INT8 {100 * c['acerto_int8']:.1f}%"]
m += ["", "Os vídeos são sintéticos, como o treino: os acertos acima não valem para câmera real.", ""]
texto = "\n".join(m)
with open(os.path.join(destino, "relatorio.md"), "w", encoding="utf-8") as f:
    f.write(texto)
print("\n" + texto)
print("Relatorio:", os.path.join(destino, "relatorio.md"))
if not passou:
    sys.exit("FALHA em algum teste: veja o relatorio; nao afrouxe o criterio.")
