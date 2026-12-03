// Khối "Tiến độ các dự án" ở trang chủ (spec 020): tách khỏi bảng, có hai cách xem cùng một dữ liệu.
//   - Biểu đồ cột nhóm (mặc định): mỗi dự án ba cột, thang 0–100 % (vượt 100 % thì thang dài thêm):
//       thời gian đã qua, kế hoạch luỹ kế (PV / ngân sách), chi phí thực tế (AC / ngân sách).
//   - Gantt: thanh từ bắt đầu đến kết thúc trên một trục thời gian chung, vạch cam là hôm nay.
// Theo skill dataviz và ui-ux-chart: cột dày tối đa 24px, góc trên bo 4px, cách nhau 2px, màu dãy lấy ba ô đầu của bảng màu
// đã kiểm bằng validate_palette.js (sáng và tối), nhãn số hiện sẵn trên đầu cột, chú giải luôn có, rê chuột hoặc Tab ra chi tiết,
// có bảng ẩn cho trình đọc màn hình. Mọi chữ lấy từ dữ liệu đưa vào bằng textContent, không innerHTML.
import { h, icon } from "../dom.js";
import { date, number } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { dayNum, ganttScale } from "./gantt-scale.js";
import { emptyState } from "./states.js";

const NS = "http://www.w3.org/2000/svg";
const LEVEL_KIND = { ON: "ok", CHU_Y: "warn", VUOT: "bad" };
const pct = (v) => `${number(v, 1)}%`;
const clamp = (v) => Math.max(0, Math.min(100, v));

function svgEl(tag, attrs = {}, ...kids) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) el.setAttribute(k, String(v));
  for (const kid of kids.flat()) if (kid != null) el.append(kid);
  return el;
}

function setVars(el, vars) {
  for (const [k, v] of Object.entries(vars)) el.style.setProperty(k, `${v}%`);
  return el;
}

/** Ba dãy số, theo thứ tự cố định (không xoay vòng): màu theo dãy, không theo thứ hạng. */
const SERIES = [
  { key: "time", cls: "s1", name: () => t("home.pf.sTime"), value: (r) => (r.time.state === "NO_DATES" ? null : r.time.pct) },
  { key: "plan", cls: "s2", name: () => t("home.pf.sPlan"), value: (r) => (r.cost ? r.cost.pv_pct : null) },
  { key: "cost", cls: "s3", name: () => t("home.pf.sCost"), value: (r) => (r.cost ? r.cost.ac_pct : null) },
];

const hasData = (row) => SERIES.some((s) => s.value(row) != null);

/** Gộp mọi dự án thành MỘT dòng: thời gian = tổng ngày đã qua / tổng ngày dự án; kế hoạch, chi phí = tổng PV, AC / tổng ngân sách
 *  (chỉ cộng dự án đã có báo cáo kỳ chốt mà người xem được phép thấy). Trả null nếu không có dự án nào. */
export function totalRow(projects) {
  if (!projects.length) return null;
  let days = 0, passed = 0;
  for (const r of projects) {
    if (r.time.state === "NO_DATES") continue;
    const span = dayNum(r.end_date) - dayNum(r.start_date);
    days += span;
    passed += (span * (r.time.pct ?? 0)) / 100;
  }
  const withCost = projects.filter((r) => r.cost && r.cost.bac > 0);
  const bac = withCost.reduce((a, r) => a + r.cost.bac, 0);
  const sum = (k) => withCost.reduce((a, r) => a + r.cost[k], 0);
  const per = (x) => (bac > 0 ? Math.round((x * 1000) / bac) / 10 : null);
  return {
    code: t("home.pf.allCode"), name: t("home.pf.allName"), total: true, count: projects.length,
    time: days > 0 ? { state: "RUNNING", pct: Math.round((passed * 1000) / days) / 10 } : { state: "NO_DATES", pct: null },
    cost: bac > 0 ? { pv_pct: per(sum("pv")), ac_pct: per(sum("ac")), period: null, level: null, reports: withCost.length } : null,
    cost_note: "NO_REPORT",
  };
}

/** Câu giải thích khi dòng thiếu dãy số nào đó (để người đọc biết vì sao không có cột). */
function missingNote(row) {
  if (row.cost) return null;
  return row.cost_note === "NO_REPORT" ? t("home.pf.noReportShort") : t("home.pf.seeB4");
}

/** Chú giải: ô màu cùng hình với cột, tên dãy. */
function legend() {
  return h("ul", { class: "pc-legend" }, SERIES.map((s) => h("li", {}, h("span", { class: `pc-key ${s.cls}`, "aria-hidden": "true" }), s.name())));
}

/** Bảng ẩn cùng số liệu: đường đi đầy đủ cho trình đọc màn hình (ui-ux-chart: chart.table). */
function hiddenTable(rows) {
  // Bọc trong khối ẩn: riêng phần tử table không chịu khung 1px của lớp ẩn nên làm giãn trang ở khổ hẹp (lỗi 375px, 01/12/2026).
  return h("div", { class: "visually-hidden" }, h("table", {},
    h("caption", {}, t("home.pf.progressTitle")),
    h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t("home.colCode")), ...SERIES.map((s) => h("th", { scope: "col" }, s.name())))),
    h("tbody", {}, rows.map((r) => h("tr", {}, h("th", { scope: "row" }, `${r.code} ${r.name}`),
      ...SERIES.map((s) => h("td", {}, s.value(r) == null ? "—" : pct(s.value(r)))))))));
}

// ------------------------------------------------------------------ biểu đồ cột nhóm

function barPath(x, y, w, hgt) {
  const r = Math.min(4, hgt, w / 2);
  const b = y + hgt;
  return `M${x} ${b} L${x} ${y + r} A${r} ${r} 0 0 1 ${x + r} ${y} L${x + w - r} ${y} A${r} ${r} 0 0 1 ${x + w} ${y + r} L${x + w} ${b} Z`;
}

function columnChart(data, { onOpen }) {
  const rows = data.projects;
  const levelNames = data.level_names;
  const n = rows.length;
  const H = 340;
  const L = 52, R = 16, T = 30, B = 62;
  const ph = H - T - B;
  const max = Math.max(100, ...rows.flatMap((r) => SERIES.map((s) => s.value(r) ?? 0)));
  const step = max <= 100 ? 25 : max <= 200 ? 50 : 100;
  const top = Math.ceil(max / step) * step;
  const y = (v) => T + ph * (1 - v / top);

  const wrap = h("div", { class: `pc-wrap${n === 1 ? " is-single" : ""}` });
  const scroll = h("div", { class: "pc-scroll" });
  const tip = h("div", { class: "pc-tip", role: "status", hidden: true });
  wrap.append(scroll, tip);

  function fillTip(row) {
    const lines = SERIES.map((s) => {
      const v = s.value(row);
      return h("div", { class: "pc-tip-row" }, h("span", { class: `pc-key ${s.cls}`, "aria-hidden": "true" }),
        h("strong", {}, v == null ? "—" : pct(v)), h("span", { class: "pc-tip-name" }, s.name()));
    });
    const extra = [];
    if (row.time.state === "PAST_END") extra.push(h("div", { class: "pc-tip-note" }, t("home.pf.pastEnd")));
    if (row.time.state === "NOT_STARTED") extra.push(h("div", { class: "pc-tip-note" }, t("home.pf.notStarted")));
    if (row.cost && row.total) extra.push(h("div", { class: "pc-tip-note" }, t("home.pf.totalCost", { k: row.cost.reports, n: row.count })));
    else if (row.cost) extra.push(h("div", { class: "pc-tip-note" }, `${levelNames[row.cost.level]} · ${t("home.pf.period", { k: row.cost.period })}`));
    else extra.push(h("div", { class: "pc-tip-note" }, missingNote(row)));
    // replaceChildren(null) in ra chữ "null": chỉ nối phần tử có thật.
    // Kế hoạch luỹ kế bằng 0 (dự án có ngân sách): báo rõ để không nhầm với lỗi hiển thị. Dòng tổng không có kỳ riêng nên không báo.
    if (row.cost && !row.total && row.cost.pv_pct === 0) extra.push(h("div", { class: "pc-tip-note" }, `⚠ ${t("home.pf.planZero", { k: row.cost.period })}`));
    const title = row.total ? row.name : `${row.code} · ${row.name}`;
    tip.replaceChildren(...[h("div", { class: "pc-tip-title" }, title), ...lines, ...extra, onOpen ? h("div", { class: "pc-tip-hint" }, t("home.pf.tipOpen")) : null].filter(Boolean));
  }
  function placeTip(clientX, clientY) {
    const box = wrap.getBoundingClientRect();
    tip.hidden = false;
    const tw = tip.offsetWidth;
    const th = tip.offsetHeight;
    let left = clientX - box.left + 14;
    if (left + tw > box.width - 4) left = clientX - box.left - tw - 14;
    tip.style.left = `${Math.max(4, left)}px`;
    tip.style.top = `${Math.max(4, Math.min(clientY - box.top - th / 2, box.height - th - 4))}px`;
  }

  /** Vẽ theo đúng bề rộng khung (px) nên chữ giữ nguyên cỡ; khung hẹp hơn mức tối thiểu thì cuộn ngang trong khung. */
  function draw(width) {
    const W = Math.max(width, n * 112 + 70);
    const cell = (W - L - R) / n;
    const bw = Math.max(6, Math.min(24, Math.floor((cell - 28) / 3) - 2));
    const gw = bw * 3 + 4;
    const svg = svgEl("svg", { width: W, height: H, viewBox: `0 0 ${W} ${H}`, class: "pc-svg", role: "group", "aria-label": n === 1 ? t("home.pf.chartLabelOne", { name: rows[0].name }) : t("home.pf.chartLabel", { n }) });
    for (let v = 0; v <= top; v += step) {
      svg.append(
        svgEl("line", { class: v === 0 ? "pc-axis" : v === 100 ? "pc-ref" : "pc-grid", x1: L, x2: W - R, y1: y(v), y2: y(v) }),
        svgEl("text", { class: "pc-tick", x: L - 8, y: y(v) + 4, "text-anchor": "end" }, `${v}%`));
    }
    rows.forEach((row, i) => {
      const gx = L + cell * i + (cell - gw) / 2;
      const cx = L + cell * i + cell / 2;
      const label = [row.code, row.name, ...SERIES.map((s) => `${s.name()}: ${s.value(row) == null ? "—" : pct(s.value(row))}`)].join(", ");
      const g = svgEl("g", { class: "pc-group", tabindex: 0, role: onOpen ? "button" : "group", "aria-label": onOpen ? `${label}. ${t("home.pf.tipOpen")}` : label });
      g.append(svgEl("rect", { class: "pc-band", x: L + cell * i + 2, y: T - 6, width: cell - 4, height: ph + B + 6, rx: 8 }));
      SERIES.forEach((s, k) => {
        const v = s.value(row);
        if (v == null) return;
        const hgt = Math.max(1.5, ph - (y(v) - T));
        const x = gx + k * (bw + 2);
        g.append(svgEl("path", { class: `pc-bar ${s.cls}`, d: barPath(x, y(v), bw, hgt) }));
        if (bw >= 14) g.append(svgEl("text", { class: "pc-val", x: x + bw / 2, y: y(v) - 5, "text-anchor": "middle" }, `${Math.round(v)}`));
      });
      g.append(svgEl("text", { class: "pc-code", x: cx, y: T + ph + 20, "text-anchor": "middle" }, row.code));
      if (row.cost && row.total) {
        g.append(svgEl("text", { class: "pc-level muted", x: cx, y: T + ph + 40, "text-anchor": "middle" }, t("home.pf.totalCostShort", { k: row.cost.reports, n: row.count })));
      } else if (row.cost) {
        const name = levelNames[row.cost.level];
        g.append(svgEl("circle", { class: `pc-dot ${LEVEL_KIND[row.cost.level]}`, cx: cx - name.length * 3.1 - 6, cy: T + ph + 36, r: 4 }),
          svgEl("text", { class: "pc-level", x: cx + 4, y: T + ph + 40, "text-anchor": "middle" }, name));
      } else {
        g.append(svgEl("text", { class: "pc-level muted", x: cx, y: T + ph + 40, "text-anchor": "middle" }, missingNote(row)));
      }
      g.addEventListener("pointerenter", (e) => { fillTip(row); placeTip(e.clientX, e.clientY); });
      g.addEventListener("pointermove", (e) => placeTip(e.clientX, e.clientY));
      g.addEventListener("pointerleave", () => { tip.hidden = true; });
      g.addEventListener("focus", () => { const r = g.getBoundingClientRect(); fillTip(row); placeTip(r.left + r.width / 2, r.top + 40); });
      g.addEventListener("blur", () => { tip.hidden = true; });
      if (onOpen) g.addEventListener("click", () => onOpen(row));
      g.addEventListener("keydown", (e) => { if (onOpen && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); onOpen(row); } if (e.key === "Escape") tip.hidden = true; });
      svg.append(g);
    });
    scroll.replaceChildren(svg);
    return width;
  }

  let drawn = draw(960);
  if (typeof ResizeObserver === "function") {
    new ResizeObserver(() => {
      const w = Math.floor(scroll.clientWidth);
      if (w > 0 && Math.abs(w - drawn) > 6) drawn = draw(w);
    }).observe(scroll);
  }
  return wrap;
}

// ------------------------------------------------------------------ thẻ đo (một dòng: trang chủ, thông tin dự án)

/** Dòng chú thích dưới số lớn của từng thẻ. */
function meterCaption(s, row) {
  if (s.key !== "time") return s.value(row) == null ? missingNote(row) : t(s.key === "plan" ? "home.pf.capPlan" : "home.pf.capCost");
  const { state } = row.time;
  if (state === "PAST_END") return t("home.pf.pastEnd");
  if (state === "NOT_STARTED") return t("home.pf.notStarted");
  if (state === "NO_DATES") return t("home.pf.noDates");
  return row.start_date && row.end_date ? `${date(row.start_date)} – ${date(row.end_date)}` : t("home.pf.capTime");
}

/** Câu kết luận: chi phí thực tế đang thấp hơn, sát hay cao hơn kế hoạch luỹ kế (chỉ khi có đủ hai số). */
export function paceText(row) {
  const c = row.cost;
  if (!c || c.ac_pct == null || c.pv_pct == null) return null;
  const diff = Math.round((c.ac_pct - c.pv_pct) * 10) / 10;
  if (Math.abs(diff) < 0.5) return t("home.pf.paceEven");
  return t(diff < 0 ? "home.pf.paceBelow" : "home.pf.paceAbove", { n: number(Math.abs(diff), 1) });
}

function meterView(data) {
  const row = data.projects[0];
  const names = data.level_names;
  const cards = SERIES.map((s) => {
    const v = s.value(row);
    const fill = v == null ? 0 : clamp(v);
    const track = h("div", { class: "pm-track", "aria-hidden": "true" }, setVars(h("span", { class: `pm-fill${v != null && v > 100 ? " over" : ""}` }), { "--w": fill }));
    return h("div", { class: `pm-card ${s.cls}`, role: "group", "aria-label": `${s.name()}: ${v == null ? "—" : pct(v)}` },
      h("div", { class: "pm-top" }, h("span", { class: `pc-key ${s.cls}`, "aria-hidden": "true" }), s.name()),
      h("div", { class: "pm-val" }, v == null ? "—" : [number(v, 1), h("small", {}, "%")]),
      track,
      h("div", { class: "pm-scale", "aria-hidden": "true" }, h("span", {}, "0%"), h("span", {}, "100%")),
      h("p", { class: "pm-cap" }, meterCaption(s, row)));
  });
  const pace = paceText(row);
  const c = row.cost;
  const foot = [];
  if (pace) foot.push(h("span", { class: "pm-pace" }, icon("info", 16), pace));
  if (c && row.total) foot.push(h("span", { class: "pm-key" }, t("home.pf.totalCost", { k: c.reports, n: row.count })));
  else if (c) foot.push(badge(LEVEL_KIND[c.level], names[c.level]), h("span", { class: "pm-key" }, t("home.pf.period", { k: c.period })));
  else foot.push(h("span", { class: "pm-key" }, missingNote(row)));
  return h("div", { class: "pm-wrap" }, h("div", { class: "pm-grid" }, cards), h("div", { class: "pm-foot" }, foot));
}

// ------------------------------------------------------------------ Gantt: bản vẽ tiến độ
// Ba cột: Dự án | dòng thời gian (lưới tháng mờ, vạch cam hôm nay chạy suốt) | Đánh giá (số liệu và mức Ổn/Chú ý/Vượt).
// Thanh: phần đặc là thời gian đã qua, phần gạch sọc là còn lại (ký hiệu mặt cắt trong bản vẽ); đỏ khi quá hạn.

function scoreCell(row, levelNames) {
  const { state, pct: tp } = row.time;
  const timeText = state === "NO_DATES" ? "—" : state === "NOT_STARTED" ? t("home.pf.notStarted") : state === "PAST_END" ? t("home.pf.pastEnd") : pct(tp);
  const c = row.cost;
  const costText = c ? (c.ac_pct == null ? t("home.pf.zeroBudget") : pct(c.ac_pct)) : missingNote(row);
  return h("div", { class: "gv-score" },
    h("div", { class: "gv-kv" }, h("span", { class: "gv-key" }, t("home.pf.time")), h("strong", { class: state === "PAST_END" ? "late" : "" }, timeText)),
    h("div", { class: "gv-kv" }, h("span", { class: "gv-key" }, t("home.pf.cost")), h("strong", { class: c ? "" : "muted" }, costText)),
    c ? h("div", { class: "gv-level" }, badge(LEVEL_KIND[c.level], levelNames[c.level]), h("span", { class: "gv-key" }, t("home.pf.period", { k: c.period }))) : null);
}

function laneCell(row, scale) {
  const lane = h("div", { class: "gv-c gv-lane" });
  if (!scale || row.time.state === "NO_DATES") {
    lane.append(h("span", { class: "gv-empty" }, t("home.pf.noDatesLong")));
    return lane;
  }
  const left = scale.pct(dayNum(row.start_date));
  const width = scale.pct(dayNum(row.end_date)) - left;
  const late = row.time.state === "PAST_END";
  const bar = setVars(h("span", { class: `gv-bar${late ? " late" : ""}` }, setVars(h("span", { class: "gv-done" }), { "--w": clamp(row.time.pct ?? 0) })), { "--l": left, "--w": width });
  const toRight = left + width > 72;          // thanh nằm sát mép phải thì ghi ngày căn phải để không tràn
  const dates = setVars(h("span", { class: `gv-dates${toRight ? " r" : ""}` }, `${date(row.start_date)} – ${date(row.end_date)}`), toRight ? { "--r": 100 - (left + width) } : { "--l": left });
  lane.append(bar, dates);
  return lane;
}

function axisHead(scale) {
  const axis = h("div", { class: "gv-c gv-h gv-axis", "aria-hidden": "true" });
  if (!scale) return axis;
  axis.append(...scale.ticks.map((tick) => setVars(h("span", { class: "gv-tick" }, tick.label), { "--x": tick.pct })),
    setVars(h("span", { class: "gv-now-lbl" }, t("home.pf.today")), { "--x": scale.today }));
  return axis;
}

function ganttView(data, { onOpen = null } = {}) {
  const scale = ganttScale(data.projects, data.today);
  const names = data.level_names;
  const n = data.projects.length;
  const grid = h("div", { class: `gv${onOpen ? "" : " gv-static"}` });
  const headName = h("div", { class: "gv-c gv-h gv-name" }, t("home.pf.colProject"));
  const headScore = h("div", { class: "gv-c gv-h gv-assess" }, t("home.pf.colAssess"));
  grid.append(headName, axisHead(scale), headScore);
  if (scale) {
    // Hai lớp phủ cùng cột thời gian: lưới tháng nằm dưới thanh, vạch hôm nay nằm trên thanh.
    const plot = h("div", { class: "gv-plot", "aria-hidden": "true" }, ...scale.ticks.map((tick) => setVars(h("span", { class: "gv-line" }), { "--x": tick.pct })));
    const nowLayer = h("div", { class: "gv-plot gv-top", "aria-hidden": "true" }, setVars(h("span", { class: "gv-now" }), { "--x": scale.today }));
    for (const layer of [plot, nowLayer]) layer.style.gridRow = `2 / span ${n}`;
    grid.append(plot, nowLayer);
  }
  data.projects.forEach((row, i) => {
    const label = [`${t("home.pf.time")}: ${row.time.pct == null ? t("home.pf.noDates") : pct(row.time.pct)}`];
    if (row.cost) label.push(`${t("home.pf.cost")}: ${row.cost.ac_pct == null ? t("home.pf.zeroBudget") : pct(row.cost.ac_pct)}, ${names[row.cost.level]}`);
    const name = h("div", { class: "gv-c gv-name" },
      onOpen ? h("button", { type: "button", class: "pf-open", "aria-label": t("home.pf.open", { code: row.code, name: row.name }), onclick: () => onOpen(row) }, row.code) : h("strong", { class: "gv-code" }, row.code),
      h("span", { class: "gv-nm" }, row.name));
    const lane = laneCell(row, scale);
    lane.setAttribute("role", "img");
    lane.setAttribute("aria-label", label.join("; "));
    const score = h("div", { class: "gv-c gv-scorecell" }, scoreCell(row, names));
    const cells = [name, lane, score];
    cells.forEach((el, k) => {
      el.classList.add("gv-row-cell");
      el.style.gridRow = String(i + 2);
      el.style.gridColumn = String(k + 1);
      el.addEventListener("pointerenter", () => cells.forEach((c) => c.classList.add("is-hover")));
      el.addEventListener("pointerleave", () => cells.forEach((c) => c.classList.remove("is-hover")));
      if (onOpen) el.addEventListener("click", (e) => { if (!e.target.closest("button")) onOpen(row); });
    });
    grid.append(...cells);
  });
  return h("div", {}, h("div", { class: "gv-scroll" }, grid), h("p", { class: "pf-legend muted small" }, t("home.pf.legend")));
}

// ------------------------------------------------------------------ khối tổng

const STORE = "ccm.pfview";
const readView = () => { try { return localStorage.getItem(STORE) === "gantt" ? "gantt" : "column"; } catch (error) { return "column"; } };
const saveView = (v) => { try { localStorage.setItem(STORE, v); } catch (error) { /* trình duyệt chặn lưu: bỏ qua */ } };

/** Khối tiến độ: tiêu đề, mốc số liệu, nút đổi cách xem, biểu đồ. `onOpen(row)` mở dự án. */
export function progressPanel(data, { onOpen = null, title = t("home.pf.progressTitle"), lead = t("home.pf.progressLead"), gantt = true, compact = false } = {}) {
  const body = h("div", { class: "pc-body" });
  const buttons = {};
  let view = gantt ? readView() : "column";

  function paint() {
    for (const [k, b] of Object.entries(buttons)) { b.setAttribute("aria-pressed", String(k === view)); b.classList.toggle("primary", k === view); }
    if (!data.projects.some(hasData)) {
      body.replaceChildren(emptyState({ title: t("home.pf.noProgress"), hint: t("home.pf.noProgressHint"), iconName: "info" }));
      return;
    }
    const single = data.projects.length === 1;   // một dòng: thẻ đo lớn thay cho cụm ba cột mảnh trong khung rộng
    const note = single ? (data.projects[0].total ? t("home.pf.totalMeterNote") : t("home.pf.meterNote")) : data.projects.some((r) => r.total) ? t("home.pf.totalNote") : t("home.pf.columnNote");
    body.replaceChildren(
      view === "column" ? h("div", {}, single ? null : legend(), single ? meterView(data) : columnChart(data, { onOpen }), h("p", { class: "pf-legend muted small" }, note), hiddenTable(data.projects))
        : ganttView(data, { onOpen }));
  }
  const toggle = (key, text) => {
    buttons[key] = h("button", { type: "button", class: "cb-btn sm", "aria-pressed": "false", onclick: () => { view = key; saveView(key); paint(); } }, text);
    return buttons[key];
  };
  const head = h("div", { class: "pc-head" },
    h("div", {}, h("h2", { class: "pc-title", id: "pc-title" }, title),
      h("p", { class: "muted small" }, lead, " ", t("home.pf.asOf", { date: date(data.today) }))),
    gantt ? h("div", { class: "pc-toggle", role: "group", "aria-label": t("home.pf.viewLabel") }, toggle("column", t("home.pf.viewColumn")), toggle("gantt", t("home.pf.viewGantt"))) : null);
  paint();
  return h("section", { class: `pc-card${compact ? " pc-compact" : ""}`, "aria-labelledby": "pc-title" }, head, body);
}
