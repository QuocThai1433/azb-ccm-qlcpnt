// Khối đầu Trang chủ (03/12/2026, thiết kế lại cho Tổng Giám đốc và phòng CCM):
//   - "Thước tiến độ": MỘT trục 0–100 % có ba mốc (thời gian đã qua, kế hoạch luỹ kế, chi phí thực tế) và vùng chênh giữa kế hoạch
//     với thực tế, kèm số lớn và câu kết luận. Thay cụm ba thẻ đo giống hệt nhau.
//   - "Cần chú ý": việc chờ tôi, NCR quá hạn, sức khoẻ ngân sách của các dự án.
// Chỉ đổi cách trình bày: số liệu lấy từ /dashboard/portfolio và /dashboard/overview, công thức gộp là `totalRow()` có sẵn.
// Mọi chữ lấy từ dữ liệu đưa vào bằng textContent (hàm `h`), không dùng innerHTML.
import { h, icon } from "../dom.js";
import { date, moneyWords, number } from "../fmt.js";
import { t } from "../texts.js";
import { countDecimal, countUp } from "./motion.js";
import { paceText } from "./portfolio-progress.js";
import { emptyState } from "./states.js";

const pct = (v) => `${number(v, 1)}%`;
const clamp = (v) => Math.max(0, Math.min(100, v));

export const LEVELS = [["ON", "ok"], ["CHU_Y", "warn"], ["VUOT", "bad"]];

// ------------------------------------------------------------------ hàm thuần (có test ở tests/js/home-hero.test.mjs)

/** Đếm số dự án theo mức Ổn / Chú ý / Vượt của báo cáo kỳ chốt mới nhất. `NONE` = có quyền xem nhưng chưa chốt kỳ.
 *  Dự án người xem không có quyền xem chi phí (`cost_note` = NO_RIGHT) không đếm: không biết thì không kết luận. */
export function tallyLevels(projects) {
  const out = { ON: 0, CHU_Y: 0, VUOT: 0, NONE: 0 };
  for (const p of projects) {
    if (p.cost && p.cost.level in out) out[p.cost.level] += 1;
    else if (!p.cost && p.cost_note === "NO_REPORT") out.NONE += 1;
  }
  return out;
}

/** Tổng NCR đang mở và quá hạn từ các phần tử của /dashboard/overview. */
export function ncrTotals(rows) {
  return rows.reduce((a, p) => ({ open: a.open + p.open_ncr, overdue: a.overdue + p.overdue_ncr }), { open: 0, overdue: 0 });
}

/** Tổng giá trị hợp đồng của các dự án đã có hợp đồng và người xem được xem giá trị.
 *  `hidden`: số dự án không có quyền xem giá trị (không cộng). Dự án chưa có hợp đồng không cộng và không tính vào `known`. */
export function sumValue(projects) {
  let total = 0, hidden = 0, known = 0;
  for (const p of projects) {
    if (p.value == null) hidden += 1;
    else if (p.has_contract !== false) { total += p.value; known += 1; }
  }
  return { total, hidden, known };
}

/** Dòng ngữ cảnh dưới lời chào: "12 dự án · Tổng giá trị 1.250 tỷ (chưa gồm 2 dự án không có quyền xem)". */
export function contextText(projects) {
  if (!projects.length) return "";
  const parts = [t("home.hm.count", { n: projects.length })];
  const { total, hidden, known } = sumValue(projects);
  if (known > 0) parts.push(t("home.hm.value", { v: moneyWords(total) }) + (hidden ? ` ${t("home.hm.valueHidden", { k: hidden })}` : ""));
  return parts.join(" · ");
}

/** Trục thước: 100 % là mốc, vượt 100 % thì dài thêm theo bậc 25 để mốc không rơi khỏi trục. */
export function rulerTop(values) {
  const max = Math.max(100, ...values.filter((v) => v != null));
  return Math.ceil(max / 25) * 25;
}

// ------------------------------------------------------------------ thước tiến độ

/** Ba mốc, thứ tự cố định; hình khác nhau (vòng, thoi, vuông) để không chỉ dựa vào màu. */
const MARKS = [
  { key: "time", cls: "s1", shape: "ring", name: () => t("home.pf.sTime"), value: (r) => (r.time.state === "NO_DATES" ? null : r.time.pct) },
  { key: "plan", cls: "s2", shape: "diamond", name: () => t("home.pf.sPlan"), value: (r) => (r.cost ? r.cost.pv_pct : null) },
  { key: "cost", cls: "s3", shape: "square", name: () => t("home.pf.sCost"), value: (r) => (r.cost ? r.cost.ac_pct : null) },
];

function atPct(el, vars) {
  for (const [k, v] of Object.entries(vars)) el.style.setProperty(k, `${v}%`);
  return el;
}

function ruler(values) {
  const top = rulerTop(values);
  const x = (v) => (clamp((v / top) * 100));
  const track = h("div", { class: "rl-track" });
  const [, plan, cost] = values;

  if (plan != null && cost != null && plan !== cost) {
    track.append(atPct(h("span", { class: `rl-gap ${cost > plan ? "above" : "below"}` }), { "--l": x(Math.min(plan, cost)), "--w": x(Math.abs(cost - plan)) }));
  }
  if (top > 100) track.append(atPct(h("span", { class: "rl-ref" }), { "--x": x(100) }));
  MARKS.forEach((m, i) => {
    if (values[i] == null) return;
    track.append(atPct(h("span", { class: `rl-lane ${m.cls}` }, h("span", { class: `rl-mk ${m.shape}` })), { "--x": x(values[i]) }));
  });

  const ticks = h("div", { class: "rl-ticks" });
  for (let v = 0; v <= top; v += 25) ticks.append(atPct(h("span", { class: "rl-tick" }, `${v}%`), { "--x": x(v) }));
  return h("div", { class: "rl", "aria-hidden": "true" }, track, ticks);   // giá trị đã có đủ chữ ở danh sách bên dưới nên thước ẩn với trình đọc màn hình
}

function readouts(row, values) {
  return h("ul", { class: "rl-read" }, MARKS.map((m, i) => h("li", { class: m.cls },
    h("span", { class: `rl-key ${m.shape} ${m.cls}`, "aria-hidden": "true" }),
    h("div", {}, h("span", { class: "rl-name" }, m.name()), h("strong", { class: "rl-val" }, values[i] == null ? "—" : pct(values[i])),
      values[i] == null ? h("span", { class: "rl-why" }, m.key === "time" ? t("home.pf.noDates") : t("home.pf.noReportShort")) : null))));
}

/** Hộp hero. `row` là dòng gộp từ `totalRow()`; `rightsHidden`: người xem không được xem chi phí của dự án nào. */
export function heroPanel(row, { today, rightsHidden = false } = {}) {
  const values = MARKS.map((m) => m.value(row));
  const title = h("h2", { class: "hm-q", id: "hm-title" }, t("home.hm.title"));
  if (values.every((v) => v == null)) {
    return h("section", { class: "hm-hero", "aria-labelledby": "hm-title" }, title,
      emptyState({ title: t("home.pf.noProgress"), hint: t("home.pf.noProgressHint"), iconName: "info" }));
  }

  const useCost = values[2] != null;
  const big = useCost ? values[2] : values[0];
  const num = h("span", { class: "hm-num" }, "0");
  countDecimal(num, big, (v) => number(v, 1));
  const pace = paceText(row);
  const diff = row.cost && row.cost.ac_pct != null && row.cost.pv_pct != null ? row.cost.ac_pct - row.cost.pv_pct : null;
  const tone = diff == null ? "even" : Math.abs(diff) < 0.5 ? "even" : diff < 0 ? "below" : "above";
  const iconName = { even: "info", below: "check", above: "alert" }[tone];
  const sentence = pace || (rightsHidden ? t("home.hm.noRight") : t("home.hm.noCost"));

  const foot = [t("home.pf.asOf", { date: date(today) })];
  if (row.cost && row.total) foot.push(t("home.pf.totalCost", { k: row.cost.reports, n: row.count }));

  return h("section", { class: "hm-hero", "aria-labelledby": "hm-title" },
    title,
    h("div", { class: "hm-top" },
      h("div", {}, h("p", { class: "hm-figure" }, num, h("small", {}, "%")), h("p", { class: "hm-numlabel" }, useCost ? t("home.hm.costLabel") : t("home.hm.timeLabel"))),
      h("p", { class: `hm-pace ${tone}` }, icon(iconName, 20), h("span", {}, sentence))),
    ruler(values),
    readouts(row, values),
    h("p", { class: "hm-foot muted small" }, foot.join(" ")));
}

// ------------------------------------------------------------------ cần chú ý

function attnRow({ iconName, label, value, sub = null, tone = "", href = null, index }) {
  const num = h("span", { class: "hm-n" }, "0");
  countUp(num, value);
  const body = [h("span", { class: "hm-ic" }, icon(iconName, 18)), h("span", { class: "hm-label" }, label), num, sub ? h("span", { class: "hm-sub" }, sub) : null];
  const el = href ? h("a", { class: `hm-row ${tone}`, href }, ...body) : h("div", { class: `hm-row ${tone}` }, ...body);
  el.style.setProperty("--i", String(index));
  return h("li", {}, el);
}

function healthBlock(tally, levelNames) {
  const total = tally.ON + tally.CHU_Y + tally.VUOT + tally.NONE;
  if (!total) return null;                        // không dự án nào có số liệu hay chờ chốt kỳ (ví dụ không có quyền xem chi phí): không kết luận
  const segs = [...LEVELS.map(([key, kind]) => [kind, tally[key], levelNames[key]]), ["none", tally.NONE, t("home.hm.noPeriod")]].filter(([, n]) => n > 0);
  const label = segs.map(([, n, name]) => `${name}: ${n}`).join(", ");
  const bar = h("div", { class: "hm-bar", role: "img", "aria-label": `${t("home.hm.healthTitle")}. ${label}` },
    segs.map(([kind, n]) => { const s = h("span", { class: `hm-seg ${kind}` }); s.style.setProperty("--n", String(n)); return s; }));
  return h("div", { class: "hm-health" },
    h("h3", {}, t("home.hm.healthTitle")), bar,
    h("ul", { class: "hm-legend" }, segs.map(([kind, n, name]) => h("li", {}, h("span", { class: `hm-sw ${kind}`, "aria-hidden": "true" }), h("strong", {}, String(n)), name))),
    h("p", { class: "muted small hm-health-note" }, t("home.hm.healthNote")));
}

/** `ncr`: { open, overdue } hoặc null (người xem không có quyền xem báo cáo thì không có hàng NCR). */
export function attentionPanel({ inbox, inboxHref, ncr, tally, levelNames }) {
  const rows = [attnRow({
    iconName: "inbox", label: t("home.statInbox"), value: inbox, tone: inbox ? "hot" : "", href: inboxHref, index: 0,
    sub: inbox ? t("home.hm.inboxOpen") : t("home.hm.inboxNone"),
  })];
  if (ncr) {
    rows.push(attnRow({
      iconName: ncr.overdue ? "alert" : "info", label: t("home.hm.ncrLate"), value: ncr.overdue, tone: ncr.overdue ? "late" : "", index: 1,
      sub: ncr.open ? t("home.hm.ncrOpen", { n: ncr.open }) : t("home.hm.ncrNone"),
    }));
  }
  return h("section", { class: "hm-attn", "aria-labelledby": "hm-attn-title" },
    h("h2", { id: "hm-attn-title" }, t("home.hm.attnTitle")),
    h("ul", { class: "hm-list" }, rows),
    healthBlock(tally, levelNames));
}
