/* Separador de canais — lógica da tela.
   O Python (window.pywebview.api) abre/salva e separa; esta tela mostra a original,
   empilha as camadas dos canais visíveis na ordem de impressão e cuida do zoom. */
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const OLHO = '<svg viewBox="0 0 24 24"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  const OLHO_FECHADO = '<svg viewBox="0 0 24 24"><path d="M3 3l18 18"/><path d="M10.6 5.1A10.6 10.6 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.2 4.1M6.6 6.6C3.9 8.4 2 12 2 12s3.6 7 10 7c1.7 0 3.2-.5 4.5-1.2"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';

  const estado = {
    versao: 0,
    info: null,
    previa: [0, 0],
    canais: [],
    camadas: new Map(),
    ocupado: false,
    tons: [],
    tomSelecionado: null,
    vista: { escala: 1, x: 0, y: 0, ajustada: true },
  };

  const api = () => (window.pywebview && window.pywebview.api) || null;

  // ------------------------------------------------------------------ formatação
  const num = (v, casas = 0) => v.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
  function tamanhoArquivo(bytes) {
    if (bytes >= 1048576) return `${num(bytes / 1048576, 1)} MB`;
    return `${num(Math.max(1, Math.round(bytes / 1024)))} KB`;
  }

  // ------------------------------------------------------------------ topo dos cards: espectro em retícula
  // Pontos de meio-tom (como nos quadrinhos) em grade a 60°, com a cor seguindo o espectro
  // visível da esquerda para a direita (vermelho → violeta) e o tamanho crescendo para baixo.
  function desenharReticulado() {
    const dpr = window.devicePixelRatio || 1;
    document.querySelectorAll(".reticulado").forEach((tela) => {
      const w = tela.clientWidth, h = tela.clientHeight;
      if (!w || !h) return;
      tela.width = Math.round(w * dpr);
      tela.height = Math.round(h * dpr);
      const c = tela.getContext("2d");
      c.setTransform(dpr, 0, 0, dpr, 0, 0);
      c.clearRect(0, 0, w, h);
      const base = c.createLinearGradient(0, 0, w, 0);
      for (let k = 0; k <= 6; k++) base.addColorStop(k / 6, `hsla(${k * 45}, 70%, 55%, 0.10)`);
      c.fillStyle = base;
      c.fillRect(0, 0, w, h);
      const passo = 7, raioMax = passo * 0.4;
      for (let linha = 0, y = 2; y < h + passo; linha++, y += passo * 0.866) {
        for (let x = linha % 2 ? passo / 2 : 0; x < w + passo; x += passo) {
          const t = Math.min(1, Math.max(0, x / w));
          const onda = 0.8 + 0.2 * Math.sin(t * Math.PI * 2);
          const raio = raioMax * Math.min(1, (0.15 + 0.85 * (y / h)) * onda);
          if (raio < 0.4) continue;
          c.fillStyle = `hsla(${Math.round(t * 270)}, 70%, 60%, 0.36)`;
          c.beginPath();
          c.arc(x, y, raio, 0, Math.PI * 2);
          c.fill();
        }
      }
    });
  }
  let quadroReticulado = 0;
  window.addEventListener("resize", () => {
    cancelAnimationFrame(quadroReticulado);
    quadroReticulado = requestAnimationFrame(desenharReticulado);
  });
  desenharReticulado();

  // ------------------------------------------------------------------ status
  function status(msg) { $("status-msg").textContent = msg; }
  function ocupado(sim, texto) {
    estado.ocupado = sim;
    $("status-carga").hidden = !sim;
    if (texto) $("status-carga-txt").textContent = texto;
    atualizarMenu();
  }
  function mostrarInfo(info) {
    const chips = [`${num(info.largura)} × ${num(info.altura)} px`];
    chips.push(info.dpi ? `${num(info.dpi)} dpi` : "sem dpi");
    if (info.cm) chips.push(`${num(info.cm[0], 1)} × ${num(info.cm[1], 1)} cm`);
    chips.push(tamanhoArquivo(info.bytes));
    $("status-info").innerHTML = chips.map((c) => `<span class="chip">${c}</span>`).join("");
    $("topo-original").textContent = `${num(info.largura)} × ${num(info.altura)} px`;
  }
  function avisar(titulo, texto, detalhes) {
    $("aviso-titulo").textContent = titulo;
    $("aviso-texto").textContent = texto;
    $("aviso-detalhes").textContent = detalhes || "";
    $("aviso-detalhes").parentElement.hidden = !detalhes;
    $("aviso").hidden = false;
  }
  $("aviso-fechar").addEventListener("click", () => { $("aviso").hidden = true; });

  // ------------------------------------------------------------------ menu Arquivo
  const botaoMenu = $("menu-arquivo"), listaMenu = $("menu-arquivo-lista");
  function abrirMenu(abrir) { listaMenu.hidden = !abrir; botaoMenu.setAttribute("aria-expanded", String(abrir)); }
  botaoMenu.addEventListener("click", (e) => { e.stopPropagation(); abrirMenu(listaMenu.hidden); });
  document.addEventListener("click", () => abrirMenu(false));
  function atualizarMenu() {
    $("item-salvar").disabled = estado.ocupado || !estado.canais.length;
    $("gerar-composicao").disabled = estado.ocupado || !estado.info;
    $("limpar-trabalho").disabled = !estado.info;
    document.querySelectorAll('[data-acao="abrir"]').forEach((el) => { el.disabled = estado.ocupado; });
    atualizarTons();
    document.querySelectorAll(".canal").forEach((li) => {
      li.draggable = !estado.ocupado && li.dataset.key !== "camiseta_preta";
      li.querySelectorAll("button").forEach((b) => { b.disabled = estado.ocupado; });
    });
  }
  $("gerar-composicao").addEventListener("click", gerar);
  $("limpar-trabalho").addEventListener("click", limpar);
  $("gerar-tom").addEventListener("click", gerarTom);
  document.querySelectorAll("[data-acao]").forEach((el) =>
    el.addEventListener("click", (e) => {
      e.stopPropagation();
      abrirMenu(false);
      if (el.dataset.acao === "abrir") abrir();
      if (el.dataset.acao === "salvar") salvar();
    })
  );
  document.addEventListener("keydown", (e) => {
    if (!e.ctrlKey) return;
    const tecla = e.key.toLowerCase();
    if (tecla === "o") { e.preventDefault(); abrir(); }
    if (tecla === "s") { e.preventDefault(); salvar(); }
    if (tecla === "0") { e.preventDefault(); enquadrar(); }
  });
  document.addEventListener("contextmenu", (e) => e.preventDefault());

  // ------------------------------------------------------------------ abrir / salvar
  async function abrir() {
    const ponte = api();
    if (!ponte || estado.ocupado) return;
    const versaoInicial = estado.versao;
    ocupado(true, "Abrindo arte…");
    try {
      const resposta = await ponte.abrir();
      if (resposta && resposta.ok) await app.arteAberta(resposta);
      else if (estado.versao === versaoInicial && resposta && resposta.mensagem) avisar("Abrir arte", resposta.mensagem);
    } catch (erro) {
      if (estado.versao === versaoInicial) avisar("Abrir arte", "Não foi possível abrir a imagem.", String(erro));
    } finally {
      if (estado.versao === versaoInicial) ocupado(false);
    }
  }
  async function gerar() {
    const ponte = api();
    if (!ponte || estado.ocupado || !estado.info) return;
    const versao = estado.versao;
    estado.canais = []; estado.camadas.clear();
    montarCanais();
    ctx.clearRect(0, 0, tela.width, tela.height);
    $("contagem").textContent = "—";
    $("topo-gerada").textContent = "gerando…";
    $("aguarda-geracao").hidden = true;
    window.carregamentoSilk.iniciar();
    ocupado(true, "Gerando composição…");
    status(`Gerando composição de ${estado.info.nome}…`);
    try {
      const resposta = await ponte.gerar();
      if (versao !== estado.versao) return;
      if (!resposta || !resposta.ok) throw new Error(resposta?.mensagem || "Não foi possível iniciar a geração.");
    } catch (erro) {
      if (versao !== estado.versao) return;
      window.carregamentoSilk.parar();
      ocupado(false);
      $("aguarda-geracao").hidden = false;
      status("Não foi possível gerar a composição.");
      avisar("Gerar composição", String(erro));
    }
  }
  async function limpar() {
    const ponte = api();
    if (!ponte || !estado.info) return;
    try {
      const resposta = await ponte.limpar();
      if (!resposta || !resposta.ok) throw new Error(resposta?.mensagem || "Não foi possível limpar o trabalho.");
      app.trabalhoLimpo(resposta);
    } catch (erro) {
      avisar("Limpar", "Não foi possível limpar o trabalho.", String(erro));
    }
  }
  async function salvar() {
    const ponte = api();
    if (!ponte || estado.ocupado || !estado.canais.length) return;
    const resposta = await ponte.salvar();
    if (resposta && resposta.ok) { ocupado(true, "Salvando PSD…"); status(`Salvando ${resposta.arquivo}…`); }
    else if (resposta && resposta.mensagem) avisar("Salvar PSD", resposta.mensagem);
  }

  // ------------------------------------------------------------------ tons individuais
  function montarTons(tons) {
    estado.tons = tons;
    const lista = $("tons-individuais");
    lista.innerHTML = "";
    const grupos = new Map();
    for (const tom of tons) {
      if (!grupos.has(tom.grupo)) {
        const grupo = document.createElement("section");
        grupo.className = "tons-grupo";
        const titulo = document.createElement("h3");
        titulo.textContent = tom.grupo;
        grupo.appendChild(titulo);
        lista.appendChild(grupo);
        grupos.set(tom.grupo, grupo);
      }
      const botao = document.createElement("button");
      botao.type = "button"; botao.className = "tom";
      botao.dataset.codigo = tom.codigo;
      botao.innerHTML = '<span class="tom-amostra" aria-hidden="true"></span><span class="tom-descricao"><span class="tom-nome"></span><span class="tom-codigo"></span></span>';
      botao.querySelector(".tom-amostra").style.backgroundColor = tom.cor;
      botao.querySelector(".tom-nome").textContent = tom.nome;
      botao.addEventListener("click", () => { estado.tomSelecionado = tom.codigo; atualizarTons(); });
      grupos.get(tom.grupo).appendChild(botao);
    }
    atualizarTons();
  }
  function atualizarTons() {
    const gerados = new Set(estado.canais.map((c) => c.key));
    const selecionado = estado.tons.find((t) => t.codigo === estado.tomSelecionado);
    for (const botao of $("tons-individuais").querySelectorAll(".tom")) {
      const tom = estado.tons.find((t) => t.codigo === botao.dataset.codigo);
      const gerado = gerados.has(tom.key);
      botao.disabled = estado.ocupado || gerado;
      botao.setAttribute("aria-pressed", String(tom.codigo === estado.tomSelecionado));
      botao.querySelector(".tom-codigo").textContent = `${tom.codigo}${gerado ? " · adicionado" : ""}`;
    }
    $("gerar-tom").disabled = estado.ocupado || !estado.canais.length || !selecionado || gerados.has(selecionado.key);
    $("tom-selecionado").textContent = selecionado ? `${selecionado.codigo}${gerados.has(selecionado.key) ? " já adicionado." : " selecionado."}` : "Selecione um tom.";
  }
  async function gerarTom() {
    const ponte = api();
    const tom = estado.tons.find((t) => t.codigo === estado.tomSelecionado);
    if (!ponte || estado.ocupado || !estado.canais.length || !tom || estado.canais.some((c) => c.key === tom.key)) return;
    const versao = estado.versao;
    ocupado(true, `Gerando ${tom.codigo}…`);
    status(`Separando ${tom.nome} · ${tom.codigo}…`);
    try {
      const resposta = await ponte.gerar_individual(tom.codigo, versao);
      if (versao !== estado.versao) return;
      if (!resposta || !resposta.ok) throw new Error(resposta?.mensagem || "Não foi possível iniciar a separação do tom.");
    } catch (erro) {
      if (versao !== estado.versao) return;
      ocupado(false);
      status("O tom não foi acrescentado.");
      avisar("Gerar tom", String(erro));
    }
  }

  // ------------------------------------------------------------------ imagens
  const visores = [$("visor-original"), $("visor-gerada")];
  const palcos = visores.map((v) => v.querySelector(".palco"));
  const tela = $("tela-gerada");
  const ctx = tela.getContext("2d");

  function carregarImagem(url) {
    return new Promise((ok, erro) => {
      const img = new Image();
      img.onload = () => ok(img);
      img.onerror = () => erro(new Error(`Não foi possível carregar ${url}`));
      img.src = url;
    });
  }

  // xadrez de transparência (aparece onde nenhum canal visível cobre)
  const xadrez = (() => {
    const t = document.createElement("canvas");
    t.width = t.height = 24;
    const c = t.getContext("2d");
    c.fillStyle = "#ffffff"; c.fillRect(0, 0, 24, 24);
    c.fillStyle = "#cfcfcf"; c.fillRect(0, 0, 12, 12); c.fillRect(12, 12, 12, 12);
    return ctx.createPattern(t, "repeat");
  })();

  function comporGerada() {
    const [w, h] = estado.previa;
    if (!w) return;
    ctx.fillStyle = xadrez;
    ctx.fillRect(0, 0, w, h);
    let visiveis = 0;
    for (const canal of estado.canais) {
      if (!canal.visivel) continue;
      visiveis += 1;
      if (!canal.camada) { ctx.fillStyle = canal.cor; ctx.fillRect(0, 0, w, h); continue; }
      const img = estado.camadas.get(canal.key);
      if (img) ctx.drawImage(img, 0, 0, w, h);
    }
    $("topo-gerada").textContent = `${visiveis} de ${estado.canais.length} canais`;
    $("contagem").textContent = `${visiveis} de ${estado.canais.length} visíveis`;
  }

  // ------------------------------------------------------------------ zoom e arrasto (os dois visores juntos)
  function aplicarVista() {
    const { escala, x, y } = estado.vista;
    palcos.forEach((p) => { p.style.transform = `translate(${x}px, ${y}px) scale(${escala})`; });
    $("base-gerada").textContent = `Zoom ${num(escala * 100 / (estado.info ? estado.info.largura / estado.previa[0] : 1))}%`;
  }
  function enquadrar() {
    const [w, h] = estado.previa;
    if (!w) return;
    const r = visores[0].getBoundingClientRect();
    const escala = Math.min(r.width / w, r.height / h) * 0.94;
    estado.vista = { escala, x: (r.width - w * escala) / 2, y: (r.height - h * escala) / 2, ajustada: true };
    aplicarVista();
  }
  visores.forEach((visor) => {
    visor.addEventListener("wheel", (e) => {
      if (!estado.previa[0]) return;
      e.preventDefault();
      const r = visor.getBoundingClientRect();
      const cx = e.clientX - r.left, cy = e.clientY - r.top;
      const v = estado.vista;
      const nova = Math.min(Math.max(v.escala * Math.exp(-e.deltaY * 0.0015), 0.02), 24);
      v.x = cx - (cx - v.x) * (nova / v.escala);
      v.y = cy - (cy - v.y) * (nova / v.escala);
      v.escala = nova; v.ajustada = false;
      aplicarVista();
    }, { passive: false });
    let arraste = null;
    visor.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || !estado.previa[0]) return;
      arraste = { x: e.clientX, y: e.clientY, vx: estado.vista.x, vy: estado.vista.y };
      visor.setPointerCapture(e.pointerId); visor.classList.add("arrastando");
    });
    visor.addEventListener("pointermove", (e) => {
      if (!arraste) return;
      estado.vista.x = arraste.vx + e.clientX - arraste.x;
      estado.vista.y = arraste.vy + e.clientY - arraste.y;
      estado.vista.ajustada = false;
      aplicarVista();
    });
    const soltar = () => { arraste = null; visor.classList.remove("arrastando"); };
    visor.addEventListener("pointerup", soltar);
    visor.addEventListener("pointercancel", soltar);
    visor.addEventListener("dblclick", enquadrar);
  });
  window.addEventListener("resize", () => { if (estado.vista.ajustada) enquadrar(); });

  // ------------------------------------------------------------------ lista de canais
  function montarCanais() {
    const lista = $("canais");
    lista.innerHTML = "";
    $("canais-vazio").hidden = estado.canais.length > 0;
    for (const canal of estado.canais) {
      const li = document.createElement("li");
      li.className = "canal";
      li.dataset.key = canal.key;
      li.draggable = !estado.ocupado && canal.key !== "camiseta_preta";
      if (canal.key === "camiseta_preta") li.classList.add("escuro");
      if (canal.key === "underbase" || canal.key === "top_white") li.classList.add("claro");
      li.style.setProperty("--tinta", canal.cor);
      const cobertura = Math.round(canal.cobertura * 100);
      li.innerHTML = `
        ${canal.key === "camiseta_preta" ? '<span class="mover-espaco"></span>' : '<button class="mover-canal" type="button">⠿</button>'}
        ${canal.miniatura ? `<img class="mini" alt="" src="${canal.miniatura}">` : `<span class="mini"></span>`}
        <span class="nome"></span>
        <span class="cob" title="Área da arte com tinta">${canal.key === "camiseta_preta" ? "fundo" : cobertura + "%"}</span>
        <button class="olho" type="button"></button>
        <i class="barra-cobertura" style="width:${cobertura}%"></i>`;
      li.querySelector(".nome").textContent = canal.nome;
      const olho = li.querySelector(".olho");
      const mover = li.querySelector(".mover-canal");
      if (mover) {
        mover.title = "Arraste para mover. Alt + ↑ ou ↓ também muda a ordem.";
        mover.setAttribute("aria-label", `Mover ${canal.nome}`);
        mover.addEventListener("keydown", (e) => {
          if (!e.altKey || !["ArrowUp", "ArrowDown"].includes(e.key)) return;
          e.preventDefault();
          const ordem = estado.canais.map((c) => c.key);
          const origem = ordem.indexOf(canal.key), destino = origem + (e.key === "ArrowUp" ? -1 : 1);
          if (destino < 1 || destino >= ordem.length) return;
          [ordem[origem], ordem[destino]] = [ordem[destino], ordem[origem]];
          reordenar(ordem, canal.key);
        });
      }
      const desenhar = () => {
        li.classList.toggle("oculto", !canal.visivel);
        olho.innerHTML = canal.visivel ? OLHO : OLHO_FECHADO;
        olho.setAttribute("aria-label", `${canal.visivel ? "Ocultar" : "Mostrar"} ${canal.nome}`);
        olho.title = canal.visivel ? "Ocultar canal" : "Mostrar canal";
      };
      olho.addEventListener("click", () => { if (estado.ocupado) return; canal.visivel = !canal.visivel; desenhar(); comporGerada(); });
      desenhar();
      lista.appendChild(li);
    }
    atualizarMenu();
  }

  let canalArrastado = null;
  function limparArraste() {
    canalArrastado = null;
    $("canais").querySelectorAll(".canal").forEach((li) => li.classList.remove("movendo", "soltar-antes", "soltar-depois"));
  }
  async function reordenar(chaves, foco) {
    const ponte = api();
    if (!ponte || estado.ocupado) return;
    const versao = estado.versao;
    ocupado(true, "Atualizando ordem…");
    try {
      const resposta = await ponte.reordenar_canais(chaves, versao);
      if (versao !== estado.versao) return;
      if (!resposta?.ok) throw new Error(resposta?.mensagem || "Não foi possível mover o canal.");
      const canais = new Map(estado.canais.map((c) => [c.key, c]));
      estado.canais = resposta.chaves.map((k) => canais.get(k));
      montarCanais(); comporGerada();
      if (foco) [...$("canais").children].find((li) => li.dataset.key === foco)?.querySelector(".mover-canal")?.focus();
      status("Ordem dos canais atualizada. O PSD será salvo nesta ordem.");
    } catch (erro) {
      if (versao === estado.versao) avisar("Mover canal", String(erro));
    } finally {
      if (versao === estado.versao) ocupado(false);
    }
  }
  $("canais").addEventListener("dragstart", (e) => {
    const li = e.target.closest(".canal");
    if (estado.ocupado || !li || li.dataset.key === "camiseta_preta") { e.preventDefault(); return; }
    canalArrastado = li.dataset.key;
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", canalArrastado);
    li.classList.add("movendo");
  });
  $("canais").addEventListener("dragover", (e) => {
    if (!canalArrastado || estado.ocupado) return;
    e.preventDefault(); e.dataTransfer.dropEffect = "move";
    const lista = $("canais"), bounds = lista.getBoundingClientRect();
    if (e.clientY < bounds.top + 32) lista.scrollTop -= 12;
    if (e.clientY > bounds.bottom - 32) lista.scrollTop += 12;
    lista.querySelectorAll(".canal").forEach((li) => li.classList.remove("soltar-antes", "soltar-depois"));
    const alvo = e.target.closest(".canal");
    if (alvo && alvo.dataset.key !== canalArrastado) {
      const antes = alvo.dataset.key !== "camiseta_preta" && e.clientY < alvo.getBoundingClientRect().top + alvo.offsetHeight / 2;
      alvo.classList.add(antes ? "soltar-antes" : "soltar-depois");
    }
  });
  $("canais").addEventListener("drop", (e) => {
    if (!canalArrastado || estado.ocupado) return;
    e.preventDefault();
    const origem = canalArrastado, alvo = e.target.closest(".canal");
    if (alvo?.dataset.key === origem) { limparArraste(); return; }
    const ordem = estado.canais.map((c) => c.key).filter((k) => k !== origem);
    let indice = ordem.length;
    if (alvo) {
      indice = ordem.indexOf(alvo.dataset.key);
      if (alvo.dataset.key === "camiseta_preta" || e.clientY >= alvo.getBoundingClientRect().top + alvo.offsetHeight / 2) indice++;
    }
    ordem.splice(Math.max(1, indice), 0, origem);
    limparArraste();
    reordenar(ordem);
  });
  $("canais").addEventListener("dragend", limparArraste);

  // ------------------------------------------------------------------ eventos vindos do Python
  const app = {
    async arteAberta(r) {
      if (r.versao < estado.versao) return;
      if (r.versao === estado.versao && estado.info) return;
      estado.versao = r.versao;
      limparArraste();
      estado.info = r.info;
      estado.previa = r.previa;
      estado.canais = [];
      estado.tomSelecionado = null;
      estado.camadas.clear();
      montarCanais();
      atualizarMenu();
      $("vazio").hidden = true;
      window.carregamentoSilk.parar();
      mostrarInfo(r.info);
      $("base-original").textContent = r.info.nome;
      $("topo-gerada").textContent = "aguardando geração";
      $("contagem").textContent = "—";
      $("aguarda-geracao").hidden = false;
      const [w, h] = r.previa;
      tela.width = w; tela.height = h;
      ctx.clearRect(0, 0, w, h);
      $("img-original").src = r.original;
      palcos.forEach((p) => { p.style.width = `${w}px`; p.style.height = `${h}px`; });
      document.title = `Separador ADNY — ${r.info.nome}`;
      enquadrar();
      ocupado(false);
      status(`${r.info.nome} aberta. Clique em Gerar composição.`);
    },
    trabalhoLimpo(r) {
      if (r.versao < estado.versao) return;
      estado.versao = r.versao;
      limparArraste();
      estado.info = null;
      estado.previa = [0, 0];
      estado.canais = [];
      estado.tomSelecionado = null;
      estado.camadas.clear();
      estado.vista = { escala: 1, x: 0, y: 0, ajustada: true };
      window.carregamentoSilk.parar();
      $("img-original").removeAttribute("src");
      tela.width = 0; tela.height = 0;
      palcos.forEach((p) => { p.style.width = "0px"; p.style.height = "0px"; p.style.transform = ""; });
      montarCanais();
      $("topo-original").textContent = "—";
      $("topo-gerada").textContent = "—";
      $("base-original").textContent = "Arte de referência";
      $("base-gerada").textContent = "Soma dos canais visíveis";
      $("contagem").textContent = "—";
      $("status-info").innerHTML = "";
      $("aguarda-geracao").hidden = true;
      $("vazio").hidden = false;
      $("aviso").hidden = true;
      document.title = "Separador ADNY";
      abrirMenu(false);
      ocupado(false);
      status("Pronto. Abra uma arte em Arquivo > Abrir arte.");
    },
    async separacaoPronta(d) {
      if (d.versao !== estado.versao) return;
      try {
        const imgs = await Promise.all(d.canais.filter((c) => c.camada).map((c) => carregarImagem(c.camada).then((img) => [c.key, img])));
        if (d.versao !== estado.versao) return;
        imgs.forEach(([k, img]) => estado.camadas.set(k, img));
      } catch (erro) {
        if (d.versao !== estado.versao) return;
        avisar("Separação", "As camadas dos canais não carregaram.", String(erro));
      }
      if (d.versao !== estado.versao) return;
      estado.canais = d.canais.map((c) => ({ ...c, visivel: c.visivel ?? true }));
      montarCanais();
      comporGerada();
      window.carregamentoSilk.parar();
      ocupado(false);
      status(`Separação concluída: ${d.canais.length - 1} chapas + Camiseta preta. Arquivo > Salvar PSD gera o arquivo.`);
    },
    async canalIndividualPronto(d) {
      if (d.versao !== estado.versao) return;
      try {
        const img = await carregarImagem(d.canal.camada);
        if (d.versao !== estado.versao) return;
        estado.camadas.set(d.canal.key, img);
      } catch (erro) {
        if (d.versao !== estado.versao) return;
        avisar("Gerar tom", "Não foi possível carregar a prévia do canal.", String(erro));
      }
      if (d.versao !== estado.versao) return;
      const anteriores = new Map(estado.canais.map((c) => [c.key, c]));
      estado.canais = d.canais.map((c) => ({ ...c, visivel: anteriores.get(c.key)?.visivel ?? c.visivel ?? true }));
      ocupado(false); montarCanais(); comporGerada();
      status(`${d.codigo} acrescentado com a visualização desligada. Use o olho para mostrar e arraste para posicionar.`);
    },
    canalIndividualFalhou(d) {
      if (d.versao !== estado.versao) return;
      ocupado(false);
      status(`Não foi possível gerar ${d.codigo}.`);
      avisar("Gerar tom", "O trabalho anterior foi mantido.", d.detalhes);
    },
    separacaoFalhou(d) {
      if (d.versao !== estado.versao) return;
      window.carregamentoSilk.parar();
      $("topo-gerada").textContent = "—";
      $("aguarda-geracao").hidden = false;
      ocupado(false);
      status("A separação falhou.");
      avisar("Separação", "Não foi possível separar a arte.", d.detalhes);
    },
    salvo(d) {
      if (d.versao !== estado.versao) return;
      ocupado(false);
      status(`PSD salvo: ${d.caminho} (${tamanhoArquivo(d.bytes)})`);
    },
    salvarFalhou(d) {
      if (d.versao !== estado.versao) return;
      ocupado(false);
      status("Falha ao salvar o PSD.");
      avisar("Salvar PSD", "Não foi possível salvar o PSD.", d.detalhes);
    },
  };
  window.app = app;

  // arte aberta pela linha de comando antes da tela carregar
  window.addEventListener("pywebviewready", async () => {
    const [tons, pendente] = await Promise.all([window.pywebview.api.tons_individuais(), window.pywebview.api.pendente()]);
    montarTons(tons);
    if (pendente && pendente.abertura) {
      await app.arteAberta(pendente.abertura);
      if (pendente.separacao) await app.separacaoPronta(pendente.separacao);
    }
  });
})();
