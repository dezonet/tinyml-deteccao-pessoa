/* Painel "Dados das placas": reproducao animada dos registros de placas reais (contribuicoes/indice.json),
 * comparando com o simulador no mesmo quadro. Nada aqui e medido ao vivo. */
(() => {
  const $ = id => document.getElementById(id);
  const VIDEOS = { "pessoa_atravessa.webm": "Pessoa atravessa", "pessoa_entra_e_sai.webm": "Entra e sai",
                   "pessoa_para.webm": "Pessoa para", "corredor_vazio.webm": "Corredor vazio" };
  const CORES = { "pico2": "#1f9d57", "nucleo-l476rg": "#d9730d", "esp32-c6-lcd": "#8b4fd0" };
  const OUTRAS = ["#c2255c", "#1c7ed6", "#0c8599", "#a0720b"];
  const video = $("demoVideo");
  let placas = [], escolhidas = [], nomeVideo = "pessoa_atravessa.webm", series = [], cartoes = [];
  let videoTocou = false, inicio = 0, laco = 0;

  const br = (v, c) => v.toFixed(c).replace(".", ",");
  const pct = v => br(v * 100, 1) + "%";
  const criar = (tag, classe, texto) => {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto !== undefined) no.textContent = texto;
    return no;
  };
  const celula = (tr, texto) => tr.appendChild(criar("td", "", texto));
  const corDe = p => CORES[p.placa] || OUTRAS[placas.indexOf(p) % OUTRAS.length];
  const real = () => $("demoModo").value === "real";

  // so o modelo; numera apenas quando ha mais de um envio da mesma placa
  function nomePlaca(p) {
    const iguais = placas.filter(q => q.placa === p.placa);
    return iguais.length > 1 ? `${p.placa} #${iguais.indexOf(p) + 1}` : p.placa;
  }

  const quadros = (p, nome) => {
    const chave = Object.keys(p.videos).find(k => k.split("/").pop() === nome);
    return chave ? p.videos[chave] : [];
  };
  const maisProximo = (q, t) => q.reduce((a, b) => Math.abs(b[0] - t) < Math.abs(a[0] - t) ? b : a);

  /* Cada ponto: {quando o resultado aparece, instante do quadro, probabilidade, ms, evento}.
   * No modo "velocidade real" a placa so pega outro quadro quando termina o anterior. */
  function serie(q, coluna, latencia) {
    if (!q.length) return [];
    const pontos = [], fim = q[q.length - 1][0];
    if (latencia) {
      for (let t = 0; t <= fim; t = Math.max(t + latencia, t + 1 / 15)) {
        const r = maisProximo(q, t);
        pontos.push({ quando: t + latencia, t: r[0], p: r[coluna], ms: r[3] });
      }
    } else q.forEach(r => pontos.push({ quando: r[0], t: r[0], p: r[coluna], ms: r[3] }));
    let seguidas = 0, ligado = false;
    pontos.forEach(x => {
      if (x.p >= 0.5) { if (++seguidas >= 3) ligado = true; } else { seguidas = 0; ligado = false; }
      x.evento = ligado;
    });
    return pontos;
  }

  function cartao(nome, cor, foto) {
    const caixa = criar("div");
    caixa.style.cssText = `flex:1 1 170px;max-width:260px;border:2px solid ${cor};border-radius:8px;padding:10px`;
    const topo = criar("div", "", nome);
    topo.style.cssText = "font-weight:700;margin-bottom:6px";
    caixa.appendChild(topo);
    if (foto) {
      const img = criar("img");
      img.alt = "Foto da placa " + nome; img.src = foto;
      img.style.cssText = "width:100%;height:96px;object-fit:cover;border-radius:4px;display:block";
      img.addEventListener("error", () => img.remove());
      caixa.appendChild(img);
    }
    const valor = criar("div"), trilho = criar("div"), barra = criar("div"), led = criar("div"), info = criar("div", "status");
    valor.style.cssText = "font-size:28px;font-weight:700;font-variant-numeric:tabular-nums;margin-top:6px";
    trilho.style.cssText = "height:8px;background:var(--regua);border-radius:4px;overflow:hidden";
    barra.style.cssText = `height:100%;width:0;background:${cor}`;
    trilho.appendChild(barra);
    led.style.cssText = "margin:8px 0 4px;font-weight:600";
    info.style.cssText = "min-height:3em";
    caixa.append(valor, trilho, led, info);
    $("demoCartoes").appendChild(caixa);
    return { valor, barra, led, info };
  }

  function preparar() {
    $("demoCartoes").textContent = "";
    $("demoLegenda").textContent = "";
    series = []; cartoes = [];
    const comDados = escolhidas.filter(p => quadros(p, nomeVideo).length);
    $("demo").hidden = !escolhidas.length;
    if (!comDados.length) {
      $("placaAgora").textContent = escolhidas.length ? "Sem gravação para este vídeo." : "Escolha uma placa.";
      return;
    }
    const sem = escolhidas.length - comDados.length;
    $("placaAgora").textContent = (real()
      ? "Velocidade real: cada placa só atualiza quando termina o cálculo (sem contar a transmissão USB)."
      : "Mesmo quadro: compara a resposta de cada placa com a do simulador para a mesma imagem.") +
      (sem ? ` ${sem} placa(s) sem gravação deste vídeo.` : "");

    const base = comDados.reduce((a, p) => quadros(p, nomeVideo).length > quadros(a, nomeVideo).length ? p : a);
    const incluir = (nome, cor, pontos, extra, foto) => {
      series.push({ nome, cor, pontos, ...extra });
      cartoes.push(cartao(nome, cor, foto));
      const item = criar("span"), marca = criar("i");
      marca.style.cssText = `background:${cor}`;
      item.append(marca, document.createTextNode(nome));
      $("demoLegenda").appendChild(item);
    };
    const tinta = getComputedStyle(document.documentElement).getPropertyValue("--tinta").trim();
    incluir("simulador", tinta, serie(quadros(base, nomeVideo), 1, 0), { simulador: true });
    comDados.forEach(p => incluir(nomePlaca(p), corDe(p),
      serie(quadros(p, nomeVideo), 2, real() ? p.latencia_ms / 1000 : 0), { placa: p }, `../midia/${p.placa}.jpg`));
    if (!laco) laco = requestAnimationFrame(animar);
    desenhar();
  }

  function atual(s, t) {
    let r = null;
    for (const x of s.pontos) { if (x.quando <= t + 1e-3) r = x; else break; }
    return r;
  }

  // relogio: o do video; se ele nao tocar (celular, economia de energia), um relogio proprio
  const duracao = () => video.duration || 6;
  const instante = () => videoTocou ? video.currentTime : ((performance.now() - inicio) / 1000) % duracao();

  function desenhar() {
    const c = $("placaGrafico"), dpr = window.devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    if (!w || !series.length) return;
    c.width = w * dpr; c.height = h * dpr;
    const g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const regua = getComputedStyle(document.documentElement).getPropertyValue("--regua");
    const dur = duracao(), t = instante();
    const X = s => Math.min(s / dur, 1) * (w - 6) + 1, Y = p => 4 + (1 - p) * (h - 8);
    g.fillStyle = regua;
    [0, 0.5, 1].forEach(v => g.fillRect(0, Math.round(Y(v)), w, 1));
    g.fillRect(X(t), 0, 1, h);

    series.forEach((s, k) => {
      const vistos = s.pontos.filter(x => x.quando <= t + 1e-3);
      const degrau = real() && !s.simulador, tracejado = !real() && !s.simulador;
      g.strokeStyle = g.fillStyle = s.cor;
      g.lineWidth = s.simulador ? 6 : 2.5;
      g.globalAlpha = s.simulador ? 0.3 : 1;
      // no mesmo quadro as curvas coincidem: tracos alternados deixam todas visiveis
      g.setLineDash(tracejado ? [6, 6 * Math.max(series.length - 2, 0)] : []);
      g.lineDashOffset = tracejado ? -6 * (k - 1) : 0;
      g.beginPath();
      vistos.forEach((x, i) => {
        if (!i) { g.moveTo(X(x.quando), Y(x.p)); return; }
        if (degrau) g.lineTo(X(x.quando), Y(vistos[i - 1].p));
        g.lineTo(X(x.quando), Y(x.p));
      });
      const ultimo = vistos[vistos.length - 1];
      if (ultimo && degrau) g.lineTo(X(t), Y(ultimo.p));
      g.stroke();
      g.setLineDash([]);
      g.globalAlpha = 1;
      if (ultimo) { g.beginPath(); g.arc(X(degrau ? t : ultimo.quando), Y(ultimo.p), s.simulador ? 6 : 4, 0, 7); g.fill(); }
    });

    series.forEach((s, k) => {
      const el = cartoes[k], x = atual(s, t);
      el.valor.textContent = x ? pct(x.p) : "…";
      el.barra.style.width = x ? (x.p * 100) + "%" : "0";
      el.led.textContent = x && x.evento ? "● LED aceso: pessoa" : "○ LED apagado";
      el.led.style.color = x && x.evento ? "#1f9d57" : "inherit";
      if (s.simulador) el.info.textContent = x ? `referência no PC, quadro de ${br(x.t, 2)} s` : "";
      else if (!x) el.info.textContent = "calculando o primeiro quadro";
      else {
        const sim = maisProximo(quadros(s.placa, nomeVideo), x.t)[1];
        el.info.textContent = `quadro de ${br(x.t, 2)} s · ${br(x.ms, 1)} ms · ` +
          ((sim >= 0.5) === (x.p >= 0.5) ? "mesma classe do simulador" : "classe diferente do simulador");
      }
    });
  }

  function animar() {
    desenhar();
    laco = series.length ? requestAnimationFrame(animar) : 0;
  }

  function tabela() {
    const corpo = $("placasTabela");
    corpo.textContent = "";
    placas.forEach(p => {
      const tr = criar("tr");
      if (escolhidas.includes(p)) tr.style.fontWeight = "700";
      [nomePlaca(p), `${p.chip} · ${br(p.clk_mhz, 0)} MHz`, br(p.latencia_ms, 1) + " ms",
       `${p.mesma_classe} de ${p.casos}`, p.diferenca_maxima.toExponential(1).replace(".", ","),
       p.ram_kb + " KB", p.flash_kb + " KB"].forEach(t => celula(tr, t));
      corpo.appendChild(tr);
    });
  }

  // filmagem da placa real (midia/<placa>.webm), quando existir
  function midia() {
    const caixa = $("placaMidia");
    caixa.textContent = "";
    if (escolhidas.length !== 1 || !/^[A-Za-z0-9_-]+$/.test(escolhidas[0].placa)) return;
    const nome = escolhidas[0].placa;
    const f = criar("figure"), v = criar("video");
    f.style.cssText = "margin:14px 0 0;max-width:420px";
    v.style.cssText = "width:100%;max-height:420px;object-fit:contain;display:block";
    v.src = `../midia/${nome}.webm`; v.muted = v.loop = v.autoplay = v.playsInline = v.controls = true;
    v.addEventListener("error", () => f.remove());
    f.append(v, criar("figcaption", "status", "Filmagem da placa durante um teste (" +
      (nome.startsWith("esp32") ? "a tela mostra o resultado" : "LED verde aceso = pessoa detectada") +
      "). Não está sincronizada com o gráfico."));
    caixa.appendChild(f);
  }

  function tocarVideo(nome) {
    nomeVideo = nome;
    [...$("placaVideos").children].forEach(b => b.setAttribute("aria-pressed", b.dataset.video === nome ? "true" : "false"));
    videoTocou = false; inicio = performance.now();
    video.src = "../videos/" + nome;
    video.play().catch(() => {});
    preparar();
  }

  function escolher() {
    const v = $("placaGravada").value;
    escolhidas = v === "todas" ? placas.slice() : v === "" ? [] : [placas[v]];
    tabela(); midia();
    $("placaVideos").hidden = !escolhidas.length;
    if (escolhidas.length) tocarVideo(nomeVideo); else { video.pause(); preparar(); }
  }

  Object.entries(VIDEOS).forEach(([arquivo, rotulo]) => {
    const b = criar("button", "chip", rotulo);
    b.type = "button"; b.dataset.video = arquivo;
    b.addEventListener("click", () => tocarVideo(arquivo));
    $("placaVideos").appendChild(b);
  });

  fetch("../contribuicoes/indice.json", { cache: "no-store" })
    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(lista => {
      placas = lista;
      const sel = $("placaGravada");
      if (placas.length > 1) sel.add(new Option("todas as placas juntas", "todas"));
      placas.forEach((p, i) => sel.add(new Option(nomePlaca(p), i)));
      sel.addEventListener("change", escolher);
      tabela();
    })
    .catch(() => { $("placaAgora").textContent = "Índice de placas indisponível (abra com servidor.py)."; });

  $("demoModo").addEventListener("change", preparar);
  video.addEventListener("playing", () => { videoTocou = true; });
  video.addEventListener("seeked", desenhar);
  video.addEventListener("timeupdate", desenhar);     // cobre abas em segundo plano
  video.addEventListener("loadedmetadata", desenhar);
  window.addEventListener("resize", desenhar);
})();
