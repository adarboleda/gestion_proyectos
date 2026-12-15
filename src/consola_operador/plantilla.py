"""Renderizado HTML5 autosuficiente en español e inglés con SVG y reproducción paso a paso (017)."""
import json
from typing import Dict

_PLANTILLA = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Consola del Operador · PWR 3L</title>
<style>
  :root{
    color-scheme: dark;
    --bg:#0b0d11; --surface:#131720; --surface-2:#1b212c; --surface-3:#0f1319;
    --ink:#f2f4f7; --ink-2:#9aa5b8; --muted:#6b7688;
    --border:rgba(255,255,255,.10); --grid:#232a37;
    --accent:#3987e5; --accent-soft:rgba(57,135,229,.16);
    --good:#12b76a; --good-soft:rgba(18,183,106,.15);
    --warn:#f79009; --warn-soft:rgba(247,144,9,.16);
    --crit:#f04438; --crit-soft:rgba(240,68,56,.18);
    --unc:#8e7cc3; --unc-soft:rgba(142,124,195,.18);
    --font-sans:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
    --font-mono:ui-monospace,'SFMono-Regular',Consolas,monospace;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font-sans);padding:0 clamp(14px,3vw,28px) 36px;font-size:14px;line-height:1.45}
  h1,h2,h3{margin:0}
  .mono{font-family:var(--font-mono);font-variant-numeric:tabular-nums}
  .topbar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:14px 0;border-bottom:1px solid var(--border);position:sticky;top:0;background:var(--bg);z-index:20}
  .brand h1{font-size:16px;font-weight:700}
  .brand p{margin:2px 0 0;font-size:12px;color:var(--muted)}
  .right{margin-left:auto;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
  .banner{padding:6px 12px;border-radius:999px;background:var(--warn-soft);border:1px solid rgba(247,144,9,.45);color:#fdb022;font-size:11.5px;font-weight:600;max-width:620px}
  .btn,.lang-btn,select{background:var(--surface-2);color:var(--ink);border:1px solid var(--border);border-radius:8px;padding:7px 12px;font-size:12.5px;font-weight:600;cursor:pointer}
  .lang-btn{border-radius:999px;padding:7px 14px;border-color:rgba(57,135,229,.5);color:#84caff}
  .btn:hover,.lang-btn:hover{border-color:rgba(255,255,255,.3)}
  .ctrl-bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:12px 14px;margin-top:16px}
  input[type=range]{flex:1;min-width:180px;accent-color:var(--accent)}
  .grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));margin-top:14px}
  .card{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:14px 16px}
  .card h2{font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--ink-2);margin-bottom:10px}
  .pill{display:inline-block;padding:6px 14px;border-radius:8px;font-weight:700;font-size:17px;border:1px solid var(--border)}
  .pill.NORM{background:var(--good-soft);color:#47cd89;border-color:rgba(18,183,106,.45)}
  .pill.LOCA{background:var(--warn-soft);color:#fdb022;border-color:rgba(247,144,9,.45)}
  .pill.TRANS,.pill.FR-S1{background:var(--crit-soft);color:#fda29b;border-color:rgba(240,68,56,.45)}
  .pill.INCIERTO,.pill.UNCERTAIN{background:var(--unc-soft);color:#c3b5e8;border-color:rgba(142,124,195,.45)}
  .pill.NO_APLICA{background:var(--surface-2);color:var(--muted)}
  .bar-row{display:grid;grid-template-columns:76px 1fr 52px;gap:8px;align-items:center;margin:5px 0;font-size:12px}
  .bar-bg{height:8px;background:var(--surface-3);border-radius:999px;overflow:hidden;border:1px solid var(--border)}
  .bar-fill{height:100%;background:var(--accent)}
  .eop-tag{display:inline-block;padding:4px 10px;border-radius:8px;background:var(--accent-soft);border:1px solid rgba(57,135,229,.45);color:#84caff;font-weight:700;margin:0 6px 6px 0}
  .alert-item{padding:6px 10px;border-radius:8px;background:var(--crit-soft);border:1px solid rgba(240,68,56,.4);margin-bottom:6px;font-size:12.5px}
  .charts{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(400px,1fr));margin-top:14px}
  svg text{font-family:var(--font-mono);fill:var(--ink-2);font-size:10.5px}
  .legend{display:flex;gap:14px;font-size:12px;color:var(--ink-2);margin-top:6px;flex-wrap:wrap}
  .legend i{display:inline-block;width:12px;height:3px;vertical-align:middle;margin-right:5px}
  .xai-grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));margin-top:14px}
  .kv{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--ink-2);margin-top:6px}
  .note{font-size:12px;color:var(--muted);margin-top:6px}
  .badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;background:var(--surface-2);border:1px solid var(--border)}
  .badge.crit{background:var(--crit-soft);color:#fda29b;border-color:rgba(240,68,56,.45)}
</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    <h1 id="t-brandTitle"></h1>
    <p id="t-brandSub"></p>
  </div>
  <div class="right">
    <div class="banner" id="t-banner"></div>
    <button class="lang-btn" id="lang-btn" type="button">EN</button>
  </div>
</header>

<section class="ctrl-bar">
  <label><span id="t-runLabel"></span>:
    <select id="sel-run"></select>
  </label>
  <span class="badge" id="run-meta"></span>
  <button class="btn" id="btn-play" type="button"></button>
  <button class="btn" id="btn-prev" type="button"></button>
  <button class="btn" id="btn-next" type="button"></button>
  <button class="btn" id="btn-reset" type="button"></button>
  <label><span id="t-speedLabel"></span>:
    <select id="sel-speed">
      <option value="1">×1</option>
      <option value="2">×2</option>
      <option value="5">×5</option>
      <option value="10">×10</option>
    </select>
  </label>
  <input type="range" id="t-scrub" min="0" max="299" step="1" value="0">
  <span class="mono" id="time-readout" style="font-size:18px;font-weight:700">0 s</span>
</section>

<section class="grid">
  <article class="card">
    <h2 id="t-diagTitle"></h2>
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
      <div><div class="note" id="t-stage1Label"></div><span class="pill" id="diag-e1"></span></div>
      <div><div class="note" id="t-stage2Label"></div><span class="pill" id="diag-e2"></span></div>
      <div><div class="note" id="t-atwsLabel"></div><span class="badge" id="diag-atws"></span></div>
    </div>
    <div class="note" id="t-probsTitle" style="margin-top:10px"></div>
    <div id="probs-bars"></div>
  </article>

  <article class="card">
    <h2 id="t-eopTitle"></h2>
    <div id="eop-badges"></div>
    <div id="eop-desc" style="margin-top:6px;font-size:13px"></div>
    <div class="note" id="t-eopNote"></div>
  </article>

  <article class="card">
    <h2 id="t-alertsTitle"></h2>
    <div class="note" id="t-alertsLimit"></div>
    <div class="note" id="trip-info" style="margin-bottom:8px"></div>
    <div id="alerts-list" style="max-height:135px;overflow:auto"></div>
  </article>
</section>

<section class="charts">
  <article class="card">
    <h2 id="t-dnbrChartTitle"></h2>
    <div class="kv mono" id="dnbr-val"></div>
    <svg id="svg-dnbr" viewBox="0 0 640 220" width="100%" role="img"></svg>
    <div class="legend">
      <span><i style="background:#3987e5"></i><span id="t-legEst1"></span></span>
      <span><i style="background:#9aa5b8;border-top:1px dashed #9aa5b8"></i><span id="t-legReal1"></span></span>
      <span><i style="background:#f04438"></i><span id="t-legLimit1"></span> (1.30)</span>
    </div>
  </article>

  <article class="card">
    <h2 id="t-pctChartTitle"></h2>
    <div class="kv mono" id="pct-val"></div>
    <svg id="svg-pct" viewBox="0 0 640 220" width="100%" role="img"></svg>
    <div class="legend">
      <span><i style="background:#f79009"></i><span id="t-legEst2"></span></span>
      <span><i style="background:#9aa5b8"></i><span id="t-legReal2"></span></span>
      <span><i style="background:#f04438"></i><span id="t-legLimit2"></span> (1204 °C)</span>
    </div>
  </article>
</section>

<section class="card" style="margin-top:14px">
  <h2 id="t-contextTitle"></h2>
  <div class="kv mono" id="context-vals"></div>
</section>

<section class="xai-grid">
  <article class="card">
    <h2 id="t-localXaiTitle"></h2>
    <div class="note" id="local-sub"></div>
    <div id="panel-local-xai" style="margin-top:10px"></div>
  </article>

  <article class="card">
    <h2 id="t-cfXaiTitle"></h2>
    <div class="note" id="t-cfXaiSub"></div>
    <div id="panel-cf-xai" style="margin-top:10px"></div>
  </article>
</section>

<script id="console-data" type="application/json">__JSON_DATA__</script>
<script>
(function(){
  const DATA = JSON.parse(document.getElementById("console-data").textContent);
  let lang = "es";
  let runIdx = 0;
  let tIdx = 0;
  let timer = null;

  const selRun = document.getElementById("sel-run");
  const scrub = document.getElementById("t-scrub");
  const btnPlay = document.getElementById("btn-play");
  const btnPrev = document.getElementById("btn-prev");
  const btnNext = document.getElementById("btn-next");
  const btnReset = document.getElementById("btn-reset");
  const selSpeed = document.getElementById("sel-speed");
  const langBtn = document.getElementById("lang-btn");

  function txt(k){ return DATA.i18n[lang][k] || k; }

  function populateRuns(){
    selRun.innerHTML = "";
    DATA.corridas.forEach((c, idx) => {
      const opt = document.createElement("option");
      opt.value = String(idx);
      const area = c.area_cm2 ? ` (${c.area_cm2} cm²)` : "";
      opt.textContent = `${c.id} · ${c.clase_real}${area}`;
      selRun.appendChild(opt);
    });
    selRun.value = String(runIdx);
  }

  function translateUI(){
    document.documentElement.lang = lang;
    ["brandTitle","brandSub","banner","runLabel","speedLabel","diagTitle",
     "stage1Label","stage2Label","atwsLabel","probsTitle","eopTitle","eopNote",
     "alertsTitle","alertsLimit","dnbrChartTitle","pctChartTitle","contextTitle",
     "localXaiTitle","cfXaiTitle","cfXaiSub"].forEach(id => {
      const el = document.getElementById("t-" + id);
      if(el) el.textContent = txt(id);
    });
    document.getElementById("t-legEst1").textContent = txt("legEst");
    document.getElementById("t-legReal1").textContent = txt("legReal");
    document.getElementById("t-legLimit1").textContent = txt("legLimit");
    document.getElementById("t-legEst2").textContent = txt("legEst");
    document.getElementById("t-legReal2").textContent = txt("legReal");
    document.getElementById("t-legLimit2").textContent = txt("legLimit");
    btnPrev.textContent = txt("prevBtn");
    btnNext.textContent = txt("nextBtn");
    btnReset.textContent = txt("resetBtn");
    langBtn.textContent = txt("langLabel");
    btnPlay.textContent = timer ? txt("pauseBtn") : txt("playBtn");
  }

  function drawChart(svgId, est, real, limitVal, tNow, estColor, logScale){
    const svg = document.getElementById(svgId);
    const W = 640, H = 220, PL = 52, PR = 14, PT = 14, PB = 26;
    const cw = W - PL - PR, ch = H - PT - PB;
    const n = est.length;
    const tf = v => logScale ? Math.log10(Math.max(0.5, v)) : v;
    const all = est.concat(real).concat([limitVal]).map(tf);
    let ymin = Math.min(...all), ymax = Math.max(...all);
    if(ymax - ymin < 1e-3){ ymax = ymin + 1; }
    const xOf = i => PL + (i / Math.max(1, n - 1)) * cw;
    const yOf = v => PT + (1 - (tf(v) - ymin) / (ymax - ymin)) * ch;

    const pathOf = arr => arr.map((v, i) => `${i===0?'M':'L'}${xOf(i).toFixed(1)},${yOf(v).toFixed(1)}`).join(" ");
    const limY = yOf(limitVal).toFixed(1);
    const curX = xOf(tNow).toFixed(1);

    let grid = "";
    for(let g=0; g<=4; g++){
      const yy = PT + (g/4)*ch;
      const valNorm = ymax - (g/4)*(ymax - ymin);
      const val = logScale ? Math.pow(10, valNorm) : valNorm;
      grid += `<line x1="${PL}" y1="${yy.toFixed(1)}" x2="${W-PR}" y2="${yy.toFixed(1)}" stroke="#232a37"/>`;
      grid += `<text x="${PL-6}" y="${(yy+3).toFixed(1)}" text-anchor="end">${val >= 100 ? val.toFixed(0) : val.toFixed(1)}</text>`;
    }
    svg.innerHTML = `${grid}
      <line x1="${PL}" y1="${limY}" x2="${W-PR}" y2="${limY}" stroke="#f04438" stroke-dasharray="4 4" stroke-width="1.5"/>
      <path d="${pathOf(real)}" fill="none" stroke="#9aa5b8" stroke-width="1.5" stroke-dasharray="3 3"/>
      <path d="${pathOf(est)}" fill="none" stroke="${estColor}" stroke-width="2.2"/>
      <line x1="${curX}" y1="${PT}" x2="${curX}" y2="${H-PB}" stroke="#ffffff" stroke-width="1.5"/>
      <text x="${PL}" y="${H-6}">0 s</text>
      <text x="${W-PR}" y="${H-6}" text-anchor="end">${n-1} s</text>`;
  }

  function render(){
    const c = DATA.corridas[runIdx];
    const maxT = c.tiempo.length - 1;
    scrub.max = String(maxT);
    scrub.value = String(tIdx);
    document.getElementById("time-readout").textContent = `${c.tiempo[tIdx]} s`;
    document.getElementById("run-meta").textContent = `${txt("trueClassLabel")}: ${c.clase_real}`;

    // Diagnóstico Etapa 1 / 2 / ATWS
    const e1 = c.etapa1.recomendacion[tIdx];
    const el1 = document.getElementById("diag-e1");
    el1.className = `pill ${e1}`;
    el1.textContent = e1 === "INCIERTO" ? txt("uncertain") : e1;

    const e2 = c.etapa2.recomendacion[tIdx];
    const el2 = document.getElementById("diag-e2");
    el2.className = `pill ${e2 === "NO_APLICA" ? "NO_APLICA" : e2}`;
    el2.textContent = e2 === "NO_APLICA" ? txt("noApply") : (e2 === "UNCERTAIN" ? txt("uncertain") : e2);

    const atwsEl = document.getElementById("diag-atws");
    const atwsNow = c.atws && (c.t_disparo === null || tIdx >= c.t_disparo);
    atwsEl.className = atwsNow ? "badge crit" : "badge";
    atwsEl.textContent = atwsNow ? txt("atwsActive") : txt("atwsInactive");

    // Probabilidades
    const probsEl = document.getElementById("probs-bars");
    probsEl.innerHTML = Object.keys(c.etapa1.probabilidades).map(fam => {
      const p = c.etapa1.probabilidades[fam][tIdx] || 0;
      return `<div class="bar-row"><span class="mono">${fam}</span><div class="bar-bg"><div class="bar-fill" style="width:${(p*100).toFixed(1)}%"></div></div><span class="mono">${(p*100).toFixed(1)}%</span></div>`;
    }).join("");

    // Procedimiento EOP
    const procs = c.procedimiento[tIdx] || [];
    document.getElementById("eop-badges").innerHTML = procs.map(code => {
      const info = DATA.i18n.eop[code] || {};
      const nombre = lang === "es" ? (info.nombre_es || code) : (info.nombre_en || code);
      return `<span class="eop-tag">${code} · ${nombre}</span>`;
    }).join("");
    document.getElementById("eop-desc").innerHTML = procs.map(code => {
      const info = DATA.i18n.eop[code] || {};
      return `<div>${lang === "es" ? (info.desc_es || "") : (info.desc_en || "")}</div>`;
    }).join("");

    // Alertas post-disparo
    document.getElementById("trip-info").textContent = `${txt("tripTimeLabel")}: ${c.t_disparo !== null ? c.t_disparo + " s" : txt("noTrip")}`;
    const activas = c.alertas.filter(a => a.t_s <= c.tiempo[tIdx]);
    const alertsEl = document.getElementById("alerts-list");
    alertsEl.innerHTML = activas.length
      ? activas.slice(-15).reverse().map(a => `<div class="alert-item mono">t=${a.t_s} s · ${a.tipo} = ${a.valor}</div>`).join("")
      : `<div class="note">${txt("alertsEmpty")}</div>`;

    // Curvas DNBR y PCT
    document.getElementById("dnbr-val").textContent = `${txt("legEst")}: ${c.dnbr.estimado[tIdx]} | ${txt("legReal")}: ${c.dnbr.real[tIdx]}`;
    document.getElementById("pct-val").textContent = `${txt("legEst")}: ${c.pct.estimado[tIdx]} °C | ${txt("legReal")}: ${c.pct.real[tIdx]} °C`;
    drawChart("svg-dnbr", c.dnbr.estimado, c.dnbr.real, DATA.meta.dnbr_limite_alerta, tIdx, "#3987e5", true);
    drawChart("svg-pct", c.pct.estimado, c.pct.real, DATA.meta.pct_limite_alerta, tIdx, "#f79009", false);

    // Señales de contexto
    const sEl = document.getElementById("context-vals");
    sEl.innerHTML = Object.keys(c.senales).map(v => {
      const metaS = DATA.i18n.sensores[v] || {es: v, en: v, unidad: ""};
      return `<span>${metaS[lang]} (${v}): <b>${c.senales[v][tIdx]} ${metaS.unidad}</b></span>`;
    }).join("");

    // Paneles XAI (busca la explicación más cercana <= tIdx o la primera)
    let exp = c.explicaciones.slice().reverse().find(x => x.instante_s <= c.tiempo[tIdx]) || c.explicaciones[0];
    if(exp){
      const loc = exp.local;
      document.getElementById("local-sub").textContent = txt("localXaiSub").replace("{metodo}", loc.metodo) + ` (t=${exp.instante_s} s)`;
      document.getElementById("panel-local-xai").innerHTML = loc.sensores.length
        ? loc.sensores.map(s => `<div style="margin-bottom:8px">
            <div class="bar-row"><span class="mono">${s.sensor}</span><div class="bar-bg"><div class="bar-fill" style="width:${Math.min(100, Math.abs(s.aporte)*100).toFixed(1)}%"></div></div><span class="mono">${s.aporte >= 0 ? '+' : ''}${s.aporte.toFixed(3)}</span></div>
            <div style="font-size:12.5px">${lang === "es" ? s.frase_es : s.frase_en}</div>
          </div>`).join("")
        : `<div class="note">${txt("localXaiEmpty")}</div>`;

      const cf = exp.contrafactico;
      document.getElementById("panel-cf-xai").innerHTML = `<div class="note" style="margin-bottom:6px">t=${exp.instante_s} s · k=${cf.num_variables} · ${cf.tipo_cambio}</div>
        <div style="font-size:13px">${lang === "es" ? cf.frase_es : cf.frase_en}</div>`;
    }
  }

  function stopPlay(){
    if(timer){ clearInterval(timer); timer = null; }
    btnPlay.textContent = txt("playBtn");
  }

  btnPlay.addEventListener("click", () => {
    if(timer){ stopPlay(); return; }
    const ms = Math.max(40, Math.round(600 / Number(selSpeed.value || 1)));
    timer = setInterval(() => {
      const maxT = DATA.corridas[runIdx].tiempo.length - 1;
      if(tIdx < maxT){ tIdx += 1; render(); } else { stopPlay(); }
    }, ms);
    btnPlay.textContent = txt("pauseBtn");
  });
  selSpeed.addEventListener("change", () => { if(timer){ stopPlay(); btnPlay.click(); } });
  btnPrev.addEventListener("click", () => { stopPlay(); if(tIdx > 0){ tIdx -= 1; render(); } });
  btnNext.addEventListener("click", () => { stopPlay(); const maxT = DATA.corridas[runIdx].tiempo.length - 1; if(tIdx < maxT){ tIdx += 1; render(); } });
  btnReset.addEventListener("click", () => { stopPlay(); tIdx = 0; render(); });
  scrub.addEventListener("input", () => { stopPlay(); tIdx = Number(scrub.value); render(); });
  selRun.addEventListener("change", () => { stopPlay(); runIdx = Number(selRun.value); tIdx = 0; render(); });
  langBtn.addEventListener("click", () => { lang = lang === "es" ? "en" : "es"; translateUI(); render(); });

  populateRuns();
  translateUI();
  render();
})();
</script>
</body>
</html>
"""


def renderizar_html(datos: Dict) -> str:
    """Genera la consola HTML5 autosuficiente con los datos JSON escapados de forma segura."""
    json_seguro = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return _PLANTILLA.replace("__JSON_DATA__", json_seguro)
