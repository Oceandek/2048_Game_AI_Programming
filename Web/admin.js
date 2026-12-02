"use strict";
/* admin.js - AI-paneel: toont live hoe de bot beslist.
 * Vraagt elke halve seconde /api/admin op en tekent:
 *   1. kerncijfers, 2. de beslissingsboom van de laatste zet,
 *   3. de heuristiek als één neuron, 4. grafieken per zet, 5. een logboek.
 */

const DIRS = ["left", "right", "up", "down"];
const DIR_LABEL = { left: "← Links", right: "→ Rechts", up: "↑ Omhoog", down: "↓ Omlaag" };
const TILE = {
  0: ["#20232c", "#20232c"], 2: ["#272a36", "#e5e7eb"], 4: ["#3a3d4c", "#e5e7eb"],
  8: ["#ffb877", "#1a1208"], 16: ["#ff9d42", "#1a1208"], 32: ["#ff7a14", "#1a1208"],
  64: ["#c4400d", "#fff"], 128: ["#fde68a", "#1a1208"], 256: ["#fbbf24", "#1a1208"],
  512: ["#f59e0b", "#1a1208"], 1024: ["#d97706", "#fff"], 2048: ["#b45309", "#fff"],
};
const C = { orange: "#f59e0b", blue: "#60a5fa", line: "#2a2e3a", line2: "#3a3d4c", text: "#f4f5f7",
            muted: "#9aa0ad", card: "#1a1d26", dark: "#14161d", red: "#f87171", green: "#6ee7b7" };

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// 3412,5 -> "3 412,5" (spaties tussen duizendtallen, zoals in het spel)
const fmt = (n, d = 0) => Number(n).toLocaleString("nl-BE", { maximumFractionDigits: d, minimumFractionDigits: d })
  .replace(/\./g, " ");
// kort getal voor in een klein bolletje: 3742 -> "3,7k"
const short = v => Math.abs(v) >= 1000 ? fmt(v / 1000, 1) + "k" : fmt(v, v % 1 ? 1 : 0);
const signed = n => (n > 0 ? "+" : n < 0 ? "−" : "") + fmt(Math.abs(n));

let lastSignature = "";

// ======================================================== bord-logica (JS)
// alleen om te tellen hoeveel lege cellen er na een zet zijn (voor de boom)
function slideRow(row) {
  const t = row.filter(v => v);
  const out = [];
  for (let i = 0; i < t.length; i++) {
    if (t[i] === t[i + 1]) { out.push(t[i] * 2); i++; } else out.push(t[i]);
  }
  while (out.length < 4) out.push(0);
  return out;
}
function applyMove(board, dir) {
  const b = board.map(r => r.slice());
  const get = (i, j) => dir === "left" ? b[i][j] : dir === "right" ? b[i][3 - j] : dir === "up" ? b[j][i] : b[3 - j][i];
  const res = [0, 1, 2, 3].map(i => slideRow([0, 1, 2, 3].map(j => get(i, j))));
  const out = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]];
  res.forEach((row, i) => row.forEach((v, j) => {
    if (dir === "left") out[i][j] = v; else if (dir === "right") out[i][3 - j] = v;
    else if (dir === "up") out[j][i] = v; else out[3 - j][i] = v;
  }));
  return out;
}
const countEmpty = b => b.flat().filter(v => !v).length;

// ============================================================ tooltip
const tip = $("tooltip");
function showTip(html, x, y) {
  tip.innerHTML = html;
  tip.classList.remove("hidden");
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.min(window.innerWidth - w - 8, x + 14) + "px";
  tip.style.top = Math.max(8, y - h - 12) + "px";
}
const hideTip = () => tip.classList.add("hidden");

// =============================================================== kerncijfers
function renderKpis(d) {
  const log = d.log, last = log[log.length - 1];
  const info = last ? last.info : null;
  const mistakes = log.filter(e => e.info.mistake).length;
  const depthSub = d.algorithm === "GreedyAI" ? "kijkt niet vooruit"
    : d.adaptive ? "adaptief: 2, of 3 als het bord bijna vol is" : "vaste diepte";
  const kpis = [
    ["Niveau", d.level, d.algorithm.replace("AI", "")],
    ["Zoekdiepte", info && info.depth !== null ? info.depth : "–", depthSub],
    ["Rekentijd", info ? fmt(info.ms, 1) + " ms" : "–", "laatste zet"],
    ["Knopen doorzocht", info ? fmt(info.nodes) : "–", "kans-knopen, laatste zet"],
    ["Score bot", fmt(d.bot.score), "jij: " + fmt(d.you_score)],
    ["Bewuste foutjes", `${mistakes} / ${log.length}`, `${fmt(d.mistake_rate * 100)}% kans per zet`],
  ];
  $("tiles").innerHTML = kpis.map(([k, v, s]) =>
    `<div class="kpi"><div class="k">${k}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join("");
}

// ===================================================== beslissingsboom (SVG)
function boardSVG(board, x, y, size) {
  const gap = size * 0.03, tile = (size - 5 * gap) / 4;
  let s = `<rect x="${x}" y="${y}" width="${size}" height="${size}" rx="14" fill="${C.dark}" stroke="${C.line2}"/>`;
  board.forEach((row, r) => row.forEach((v, c) => {
    const [bg, fg] = TILE[v] || ["#7c2d12", "#fff"];
    const tx = x + gap + c * (tile + gap), ty = y + gap + r * (tile + gap);
    s += `<rect x="${tx}" y="${ty}" width="${tile}" height="${tile}" rx="7" fill="${bg}"/>`;
    if (v) {
      const fs = tile * (v < 100 ? 0.42 : v < 1000 ? 0.34 : 0.27);
      s += `<text x="${tx + tile / 2}" y="${ty + tile / 2}" fill="${fg}" font-size="${fs}" font-weight="800" text-anchor="middle" dominant-baseline="central">${v}</text>`;
    }
  }));
  return s;
}

function renderTree(d) {
  const last = d.log[d.log.length - 1];
  if (!last) {
    $("tree").innerHTML = `<p class="hint">De bot heeft nog geen zet gedaan.</p>`;
    $("tree-note").textContent = "";
    return;
  }
  const info = last.info, board = last.board;
  const isGreedy = info.algorithm === "GreedyAI";
  const vals = info.values;
  const valid = DIRS.filter(k => k in vals);
  const best = Math.max(...valid.map(k => vals[k]));
  const worst = Math.min(...valid.map(k => vals[k]));

  const W = 1000, H = 400;
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Beslissingsboom van de laatste zet">`;
  s += `<text x="20" y="32" fill="${C.muted}" font-size="13" letter-spacing="1.5">BORD (ZET ${last.nr})</text>`;
  s += boardSVG(board, 20, 60, 220);

  const rowsY = [55, 140, 225, 310], nodeX = 330, nodeW = 230, nodeH = 66;
  const chanceX = 640, leafX = 720, pickX = 800;
  const chosenIdx = DIRS.indexOf(info.chosen);

  DIRS.forEach((dir, i) => {
    const y = rowsY[i], cy = y + nodeH / 2;
    const ok = dir in vals, chosen = dir === info.chosen, isBest = dir === info.best;
    const edge = chosen ? C.orange : C.line2;
    s += `<path d="M240 170 C 290 170, 290 ${cy}, ${nodeX} ${cy}" fill="none" stroke="${edge}" stroke-width="${chosen ? 2.5 : 1.5}" ${ok ? "" : 'stroke-dasharray="4 4"'}/>`;
    s += `<rect x="${nodeX}" y="${y}" width="${nodeW}" height="${nodeH}" rx="12" fill="${ok ? C.card : C.dark}" stroke="${chosen ? C.orange : C.line2}" stroke-width="${chosen ? 2 : 1}" ${ok ? "" : 'stroke-dasharray="4 4"'}/>`;
    s += `<text x="${nodeX + 16}" y="${y + 26}" fill="${ok ? C.text : C.muted}" font-size="17" font-weight="700">${DIR_LABEL[dir]}</text>`;
    if (!ok) {
      s += `<text x="${nodeX + 16}" y="${y + 50}" fill="${C.muted}" font-size="13">kan niet: er verschuift niets</text>`;
      return;
    }
    const v = vals[dir];
    const rel = isGreedy ? `${fmt(v)} punten` : (v === best ? "beste" : signed(v - best));
    s += `<text x="${nodeX + nodeW - 16}" y="${y + 26}" fill="${isBest ? C.orange : C.muted}" font-size="14" font-weight="600" text-anchor="end">${rel}</text>`;
    const frac = best === worst ? 1 : (v - worst) / (best - worst);
    s += `<rect x="${nodeX + 16}" y="${y + 42}" width="${nodeW - 32}" height="8" rx="4" fill="#262a35"/>`;
    s += `<rect x="${nodeX + 16}" y="${y + 42}" width="${Math.max(4, (nodeW - 32) * frac)}" height="8" rx="4" fill="${isBest ? C.orange : C.muted}"/>`;
    s += `<rect x="${nodeX}" y="${y}" width="${nodeW}" height="${nodeH}" fill="transparent" data-tip="${esc(
      `<b>${DIR_LABEL[dir]}</b><br>${isGreedy ? "Punten met deze zet" : "Verwachte waarde"}: ${fmt(v)}`
      + (isGreedy ? "" : `<br>Verschil met de beste: ${signed(v - best)}`))}"/>`;

    if (!isGreedy) {  // kans-knoop: gemiddelde over alle nieuwe tegels
      const empty = countEmpty(applyMove(board, dir));
      s += `<line x1="${nodeX + nodeW}" y1="${cy}" x2="${chanceX - 16}" y2="${cy}" stroke="${edge}" stroke-width="${chosen ? 2.5 : 1.5}"/>`;
      s += `<circle cx="${chanceX}" cy="${cy}" r="16" fill="${C.dark}" stroke="${edge}" stroke-width="1.5"/>`;
      s += `<text x="${chanceX}" y="${cy}" fill="${C.muted}" font-size="13" font-weight="700" text-anchor="middle" dominant-baseline="central">Ø</text>`;
      [-18, 0, 18].forEach(off => {
        s += `<line x1="${chanceX + 16}" y1="${cy}" x2="${leafX}" y2="${cy + off}" stroke="${C.line2}" stroke-width="1"/>`;
        s += `<circle cx="${leafX + 4}" cy="${cy + off}" r="4" fill="${C.line2}"/>`;
      });
      s += `<circle cx="${chanceX}" cy="${cy}" r="18" fill="transparent" data-tip="${esc(
        `<b>Kans-knoop</b><br>${empty} lege cellen × (2 met 90% of 4 met 10%) = ${empty * 2} takken.<br>Waarde = gewogen gemiddelde van al die takken.`)}"/>`;
    }
  });

  // gekozen zet
  const cyPick = rowsY[chosenIdx] + nodeH / 2;
  const startX = isGreedy ? nodeX + nodeW : leafX + 10;
  s += `<path d="M${startX} ${cyPick} C ${pickX - 30} ${cyPick}, ${pickX - 30} 200, ${pickX} 200" fill="none" stroke="${C.orange}" stroke-width="2.5"/>`;
  s += `<rect x="${pickX}" y="150" width="185" height="100" rx="14" fill="#2a1f0b" stroke="${info.mistake ? C.red : C.orange}" stroke-width="2"/>`;
  s += `<text x="${pickX + 92}" y="182" fill="${C.muted}" font-size="12" letter-spacing="1.5" text-anchor="middle">GEKOZEN</text>`;
  s += `<text x="${pickX + 92}" y="212" fill="${C.orange}" font-size="22" font-weight="800" text-anchor="middle">${DIR_LABEL[info.chosen]}</text>`;
  s += `<text x="${pickX + 92}" y="236" fill="${info.mistake ? C.red : C.muted}" font-size="12" text-anchor="middle">${info.mistake ? "bewust foutje!" : `${fmt(info.ms, 1)} ms`}</text>`;
  s += `<text x="${nodeX}" y="${H - 4}" fill="${C.muted}" font-size="12">${isGreedy ? "Greedy: alleen de punten van deze ene zet, geen vooruitblik."
    : `MAX-knoop (kiest het maximum) → KANS-knopen (gemiddelde) → ... tot diepte ${info.depth}, dan oordeelt de heuristiek.`}</text>`;
  s += `</svg>`;
  $("tree").innerHTML = s;
  $("tree-note").textContent = info.mistake
    ? `Bewust foutje: de beste zet was ${DIR_LABEL[info.best]}, maar de bot koos ${DIR_LABEL[info.chosen]}.`
    : isGreedy ? "Easy (Greedy) kijkt niet vooruit en gebruikt geen heuristiek."
    : `${fmt(info.nodes)} kans-knopen doorzocht in ${fmt(info.ms, 1)} ms.`;
}

// ========================================================= neuron (SVG)
function renderNeuron(d) {
  const ex = d.explain, f = ex.features;
  const maxC = Math.max(1, ...f.map(x => Math.abs(x.contribution)));
  const W = 640, H = 300, inX = 175, sumX = 440, sumY = 150;
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Heuristiek als één neuron">`;
  // vaste basis (bias)
  s += `<line x1="${sumX}" y1="40" x2="${sumX}" y2="${sumY - 36}" stroke="${C.line2}" stroke-width="1.5"/>`;
  s += `<text x="${sumX}" y="28" fill="${C.muted}" font-size="12" text-anchor="middle">vast (niet verloren): +${fmt(ex.base)}</text>`;
  f.forEach((x, i) => {
    const y = 45 + i * 70, pos = x.contribution >= 0;
    const col = pos ? C.orange : C.blue;
    const w = 1.5 + 9 * Math.abs(x.contribution) / maxC;
    s += `<line x1="${inX + 22}" y1="${y}" x2="${sumX - 34}" y2="${sumY}" stroke="${col}" stroke-width="${w.toFixed(1)}" stroke-linecap="round" opacity=".9"/>`;
    const mx = (inX + sumX) / 2 - 10, my = (y + sumY) / 2;
    s += `<text x="${mx}" y="${my - 8}" fill="${C.text}" font-size="12" text-anchor="middle" paint-order="stroke" stroke="${C.card}" stroke-width="4">${pos ? "×" : "× −"}${fmt(x.weight, 1)}</text>`;
    s += `<circle cx="${inX}" cy="${y}" r="22" fill="${C.dark}" stroke="${col}" stroke-width="2"/>`;
    s += `<text x="${inX}" y="${y}" fill="${C.text}" font-size="12" font-weight="700" text-anchor="middle" dominant-baseline="central">${short(x.value)}</text>`;
    s += `<text x="${inX - 32}" y="${y}" fill="${C.text}" font-size="14" text-anchor="end" dominant-baseline="central">${x.name}</text>`;
    s += `<circle cx="${inX}" cy="${y}" r="26" fill="transparent" data-tip="${esc(
      `<b>${x.name}</b><br>Waarde: ${fmt(x.value, 1)}<br>Gewicht: ${pos ? "" : "−"}${fmt(x.weight, 1)}<br>Bijdrage: ${signed(x.contribution)}`)}"/>`;
  });
  s += `<circle cx="${sumX}" cy="${sumY}" r="34" fill="#2a1f0b" stroke="${C.orange}" stroke-width="2"/>`;
  s += `<text x="${sumX}" y="${sumY}" fill="${C.orange}" font-size="30" font-weight="800" text-anchor="middle" dominant-baseline="central">Σ</text>`;
  s += `<line x1="${sumX + 34}" y1="${sumY}" x2="${sumX + 80}" y2="${sumY}" stroke="${C.orange}" stroke-width="2.5"/>`;
  s += `<text x="${sumX + 88}" y="${sumY - 10}" fill="${C.muted}" font-size="12">waarde</text>`;
  s += `<text x="${sumX + 88}" y="${sumY + 14}" fill="${C.text}" font-size="16" font-weight="800">${fmt(ex.total)}</text>`;
  s += `</svg>`;
  $("neuron").innerHTML = s;

  $("feature-table").innerHTML = `<tr><th>Kenmerk</th><th class="num">Waarde</th><th class="num">Gewicht</th><th class="num">Bijdrage</th></tr>`
    + f.map(x => `<tr><td>${x.name}</td><td class="num">${fmt(x.value, 1)}</td><td class="num">${x.contribution >= 0 ? "" : "−"}${fmt(x.weight, 1)}</td><td class="num">${signed(x.contribution)}</td></tr>`).join("")
    + `<tr><td>Vast (niet verloren)</td><td></td><td></td><td class="num">+${fmt(ex.base)}</td></tr>`
    + `<tr><td><b>Totaal</b></td><td></td><td></td><td class="num"><b>${fmt(ex.total)}</b></td></tr>`;
}

// ============================================================ grafieken
function chart(el, points, { color, type = "line", yFmt = v => fmt(v), tipFmt }) {
  if (points.length < 2) { el.innerHTML = `<div class="empty">Nog te weinig zetten.</div>`; return; }
  const W = 600, H = 250, L = 64, R = 12, T = 12, B = 30;
  const xs = points.map(p => p.x), ys = points.map(p => p.y);
  const x0 = Math.min(...xs), x1 = Math.max(...xs);
  let y0 = Math.min(0, ...ys), y1 = Math.max(...ys);
  if (y1 === y0) y1 = y0 + 1;
  const sx = x => L + (W - L - R) * (x - x0) / Math.max(1, x1 - x0);
  const sy = y => T + (H - T - B) * (1 - (y - y0) / (y1 - y0));
  let s = `<svg viewBox="0 0 ${W} ${H}">`;
  for (let i = 0; i <= 4; i++) {  // rustig raster
    const v = y0 + (y1 - y0) * i / 4, y = sy(v);
    s += `<line x1="${L}" x2="${W - R}" y1="${y}" y2="${y}" stroke="${C.line}" stroke-width="1"/>`;
    s += `<text x="${L - 8}" y="${y}" fill="${C.muted}" font-size="11" text-anchor="end" dominant-baseline="central">${yFmt(v)}</text>`;
  }
  const step = Math.max(1, Math.ceil((x1 - x0) / 6));
  for (let x = x0; x <= x1; x += step) {
    s += `<text x="${sx(x)}" y="${H - 8}" fill="${C.muted}" font-size="11" text-anchor="middle">${x}</text>`;
  }
  if (type === "bar") {
    const bw = Math.max(1.5, (W - L - R) / points.length - 2);
    points.forEach(p => {
      const h = Math.max(1, sy(y0) - sy(p.y));
      s += `<rect x="${sx(p.x) - bw / 2}" y="${sy(y0) - h}" width="${bw}" height="${h}" rx="${Math.min(4, bw / 2)}" fill="${p.mark || color}"/>`;
    });
  } else {
    s += `<path d="${points.map((p, i) => (i ? "L" : "M") + sx(p.x).toFixed(1) + " " + sy(p.y).toFixed(1)).join(" ")}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/>`;
  }
  s += `<line class="cross" x1="0" x2="0" y1="${T}" y2="${H - B}" stroke="${C.muted}" stroke-width="1" visibility="hidden"/>`;
  s += `<circle class="cdot" r="5" fill="${color}" stroke="${C.card}" stroke-width="2" visibility="hidden"/>`;
  s += `<rect class="hit" x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/></svg>`;
  el.innerHTML = s;

  const svg = el.querySelector("svg"), cross = svg.querySelector(".cross"), dot = svg.querySelector(".cdot");
  svg.querySelector(".hit").addEventListener("mousemove", e => {
    const r = svg.getBoundingClientRect();
    const mx = (e.clientX - r.left) * W / r.width;
    let p = points[0];
    for (const q of points) if (Math.abs(sx(q.x) - mx) < Math.abs(sx(p.x) - mx)) p = q;
    cross.setAttribute("x1", sx(p.x)); cross.setAttribute("x2", sx(p.x));
    cross.setAttribute("visibility", "visible");
    dot.setAttribute("cx", sx(p.x)); dot.setAttribute("cy", sy(p.y));
    dot.setAttribute("visibility", "visible");
    showTip(tipFmt(p), e.clientX, e.clientY);
  });
  svg.querySelector(".hit").addEventListener("mouseleave", () => {
    cross.setAttribute("visibility", "hidden"); dot.setAttribute("visibility", "hidden"); hideTip();
  });
}

function renderCharts(d) {
  const base = d.explain.base;
  chart($("chart-value"), d.log.map(e => ({ x: e.nr, y: e.heuristic - base, e })), {
    color: C.orange,
    yFmt: v => fmt(v),
    tipFmt: p => `<b>Zet ${p.x}</b><br>Waarde van het bord: ${fmt(p.y)}<br>Score bot: ${fmt(p.e.score)}`,
  });
  chart($("chart-time"), d.log.map(e => ({ x: e.nr, y: e.info.ms, e, mark: e.info.depth >= 3 ? C.orange : C.blue })), {
    color: C.blue, type: "bar",
    yFmt: v => fmt(v, v < 10 ? 1 : 0),
    tipFmt: p => `<b>Zet ${p.x}</b><br>${fmt(p.y, 1)} ms<br>Diepte ${p.e.info.depth ?? "–"}, ${fmt(p.e.info.nodes)} knopen`,
  });
}

// ============================================================ logboek
function renderLog(d) {
  const rows = d.log.slice(-12).reverse();
  const isGreedy = d.algorithm === "GreedyAI";
  $("log").innerHTML = `<tr><th>Zet</th><th>Gekozen</th><th>Beste</th>${DIRS.map(k => `<th class="num">${DIR_LABEL[k]}</th>`).join("")}<th class="num">Diepte</th><th class="num">ms</th><th></th></tr>`
    + rows.map(e => {
      const i = e.info, vals = i.values;
      const best = Math.max(...Object.values(vals));
      const cells = DIRS.map(k => `<td class="num">${k in vals ? (isGreedy ? fmt(vals[k]) : vals[k] === best ? "beste" : signed(vals[k] - best)) : "–"}</td>`).join("");
      return `<tr><td>${e.nr}</td><td>${DIR_LABEL[i.chosen]}</td><td>${DIR_LABEL[i.best]}</td>${cells}
        <td class="num">${i.depth ?? "–"}</td><td class="num">${fmt(i.ms, 1)}</td>
        <td>${i.mistake ? '<span class="badge mistake">foutje</span>' : '<span class="badge ok">beste zet</span>'}</td></tr>`;
    }).join("");
}

// ============================================================== laden
function setStatus(d) {
  const el = $("status");
  if (!d || !d.active) { el.className = "pill done"; el.innerHTML = `<span class="dot"></span>Wacht op een spel`; return; }
  if (d.winner) { el.className = "pill done"; el.innerHTML = `<span class="dot"></span>Ronde voorbij`; return; }
  el.className = d.turn === "bot" ? "pill blue" : "pill";
  el.innerHTML = `<span class="dot"></span>${d.turn === "bot" ? "Bot denkt na..." : "Live: jouw beurt"}`;
}

async function poll() {
  try {
    const res = await fetch("/api/admin", { method: "POST", headers: { "Content-Type": "application/json" }, body: '{"limit":120}' });
    const d = await res.json();
    setStatus(d);
    $("empty").classList.toggle("hidden", !!d.active);
    $("live").classList.toggle("hidden", !d.active);
    if (!d.active) return;
    const last = d.log[d.log.length - 1];
    const sig = [d.id, d.log.length, last && last.nr, d.bot.score].join("|");
    if (sig === lastSignature) return;  // niets nieuws: niet hertekenen
    lastSignature = sig;
    renderKpis(d);
    renderTree(d);
    renderNeuron(d);
    renderCharts(d);
    renderLog(d);
  } catch {
    $("status").className = "pill done";
    $("status").innerHTML = `<span class="dot"></span>Server niet bereikbaar`;
  }
}

// tooltips voor alles met data-tip (boom en neuron)
document.addEventListener("mousemove", e => {
  const el = e.target.closest && e.target.closest("[data-tip]");
  if (el) showTip(el.getAttribute("data-tip"), e.clientX, e.clientY);
  else if (!e.target.closest || !e.target.closest(".hit")) hideTip();
});

poll();
setInterval(poll, 500);
