/* Efeito de carregamento "ADONAY Loading Silk" (arquivo ADONAY_Loading_Silk.html, ADONAY).
   Uma tela de silk com rodo imprime branco, amarelo, azul, vermelho e preto em sequência.
   Adaptado para o app: sempre no tema escuro e só anima enquanto está visível.
   Uso: carregamentoSilk.iniciar() / carregamentoSilk.parar() */
window.carregamentoSilk = (() => {
  "use strict";
  const root = document.getElementById("carregando");
  const canvas = root.querySelector("canvas"), ctx = canvas.getContext("2d");
  const label = root.querySelector(".color-name"), swatch = root.querySelector(".swatch");
  const colors = ["#faf8ed", "#f5c83f", "#268bd9", "#ed5d52", "#20242b"];
  const names = ["Branco", "Amarelo", "Azul", "Vermelho", "Preto"];
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let last = -1, start = performance.now(), quadro = 0, ativo = false;

  function round(x, y, w, h, r, fill, stroke) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (stroke) { ctx.strokeStyle = stroke; ctx.stroke(); } }
  function grad(x, y, x2, y2, stops) { const g = ctx.createLinearGradient(x, y, x2, y2); stops.forEach((c, i) => g.addColorStop(i / (stops.length - 1), c)); return g; }
  function ellipse(x, y, rx, ry, c, angle = 0) { ctx.beginPath(); ctx.ellipse(x, y, rx, ry, angle, 0, Math.PI * 2); ctx.fillStyle = c; ctx.fill(); }
  function art(layer) {
    ctx.save(); ctx.translate(0, 9);
    if (layer === 0) { round(-55, -53, 110, 111, 32, colors[0]); }
    if (layer === 1) { for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; ellipse(Math.cos(a) * 26, Math.sin(a) * 26 - 6, 14, 23, colors[1], a - Math.PI / 2); } }
    if (layer === 2) { ctx.strokeStyle = colors[2]; ctx.lineWidth = 9; ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(0, 20); ctx.bezierCurveTo(-4, 40, 7, 45, 1, 57); ctx.stroke(); ellipse(-15, 37, 18, 8, colors[2], 0.5); ellipse(14, 46, 17, 8, colors[2], -0.55); }
    if (layer === 3) { ellipse(0, -6, 19, 19, colors[3]); ellipse(36, 37, 5, 5, colors[3]); ellipse(-36, 48, 3, 3, colors[3]); }
    if (layer === 4) { ctx.strokeStyle = colors[4]; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(0, -6, 11, 0, Math.PI * 2); ctx.stroke(); ellipse(-5, -9, 1.7, 2, colors[4]); ellipse(5, -9, 1.7, 2, colors[4]); ctx.beginPath(); ctx.arc(0, -5, 5, 0.2, Math.PI - 0.2); ctx.stroke(); ctx.font = "800 13px system-ui"; ctx.textAlign = "center"; ctx.fillStyle = colors[4]; ctx.fillText("ADONAY", 0, 76); }
    ctx.restore();
  }
  function frame(color, yRodo) {
    ctx.shadowColor = "#0003"; ctx.shadowBlur = 9; ctx.shadowOffsetY = 9;
    round(-88, -112, 176, 222, 13, "#656e79"); ctx.shadowColor = "transparent";
    round(-88, -119, 176, 222, 13, grad(-88, -119, 88, 103, ["#f0f2f4", "#b5bdc6", "#8a949f"]));
    round(-73, -104, 146, 192, 4, "#89baad");
    ctx.save(); ctx.beginPath(); ctx.roundRect(-72, -103, 144, 190, 3); ctx.clip();
    ctx.globalAlpha = 0.14; ctx.strokeStyle = "#174b46"; ctx.lineWidth = 0.45;
    for (let x = -72; x <= 72; x += 3) { ctx.beginPath(); ctx.moveTo(x, -104); ctx.lineTo(x, 88); ctx.stroke(); }
    for (let y = -104; y <= 88; y += 3) { ctx.beginPath(); ctx.moveTo(-73, y); ctx.lineTo(73, y); ctx.stroke(); }
    ctx.globalAlpha = 0.18; ctx.fillStyle = "#efffee"; ctx.font = "900 92px Georgia"; ctx.textAlign = "center"; ctx.fillText("A", 0, 25);
    ctx.globalAlpha = 0.75; round(-68, -100, 136, Math.max(6, yRodo + 102), 5, color);
    ctx.restore();
    ctx.lineWidth = 1; round(-85, -116, 170, 216, 11, null, "#ffffff90"); round(-74, -105, 148, 194, 5, null, "#53635d");
    for (const x of [-80, 80]) for (const y of [-110, 94]) { ellipse(x, y, 2.7, 2.7, "#646d75"); ctx.strokeStyle = "#e7ecf1"; ctx.beginPath(); ctx.moveTo(x - 1.6, y + 1); ctx.lineTo(x + 1.6, y - 1); ctx.stroke(); }
    // Rodo: tinta acumulada, borracha, suporte metálico e cabo arredondado.
    ctx.save(); ctx.translate(0, yRodo);
    ctx.shadowColor = "#0005"; ctx.shadowBlur = 5; ctx.shadowOffsetY = 5;
    ellipse(0, 5, 69, 5, color);
    round(-69, -12, 138, 17, 3, grad(0, -12, 0, 5, ["#cc8b72", "#8a4434"]));
    round(-72, -21, 144, 12, 3, grad(0, -21, 0, -9, ["#f4f6f7", "#a8b0ba", "#626e7a"]));
    ctx.shadowColor = "transparent";
    round(-61, -45, 122, 28, [11, 11, 4, 4], grad(0, -45, 0, -17, ["#f1d4a5", "#cc965a", "#956032"]), "#946234");
    ctx.strokeStyle = "#8c552b30"; ctx.lineWidth = 1;
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-52, -34 + i * 5); ctx.bezierCurveTo(-20, -38 + i * 5, 20, -29 + i * 5, 52, -34 + i * 5); ctx.stroke(); }
    ctx.strokeStyle = "#ffe8c699"; ctx.beginPath(); ctx.moveTo(-49, -40); ctx.lineTo(49, -40); ctx.stroke();
    ctx.restore();
  }
  function ease(t) { return t * t * (3 - 2 * t); }
  function draw(now) {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    if (canvas.width !== Math.round(380 * dpr)) { canvas.width = Math.round(380 * dpr); canvas.height = Math.round(340 * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, 380, 340);
    const time = reduced ? 4 * 2400 + 1600 : (now - start) % 12000;
    const index = Math.floor(time / 2400), p = (time % 2400) / 2400;
    const pull = ease(Math.max(0, Math.min(1, (p - 0.15) / 0.43)));
    if (index !== last) { label.textContent = names[index]; swatch.style.background = colors[index]; last = index; }
    ctx.save(); ctx.translate(190, 186); ctx.transform(1, 0.18, -0.40, 0.68, 0, 0);
    ctx.shadowColor = "#0003"; ctx.shadowBlur = 20; ctx.shadowOffsetY = 17;
    round(-90, -119, 180, 252, 18, "#414852"); ctx.shadowColor = "transparent";
    round(-86, -125, 172, 250, 17, "#242b34");
    // Estampa fica no tecido enquanto as telas são substituídas.
    for (let i = 0; i < index; i++) art(i);
    ctx.save(); ctx.beginPath(); ctx.rect(-80, -92, 160, 184 * pull); ctx.clip(); art(index); ctx.restore();
    let lift = 0, dx = 0, opacity = 1;
    if (p < 0.14) { const a = ease(p / 0.14); dx = (1 - a) * 135; lift = (1 - a) * 40; opacity = a; }
    if (p > 0.71) { const a = ease((p - 0.71) / 0.29); lift = a * 65; dx = -a * 135; opacity = 1 - a; }
    ctx.save(); ctx.translate(dx, -lift); ctx.globalAlpha = opacity; frame(colors[index], -91 + pull * 169); ctx.restore();
    ctx.restore();
    if (ativo && !reduced) quadro = requestAnimationFrame(draw);
  }

  return {
    iniciar() {
      root.hidden = false;
      if (ativo) return;
      ativo = true; start = performance.now(); last = -1;
      quadro = requestAnimationFrame(draw);
    },
    parar() {
      ativo = false;
      cancelAnimationFrame(quadro);
      root.hidden = true;
    },
  };
})();
