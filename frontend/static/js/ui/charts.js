// Biểu đồ SVG tự viết, không thư viện ngoài (CSP: không style nội tuyến; màu đặt bằng lớp CSS).
import { money } from "../fmt.js";

const NS = "http://www.w3.org/2000/svg";
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function svgRoot(w, h, label, inner) {
  const wrap = document.createElement("div");
  wrap.className = "chart";
  wrap.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}" xmlns="${NS}">${inner}</svg>`;
  return wrap;
}

/** Đường luỹ kế kế hoạch (PV) và thực tế (AC) theo kỳ. points: [{period, pv, ac}] */
export function lineChart(points, label) {
  const W = 360, H = 190, L = 8, R = 8, T = 12, B = 28;
  if (!points.length) return svgRoot(W, H, label, "");
  const max = Math.max(1, ...points.flatMap((p) => [p.pv, p.ac]));
  const x = (i) => L + (points.length === 1 ? (W - L - R) / 2 : (i * (W - L - R)) / (points.length - 1));
  const y = (v) => T + (H - T - B) * (1 - v / max);
  const path = (key) => points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(p[key]).toFixed(1)}`).join(" ");
  const dots = (key, cls) => points.map((p, i) => `<circle class="${cls}" cx="${x(i).toFixed(1)}" cy="${y(p[key]).toFixed(1)}" r="3"><title>Kỳ ${p.period}: ${esc(money(p[key]))} đ</title></circle>`).join("");
  const ticks = points.map((p, i) => `<text class="chart-tick" x="${x(i).toFixed(1)}" y="${H - 8}" text-anchor="middle">K${p.period}</text>`).join("");
  return svgRoot(W, H, label, `<line class="chart-axis" x1="${L}" y1="${H - B}" x2="${W - R}" y2="${H - B}"/>`
    + `<path class="chart-pv" d="${path("pv")}" fill="none"/><path class="chart-ac" d="${path("ac")}" fill="none"/>${dots("pv", "chart-pv-dot")}${dots("ac", "chart-ac-dot")}${ticks}`);
}

/** Cột chênh lệch (CV) theo code cấp 1: dương (chi nhiều hơn kế hoạch) lên trên. bars: [{code, cv, level}] */
export function barChart(bars, label) {
  const W = 360, H = 190, T = 14, B = 28;
  if (!bars.length) return svgRoot(W, H, label, "");
  const max = Math.max(1, ...bars.map((b) => Math.abs(b.cv)));
  const mid = T + (H - T - B) / 2, half = (H - T - B) / 2 - 4, bw = Math.min(34, (W - 16) / bars.length - 6);
  const cell = (W - 16) / bars.length;
  const rects = bars.map((b, i) => {
    const hh = (Math.abs(b.cv) / max) * half, cx = 8 + cell * i + cell / 2;
    const cls = b.level === "VUOT" ? "bar-bad" : b.level === "CHU_Y" ? "bar-warn" : "bar-ok";
    return `<rect class="${cls}" x="${(cx - bw / 2).toFixed(1)}" y="${(b.cv >= 0 ? mid - hh : mid).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(hh, 1).toFixed(1)}"><title>${esc(b.code)}: ${esc(money(b.cv))} đ</title></rect>`
      + `<text class="chart-tick" x="${cx.toFixed(1)}" y="${H - 8}" text-anchor="middle">${esc(b.code)}</text>`;
  }).join("");
  return svgRoot(W, H, label, `<line class="chart-axis" x1="8" y1="${mid}" x2="${W - 8}" y2="${mid}"/>${rects}`);
}
