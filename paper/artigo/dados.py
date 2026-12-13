"""Gera os numeros e as figuras do artigo a partir dos dados brutos do repositorio.

Uso (na raiz do repositorio): python paper/artigo/dados.py
Saidas: paper/artigo/dados.json e paper/artigo/fig_*.pdf
Nada aqui e digitado a mao: cada numero do artigo sai deste script.
"""
import glob
import json
import os
import subprocess

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
AQUI = os.path.dirname(os.path.abspath(__file__))
TESTE = os.path.join(RAIZ, "pico2h", "teste")
PLACAS = [("pico2", "Pico 2 H"), ("nucleo-l476rg", "Nucleo-L476RG"), ("esp32-c6-lcd", "ESP32-C6")]
LIMIAR = 0.5


def sessao_completa(pasta):
    """Quadros da bateria completa (modo 'completo'): a sessao com mais quadros dessa modalidade."""
    melhor = []
    for arq in sorted(glob.glob(os.path.join(pasta, "sessao_*.jsonl"))):
        q = [json.loads(l) for l in open(arq, encoding="utf-8") if '"modo":"completo"' in l]
        if len(q) > len(melhor):
            melhor = q
    return melhor


def pasta_de(placa, variante):
    return os.path.join(RAIZ, "contribuicoes", f"ojaneri-{placa}" + ("-int8" if variante == "int8" else ""))


def referencia_pc(quadros, int8):
    """Mesmo codigo C do firmware, no PC, sobre os mesmos quadros uint8."""
    exe = os.path.join(TESTE, "test_int8.exe" if int8 else "test_host.exe")
    arq = os.path.join(AQUI, "_quadros.bin")
    if int8:
        quadros.astype(np.uint8).tofile(arq)
        r = subprocess.run([exe, arq], check=True, capture_output=True, text=True)
    else:
        (quadros.astype(np.float32) / 255.0).tofile(arq)
        r = subprocess.run([exe, arq, str(len(quadros))], check=True, capture_output=True, text=True)
    return np.array([float(v) for v in r.stdout.split()])


def quadros_dos_videos(sessao):
    """Reconstroi os 360 quadros (96x96 cinza) na mesma ordem da bateria, a partir dos videos de exemplo."""
    import imageio_ffmpeg
    ordem = []
    for linha in sessao:
        if linha["fonte"] not in ordem:
            ordem.append(linha["fonte"])
    blocos = []
    for nome in ordem:
        cru = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i",
                              os.path.join(RAIZ, "videos", nome), "-vf", "scale=96:96", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
        rgb = np.frombuffer(cru, np.uint8).reshape(-1, 96 * 96, 3).astype(np.float64)
        blocos.append(np.floor(rgb @ [0.299, 0.587, 0.114] + 0.5).astype(np.uint8))
    return np.concatenate(blocos), ordem


def resumo_tempos(ms):
    ms = np.asarray(ms, float)
    return {"mediana": float(np.median(ms)), "q25": float(np.percentile(ms, 25)),
            "q75": float(np.percentile(ms, 75)), "p95": float(np.percentile(ms, 95)),
            "min": float(ms.min()), "max": float(ms.max()), "n": int(len(ms))}


def main():
    out = {"placas": {}}
    dados_grafico = {}
    quadros_cache = None
    for placa, rotulo in PLACAS:
        for variante in ("float", "int8"):
            pasta = pasta_de(placa, variante)
            info = json.load(open(os.path.join(pasta, "info.json"), encoding="utf-8"))
            analise = json.load(open(os.path.join(pasta, "analise.json"), encoding="utf-8"))
            sess = sessao_completa(pasta)
            p_placa = np.array([l["p_placa"] for l in sess])
            lat = np.array([l["lat_placa_ms"] for l in sess])
            volta = np.array([l["ida_volta_ms"] for l in sess])
            if quadros_cache is None:
                quadros_cache, ordem = quadros_dos_videos(sess)
            # referencia float no PC: mesmos quadros, mesmo codigo C de referencia
            p_float_pc = referencia_pc(quadros_cache, int8=False)
            p_int8_pc = referencia_pc(quadros_cache, int8=True)
            dados_grafico[(placa, variante)] = (p_float_pc, p_placa)
            chave = f"{rotulo} ({variante})"
            out["placas"][chave] = {
                "chip": info["chip"], "flash_kb": info["flash_kb"], "ram_kb": info["ram_kb"],
                "quadros": len(sess),
                "passou": bool(analise["passou"]),
                "mesma_classe_pc": int(sum((a >= LIMIAR) == (b >= LIMIAR) for a, b in zip(p_placa, p_int8_pc if variante == "int8" else p_float_pc))),
                "dif_max_pc": float(np.max(np.abs(p_placa - (p_int8_pc if variante == "int8" else p_float_pc)))),
                "mesma_classe_float": int(sum((a >= LIMIAR) == (b >= LIMIAR) for a, b in zip(p_placa, p_float_pc))),
                "dif_media_float": float(np.mean(np.abs(p_placa - p_float_pc))),
                "dif_max_float": float(np.max(np.abs(p_placa - p_float_pc))),
                "latencia_ms": resumo_tempos(lat),
                "ida_volta_ms_mediana": float(np.median(volta)),
                "analise": {k: analise["geral"][k] for k in ("com_pessoa", "detectados", "sem_pessoa", "alarmes_falsos")},
                "robustez": analise["robustez_modelo_pc"],
                "protocolo_ok": int(sum(t["ok"] for t in analise["protocolo"])),
                "protocolo_total": len(analise["protocolo"]),
            }
            if variante == "int8" and "int8_x_float" in analise:
                out["placas"][chave]["int8_x_float"] = analise["int8_x_float"]
    # ---- figuras
    fig, eixos = plt.subplots(2, 3, figsize=(7.2, 4.6), sharex=True, sharey=True)
    for j, (placa, rotulo) in enumerate(PLACAS):
        for i, variante in enumerate(("float", "int8")):
            pf, pp = dados_grafico[(placa, variante)]
            ax = eixos[i, j]
            ax.scatter(pf, pp, s=5, alpha=0.6, color="#1f6f54", linewidths=0)
            ax.plot([0, 1], [0, 1], color="#999", lw=0.8)
            ax.axhline(LIMIAR, color="#c8372d", lw=0.5, ls=":")
            ax.axvline(LIMIAR, color="#c8372d", lw=0.5, ls=":")
            ax.set_title(f"{rotulo} ({variante})", fontsize=8)
            if j == 0:
                ax.set_ylabel("probabilidade na placa", fontsize=7)
            if i == 1:
                ax.set_xlabel("probabilidade float (PC)", fontsize=7)
            ax.tick_params(labelsize=6)
    fig.tight_layout()
    fig.savefig(os.path.join(AQUI, "fig_dispersao.pdf"))
    # ---- latencias: barras agrupadas (mediana dos 360 quadros); a variacao e ~0, entao nao usa caixas
    fig, ax = plt.subplots(figsize=(3.5, 2.3))
    x = np.arange(len(PLACAS))
    for k, variante in enumerate(("float", "int8")):
        meds = [out["placas"][f"{rotulo} ({variante})"]["latencia_ms"]["mediana"] for _, rotulo in PLACAS]
        barras = ax.bar(x + (k - 0.5) * 0.38, meds, 0.36, label=variante,
                        color="#c8372d" if variante == "float" else "#1f6f54")
        for b, v in zip(barras, meds):
            ax.text(b.get_x() + b.get_width() / 2, v * 1.08, f"{v:.0f}", ha="center", fontsize=6)
    ax.set_yscale("log"); ax.set_ylim(bottom=30, top=3000)
    ax.set_xticks(x, [r for _, r in PLACAS], fontsize=6)
    ax.set_ylabel("ms por quadro (mediana, log)", fontsize=7)
    ax.tick_params(axis="y", labelsize=6)
    ax.legend(fontsize=6, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(AQUI, "fig_latencia.pdf"))
    # ---- linha do tempo: uma curva por video, Pico 2 H INT8 contra o float no PC (mesmos quadros)
    sess = sessao_completa(pasta_de("pico2", "int8"))
    pf, pp = dados_grafico[("pico2", "int8")]
    ordem = []
    for l in sess:
        if l["fonte"] not in ordem:
            ordem.append(l["fonte"])
    fig, eixos = plt.subplots(4, 1, figsize=(7.2, 5.2), sharex=True, sharey=True)
    for k, (ax, nome) in enumerate(zip(eixos, ordem)):
        idx = [i for i, l in enumerate(sess) if l["fonte"] == nome]
        t = np.arange(len(idx)) / 15.0
        real = np.array([sess[i]["pessoa_real"] for i in idx], bool)
        ax.fill_between(t, 0, 1, where=real, color="#eef4f0", step="mid", lw=0)
        ax.plot(t, pf[idx], color="#555", lw=1.0, label="float (PC)")
        ax.plot(t, pp[idx], color="#1f6f54", lw=1.0, ls="--", label="Pico 2 H, INT8")
        ax.axhline(LIMIAR, color="#c8372d", lw=0.5, ls=":")
        ax.set_ylabel(nome.replace(".webm", "").replace("_", " "), fontsize=6)
        ax.tick_params(labelsize=6)
    eixos[-1].set_xlabel("tempo (s); área clara = pessoa presente", fontsize=7)
    eixos[0].legend(fontsize=6, frameon=False, loc="upper right", ncol=2)
    fig.tight_layout()
    fig.savefig(os.path.join(AQUI, "fig_linha_tempo.pdf"))
    # ---- cenas reais (PIROPO), modelo implantado (sintetico) em float e INT8
    out["piropo"] = piropo()
    with open(os.path.join(AQUI, "dados.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print("dados.json e figuras geradas")


def dados_grafico_lat(placa, variante):
    sess = sessao_completa(pasta_de(placa, variante))
    return [l["lat_placa_ms"] for l in sess]


def piropo():
    """Modelo implantado (treinado so com cenas sinteticas) nas tres sequencias de teste da PIROPO, fora do treino."""
    import tensorflow as tf
    pasta = "D:/PIROPO/conv2B_videos"
    import imageio_ffmpeg
    m = tf.keras.models.load_model(os.path.join(RAIZ, "modelo", "saida", "pessoa_cnn.keras"))
    interp = tf.lite.Interpreter(model_path=os.path.join(RAIZ, "modelo", "saida", "pessoa_cnn_int8.tflite"))
    interp.allocate_tensors()
    e, s = interp.get_input_details()[0], interp.get_output_details()[0]
    res = {}
    total = {"float": [0, 0, 0, 0], "int8": [0, 0, 0, 0]}
    for i in (1, 2, 3):
        nome = f"conv2B_test{i}"
        cru = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", f"{pasta}/{nome}.webm",
                              "-vf", "scale=96:96,format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(cru, np.uint8).reshape(-1, 96, 96, 1).astype(np.float32) / 255
        with open(f"{pasta}/groundTruth_{nome}.csv") as f:
            import csv
            y = np.array([any(c.strip() not in ("0", "") for c in r[1:]) for r in csv.reader(f) if r])
        n = min(len(x), len(y))
        x, y = x[:n], y[:n]
        pf = m.predict(x, verbose=0)[:, 0]
        esc, zp = e["quantization"]
        pi = []
        for q in x:
            xi = np.clip(np.round(q / esc + zp), -128, 127).astype(np.int8)
            interp.set_tensor(e["index"], xi[None])
            interp.invoke()
            pi.append((int(interp.get_tensor(s["index"])[0, 0]) + 128) / 256.0)
        pi = np.array(pi)
        for nome_m, p in (("float", pf), ("int8", pi)):
            d = p >= LIMIAR
            c = [int((d & y).sum()), int((~d & y).sum()), int((d & ~y).sum()), int((~d & ~y).sum())]
            total[nome_m] = [a + b for a, b in zip(total[nome_m], c)]
            res.setdefault(nome_m, {})[nome] = {"quadros": n, "com_pessoa": c[0] + c[1], "vazios": c[2] + c[3],
                                                "detectados": c[0], "falsos_alarmes": c[2]}
    for nome_m in ("float", "int8"):
        vp, fn, fp, vn = total[nome_m]
        res[nome_m]["total"] = {"quadros": vp + fn + fp + vn, "acerto": (vp + vn) / (vp + fn + fp + vn),
                                "deteccao": vp / (vp + fn), "falso_alarme": fp / (fp + vn)}
    return res


if __name__ == "__main__":
    main()
