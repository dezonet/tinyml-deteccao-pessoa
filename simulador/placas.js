/* Painel "Dados das placas": resultados gravados de placas reais (contribuicoes/indice.json),
 * acompanhando o video. Nada aqui e medido ao vivo. */
(() => {
  const $ = id => document.getElementById(id);
  const video = $("video");
  let placas = [], atual = null;

  const br = (v, c) => v.toFixed(c).replace(".", ",");
  const nomeVideo = () => decodeURIComponent((video.currentSrc || video.src).split("/").pop());
  const quadrosDoVideo = p => {
    const chave = Object.keys(p.videos).find(k => k.split("/").pop() === nomeVideo());
    return chave ? p.videos[chave] : [];
  };
  const celula = (tr, texto) => { const td = document.createElement("td"); td.textContent = texto; tr.appendChild(td); };

  function tabela() {
    const corpo = $("placasTabela");
    corpo.textContent = "";
    placas.forEach(p => {
      const tr = document.createElement("tr");
      if (p === atual) tr.style.fontWeight = "700";
      [nomePlaca(p), `${p.chip} · ${br(p.clk_mhz, 0)} MHz`, br(p.latencia_ms, 1) + " ms",
       `${p.mesma_classe} de ${p.casos}`, p.diferenca_maxima.toExponential(1).replace(".", ","),
       p.ram_kb + " KB", p.flash_kb + " KB"].forEach(t => celula(tr, t));
      corpo.appendChild(tr);
    });
  }

  function videos() {
    const caixa = $("placaVideos");
    caixa.textContent = "";
    if (!atual) return;
    Object.entries(atual.videos).forEach(([nome, q]) => {
      const botao = [...document.querySelectorAll("#fontes .chip")].find(b => b.dataset.arquivo.split("/").pop() === nome);
      if (!botao || botao.hidden) return;
      const b = document.createElement("button");
      b.className = "chip"; b.type = "button"; b.textContent = `${botao.textContent} (${q.length} quadros)`;
      b.setAttribute("aria-pressed", nome === nomeVideo() ? "true" : "false");
      b.addEventListener("click", () => botao.click());
      caixa.appendChild(b);
    });
  }

  // foto e filmagem da placa real (midia/<placa>.jpg e .webm), quando existirem
  function midia() {
    const caixa = $("placaMidia");
    caixa.textContent = "";
    if (!atual || !/^[A-Za-z0-9_-]+$/.test(atual.placa)) return;
    const figura = (no, legenda) => {
      const f = document.createElement("figure"), c = document.createElement("figcaption");
      f.style.cssText = "margin:14px 0 0;flex:1 1 260px;max-width:420px";
      no.style.cssText = "width:100%;max-height:420px;object-fit:contain;display:block";
      c.className = "status"; c.textContent = legenda;
      no.addEventListener("error", () => f.remove());
      f.append(no, c); caixa.appendChild(f);
    };
    const foto = new Image();
    foto.alt = "Foto da placa " + atual.placa; foto.src = `../midia/${atual.placa}.jpg`;
    figura(foto, "A placa usada no teste.");
    const v = document.createElement("video");
    v.src = `../midia/${atual.placa}.webm`; v.muted = v.loop = v.autoplay = v.playsInline = v.controls = true;
    figura(v, "Filmagem da placa durante um teste (" + (atual.placa.startsWith("esp32") ? "a tela mostra o resultado" : "LED verde aceso = pessoa detectada") + "). Não está sincronizada com o gráfico.");
  }

  // so o modelo; numera apenas quando ha mais de um envio da mesma placa
  function nomePlaca(p) {
    const iguais = placas.filter(q => q.placa === p.placa);
    return iguais.length > 1 ? `${p.placa} #${iguais.indexOf(p) + 1}` : p.placa;
  }

  function desenhar() {
    const c = $("placaGrafico"), dpr = window.devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    if (!w) return;
    c.width = w * dpr; c.height = h * dpr;
    const g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const cor = v => getComputedStyle(document.documentElement).getPropertyValue(v);
    g.fillStyle = cor("--regua");
    [0, 0.5, 1].forEach(v => g.fillRect(0, Math.round(2 + (1 - v) * (h - 4)), w, 1));
    const agora = $("placaAgora");
    if (!atual) { agora.textContent = "Escolha uma placa."; return; }
    const q = quadrosDoVideo(atual), dur = video.duration || Math.max(1, ...q.map(r => r[0]));
    if (!q.length) { agora.textContent = "Esta placa não tem gravação para este vídeo."; return; }
    [[1, "--tinta", 4], [2, "--alerta", 1.5]].forEach(([i, tom, larg]) => {
      g.strokeStyle = cor(tom); g.lineWidth = larg; g.globalAlpha = larg > 2 ? 0.45 : 1;
      g.beginPath();
      q.forEach((r, k) => {
        const x = (r[0] / dur) * w, y = 2 + (1 - r[i]) * (h - 4);
        k ? g.lineTo(x, y) : g.moveTo(x, y);
      });
      g.stroke();
    });
    g.globalAlpha = 1;
    const t = video.currentTime || 0;
    g.fillStyle = cor("--tinta");
    g.fillRect(Math.min((t / dur) * w, w - 1), 0, 2, h);
    const r = q.reduce((a, b) => Math.abs(b[0] - t) < Math.abs(a[0] - t) ? b : a);
    agora.textContent = `Gravado em ${br(r[0], 2)} s: simulador ${br(r[1] * 100, 2)}% · placa ${br(r[2] * 100, 2)}% · ` +
      `${br(r[3], 1)} ms · ${(r[1] >= 0.5) === (r[2] >= 0.5) ? "mesma classe" : "classes diferentes"}`;
  }

  function escolher() {
    atual = placas[$("placaGravada").value] || null;
    if (atual && !quadrosDoVideo(atual).length) {       // troca para o video com mais quadros
      const melhor = Object.entries(atual.videos).sort((a, b) => b[1].length - a[1].length)[0];
      const botao = melhor && [...document.querySelectorAll("#fontes .chip")]
        .find(b => !b.hidden && b.dataset.arquivo.split("/").pop() === melhor[0]);
      if (botao) botao.click();
    }
    tabela(); videos(); midia(); desenhar();
  }

  fetch("../contribuicoes/indice.json", { cache: "no-store" })
    .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(lista => {
      placas = lista;
      placas.forEach((p, i) => $("placaGravada").add(new Option(nomePlaca(p), i)));
      $("placaGravada").addEventListener("change", escolher);
      tabela(); desenhar();
    })
    .catch(() => { $("placaAgora").textContent = "Índice de placas indisponível (abra com servidor.py)."; });

  video.addEventListener("loadedmetadata", () => { videos(); desenhar(); });
  video.addEventListener("timeupdate", desenhar);
  video.addEventListener("seeked", desenhar);
  setInterval(() => { if (!video.paused) desenhar(); }, 200);
  window.addEventListener("resize", desenhar);
})();
