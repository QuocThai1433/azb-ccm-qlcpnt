// "Thước tiến độ" dùng chung (03/12/2026): một trục 0–100 % có các mốc thời gian đã qua, kế hoạch luỹ kế, chi phí thực tế và vùng tô
// giữa kế hoạch với thực tế, kèm số lớn, câu kết luận và danh sách giá trị. Dùng ở Trang chủ (dòng gộp), Thông tin dự án (một dự án)
// và B4 (chỉ hai mốc kế hoạch, thực tế). Chỉ đổi cách trình bày: số liệu là các trường có sẵn của /dashboard/portfolio.
// Mọi chữ lấy từ dữ liệu đưa vào bằng textContent (hàm `h`), không dùng innerHTML.
import { h, icon } from "../dom.js";
import { date, number } from "../fmt.js";
import { t } from "../texts.js";
import { countDecimal } from "./motion.js";

const pct = (v) => `${number(v, 1)}%`;
const clamp = (v) => Math.max(0, Math.min(100, v));

/** Trục thước: 100 % là mốc, vượt 100 % thì dài thêm theo bậc 25 để mốc không rơi khỏi trục. */
export function rulerTop(values) {
  const max = Math.max(100, ...values.filter((v) => v != null));
  return Math.ceil(max / 25) * 25;
}

/** Ba mốc, thứ tự cố định; hình khác nhau (vòng rỗng, vạch đứng, chấm đặc) để không chỉ dựa vào màu. */
export const MARKS = [
  { key: "time", cls: "s1", shape: "ring", name: () => t("home.pf.sTime"), value: (r) => (r.time.state === "NO_DATES" ? null : r.time.pct) },
  { key: "plan", cls: "s2", shape: "bar", name: () => t("home.pf.sPlan"), value: (r) => (r.cost ? r.cost.pv_pct : null) },
  { key: "cost", cls: "s3", shape: "dot", name: () => t("home.pf.sCost"), value: (r) => (r.cost ? r.cost.ac_pct : null) },
];

/** Lý do thiếu số chi phí (để người đọc biết vì sao không có mốc). */
export function missingNote(row) {
  if (row.cost) return null;
  return row.cost_note === "NO_REPORT" ? t("home.pf.noReportShort") : t("home.pf.seeB4");
}

/** Câu kết luận: chi phí thực tế đang thấp hơn, sát hay cao hơn kế hoạch luỹ kế (chỉ khi có đủ hai số). */
export function paceText(row) {
  const c = row.cost;
  if (!c || c.ac_pct == null || c.pv_pct == null) return null;
  const diff = Math.round((c.ac_pct - c.pv_pct) * 10) / 10;
  if (Math.abs(diff) < 0.5) return t("home.pf.paceEven");
  return t(diff < 0 ? "home.pf.paceBelow" : "home.pf.paceAbove", { n: number(Math.abs(diff), 1) });
}

function atPct(el, vars) {
  for (const [k, v] of Object.entries(vars)) el.style.setProperty(k, `${v}%`);
  return el;
}

function activeMarks(marks) {
  return MARKS.filter((m) => marks.includes(m.key));
}

/** Có ít nhất một mốc có số để vẽ không. */
export function hasRulerData(row, marks = ["time", "plan", "cost"]) {
  return activeMarks(marks).some((m) => m.value(row) != null);
}

function ruler(active, values) {
  const top = rulerTop(values);
  const x = (v) => clamp((v / top) * 100);
  const byKey = Object.fromEntries(active.map((m, i) => [m.key, values[i]]));
  const track = h("div", { class: "rl-track" });
  const { plan, cost } = byKey;

  if (plan != null && cost != null && plan !== cost) {
    track.append(atPct(h("span", { class: `rl-gap ${cost > plan ? "above" : "below"}` }), { "--l": x(Math.min(plan, cost)), "--w": x(Math.abs(cost - plan)) }));
  }
  if (top > 100) track.append(atPct(h("span", { class: "rl-ref" }), { "--x": x(100) }));
  active.forEach((m, i) => {
    if (values[i] == null) return;
    track.append(atPct(h("span", { class: `rl-lane ${m.cls}` }, h("span", { class: `rl-mk ${m.shape}` })), { "--x": x(values[i]) }));
  });

  const ticks = h("div", { class: "rl-ticks" });
  for (let v = 0; v <= top; v += 25) ticks.append(atPct(h("span", { class: "rl-tick" }, `${v}%`), { "--x": x(v) }));
  return h("div", { class: "rl", "aria-hidden": "true" }, track, ticks);   // giá trị đã có đủ chữ ở danh sách bên dưới nên thước ẩn với trình đọc màn hình
}

/** Dòng chú thích dưới từng giá trị (chỉ khi `captions`): khoảng ngày và hôm nay cho thời gian, cách tính cho kế hoạch và chi phí. */
function captionLines(m, row, today) {
  if (m.key === "time") {
    const state = row.time.state;
    const lines = [];
    if (state === "PAST_END") lines.push(t("home.pf.pastEnd"));
    else if (state === "NOT_STARTED") lines.push(t("home.pf.notStarted"));
    else if (state === "NO_DATES") lines.push(t("home.pf.noDates"));
    else if (row.start_date && row.end_date) lines.push(`${date(row.start_date)} – ${date(row.end_date)}`);
    if (today && state === "RUNNING") lines.push(t("home.pf.todayIs", { date: date(today) }));
    return lines;
  }
  return m.value(row) == null ? [] : [t(m.key === "plan" ? "home.pf.capPlan" : "home.pf.capCost")];
}

function readouts(active, values, row, { captions, today }) {
  return h("ul", { class: "rl-read" }, active.map((m, i) => h("li", { class: m.cls },
    h("span", { class: `rl-key ${m.shape} ${m.cls}`, "aria-hidden": "true" }),
    h("div", {}, h("span", { class: "rl-name" }, m.name()), h("strong", { class: "rl-val" }, values[i] == null ? "—" : pct(values[i])),
      values[i] == null ? h("span", { class: "rl-why" }, m.key === "time" ? t("home.pf.noDates") : (missingNote(row) || t("home.pf.noReportShort"))) : null,
      captions ? captionLines(m, row, today).map((line) => h("span", { class: "rl-cap" }, line)) : null))));
}

/**
 * Khối "số lớn + kết luận + thước + giá trị". `row` có dạng một dòng của /dashboard/portfolio (`time`, `cost`, `cost_note`...).
 * `marks`: mốc nào được vẽ (mặc định cả ba; B4 chỉ có kế hoạch và thực tế). `fallback`: câu thay khi chưa có số chi phí để kết luận.
 * Trả null nếu không có mốc nào có số (nơi gọi tự vẽ trạng thái rỗng).
 */
export function rulerBlock(row, { marks = ["time", "plan", "cost"], captions = false, today = null, fallback = null } = {}) {
  const active = activeMarks(marks);
  const values = active.map((m) => m.value(row));
  if (values.every((v) => v == null)) return null;

  const costIdx = active.findIndex((m) => m.key === "cost");
  const timeIdx = active.findIndex((m) => m.key === "time");
  const useCost = costIdx >= 0 && values[costIdx] != null;
  const big = useCost ? values[costIdx] : values[timeIdx];
  const num = h("span", { class: "hm-num" }, "0");
  countDecimal(num, big, (v) => number(v, 1));

  const c = row.cost;
  const diff = c && c.ac_pct != null && c.pv_pct != null ? c.ac_pct - c.pv_pct : null;
  const tone = diff == null || Math.abs(diff) < 0.5 ? "even" : diff < 0 ? "below" : "above";
  const iconName = diff == null ? "info" : { even: "equal", below: "down", above: "up" }[tone];   // mũi tên lên = chi cao hơn kế hoạch, xuống = thấp hơn
  const sentence = paceText(row) || fallback || t("home.hm.noCost");

  const block = h("div", { class: "rl-block" },
    h("div", { class: "hm-top" },
      h("div", {}, h("p", { class: "hm-figure" }, num, h("small", {}, "%")), h("p", { class: "hm-numlabel" }, useCost ? t("home.hm.costLabel") : t("home.hm.timeLabel"))),
      h("p", { class: `hm-pace ${diff == null ? "none" : tone}` }, icon(iconName, 14), h("span", {}, sentence))),
    ruler(active, values),
    readouts(active, values, row, { captions, today }));
  // Chạy lại số đếm khi khối được hiện lại (băng chuyền ở hero Trang chủ); giá trị cuối luôn đúng.
  block.replay = () => countDecimal(num, big, (v) => number(v, 1));
  return block;
}
