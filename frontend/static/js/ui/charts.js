// Biểu đồ SVG tự viết, không thư viện ngoài (CSP: không style nội tuyến; màu đặt bằng lớp CSS).
// Quy tắc (skill dataviz, ui-ux-chart): một trục, trục số bắt đầu từ 0, lưới mờ, nhãn trục gọn ("tỷ", "tr"),
// nhãn trực tiếp ở điểm cuối/đầu cột, mọi số đều có trong bảng báo cáo bên dưới.
import { money, moneyAxis } from "../fmt.js";

const NS = "http://www.w3.org/2000/svg";
const W = 440, H = 248;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function svgRoot(label, inner) {
  const wrap = document.createElement("div");
  wrap.className = "chart";
  wrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}" xmlns="${NS}">${inner}</svg>`;
  return wrap;
}

/** Làm tròn cận trên lên số "đẹp" (1, 2, 4, 5, 8 × 10^n) để các vạch trục chia đều. */
export function niceMax(max) {
  if (!(max > 0)) return 1;
  const pow = 10 ** Math.floor(Math.log10(max));
  const step = [1, 2, 4, 5, 8, 10].find((m) => m * pow >= max * 0.999999);
  return step * pow;
}

/** Đường luỹ kế kế hoạch (PV, nét đứt) và thực tế (AC, nét liền) theo kỳ. points: [{period, pv, ac}] */
export function lineChart(points, label) {
  if (!points.length) return svgRoot(label, "");
  const L = 66, R = 22, T = 26, B = 30;
  const top = niceMax(Math.max(...points.flatMap((p) => [p.pv, p.ac])));
  const pw = W - L - R, ph = H - T - B;
  const x = (i) => L + (points.length === 1 ? pw / 2 : (i * pw) / (points.length - 1));
  const y = (v) => T + ph * (1 - v / top);
  const f = (n) => n.toFixed(1);
  const grid = [0, 1, 2, 3, 4].map((k) => {
    const v = (top * k) / 4, yy = y(v);
    return `<line class="${k ? "chart-grid" : "chart-axis"}" x1="${L}" y1="${f(yy)}" x2="${W - R}" y2="${f(yy)}"/>`
      + `<text class="chart-tick" x="${L - 8}" y="${f(yy + 4)}" text-anchor="end">${esc(moneyAxis(v))}</text>`;
  }).join("");
  const path = (key) => points.map((p, i) => `${i ? "L" : "M"}${f(x(i))} ${f(y(p[key]))}`).join(" ");
  const area = points.length > 1
    ? `<path class="chart-area" d="${path("ac")} L${f(x(points.length - 1))} ${f(y(0))} L${f(x(0))} ${f(y(0))} Z"/>` : "";
  const dots = (key, cls, name) => points.map((p, i) => `<circle class="${cls}" cx="${f(x(i))}" cy="${f(y(p[key]))}" r="4.5"><title>${name}, kỳ ${p.period}: ${esc(money(p[key]))} đ</title></circle>`).join("");
  const step = Math.ceil(points.length / 8);
  const ticks = points.map((p, i) => (i % step === 0 || i === points.length - 1
    ? `<text class="chart-tick" x="${f(x(i))}" y="${H - 8}" text-anchor="middle">K${p.period}</text>` : "")).join("");
  // Nhãn trực tiếp ở kỳ cuối: nhãn của đường cao hơn nằm trên, đường thấp hơn nằm dưới (không đè nhau).
  const last = points[points.length - 1], lx = x(points.length - 1);
  const anchor = points.length === 1 ? "middle" : "end";
  const [hi, lo] = last.ac >= last.pv ? ["ac", "pv"] : ["pv", "ac"];
  // Đường thấp hơn mà sát trục hoành (không còn chỗ ghi phía dưới) thì ghi phía trên, đẩy nhãn đường cao lên thêm.
  const loAbove = y(last[lo]) + 19 > H - B + 2;
  const lab = (key, dy) => `<text class="chart-value" x="${f(lx)}" y="${f(y(last[key]) + dy)}" text-anchor="${anchor}">${esc(moneyAxis(last[key]))}</text>`;
  const tooClose = loAbove && Math.abs(y(last[hi]) - y(last[lo])) < 18;
  const labels = lab(hi, tooClose ? -25 : -11) + lab(lo, loAbove ? -11 : 19);
  return svgRoot(label, `${grid}${area}<path class="chart-pv" d="${path("pv")}" fill="none"/><path class="chart-ac" d="${path("ac")}" fill="none"/>`
    + `${dots("pv", "chart-pv-dot", "Kế hoạch")}${dots("ac", "chart-ac-dot", "Thực tế")}${labels}${ticks}`);
}

/** Cột chênh lệch (CV) theo code cấp 1: dương (chi nhiều hơn kế hoạch) lên trên. bars: [{code, cv, level}] */
export function barChart(bars, label) {
  if (!bars.length) return svgRoot(label, "");
  const L = 66, R = 12, T = 20, B = 30;
  const top = niceMax(Math.max(...bars.map((b) => Math.abs(b.cv))));
  const ph = H - T - B, pw = W - L - R, mid = T + ph / 2, half = ph / 2;
  const cell = pw / bars.length, bw = Math.min(34, cell - 10);
  const f = (n) => n.toFixed(1);
  const grid = [-1, -0.5, 0, 0.5, 1].map((k) => {
    const yy = mid - k * half, v = k * top;
    return `<line class="${k ? "chart-grid" : "chart-axis"}" x1="${L}" y1="${f(yy)}" x2="${W - R}" y2="${f(yy)}"/>`
      + `<text class="chart-tick" x="${L - 8}" y="${f(yy + 4)}" text-anchor="end">${esc(moneyAxis(v))}</text>`;
  }).join("");
  const rects = bars.map((b, i) => {
    const hh = (Math.abs(b.cv) / top) * (half - 2), cx = L + cell * i + cell / 2;
    const cls = b.level === "VUOT" ? "bar-bad" : b.level === "CHU_Y" ? "bar-warn" : "bar-ok";
    const up = b.cv >= 0, h = Math.max(hh, 1.5);
    const rect = `<rect class="${cls}" x="${f(cx - bw / 2)}" y="${f(up ? mid - h : mid)}" width="${f(bw)}" height="${f(h)}" rx="3"><title>${esc(b.code)}: ${esc(money(b.cv))} đ</title></rect>`;
    // Số trên cột chỉ ghi khi cột đủ nổi; cột bằng 0 không ghi để đỡ rối.
    const val = Math.abs(b.cv) > 0 ? `<text class="chart-value" x="${f(cx)}" y="${f(up ? mid - h - 5 : mid + h + 13)}" text-anchor="middle">${esc(moneyAxis(b.cv))}</text>` : "";
    return `${rect}${val}<text class="chart-tick" x="${f(cx)}" y="${H - 8}" text-anchor="middle">${esc(b.code)}</text>`;
  }).join("");
  return svgRoot(label, `${grid}${rects}`);
}
