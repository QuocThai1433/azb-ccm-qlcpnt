// Khối đầu Trang chủ (03/12/2026, thiết kế lại cho Tổng Giám đốc và phòng CCM):
//   - Hero "Chi phí đã đi nhanh hơn kế hoạch chưa?": số lớn, câu kết luận và thước tiến độ (ui/progress-ruler.js).
//   - "Cần chú ý": việc chờ tôi, NCR quá hạn, sức khoẻ ngân sách của các dự án.
// Chỉ đổi cách trình bày: số liệu lấy từ /dashboard/portfolio và /dashboard/overview, công thức gộp là `totalRow()` có sẵn.
// Mọi chữ lấy từ dữ liệu đưa vào bằng textContent (hàm `h`), không dùng innerHTML.
import { h, icon } from "../dom.js";
import { date, moneyWords } from "../fmt.js";
import { t } from "../texts.js";
import { canUse3d, enable3d, prefersOn, savePref } from "./home-3d.js";
import { countUp } from "./motion.js";
import { hasRulerData, rulerBlock } from "./progress-ruler.js";
import { emptyState } from "./states.js";

export { rulerTop } from "./progress-ruler.js";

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

// ------------------------------------------------------------------ hero

/** Hộp hero. `row` là dòng gộp từ `totalRow()`; `rightsHidden`: người xem không được xem chi phí của dự án nào. */
export function heroPanel(row, { today, rightsHidden = false } = {}) {
  const title = h("h2", { class: "hm-q", id: "hm-title" }, t("home.hm.title"));
  if (!hasRulerData(row)) {
    return h("section", { class: "hm-hero", "aria-labelledby": "hm-title" }, h("div", { class: "hm-qrow" }, title),
      emptyState({ title: t("home.pf.noProgress"), hint: t("home.pf.noProgressHint"), iconName: "info" }));
  }
  const foot = [t("home.pf.asOf", { date: date(today) })];
  if (row.cost && row.total) foot.push(t("home.pf.totalCost", { k: row.cost.reports, n: row.count }));
  const block = rulerBlock(row, { fallback: rightsHidden ? t("home.hm.noRight") : t("home.hm.noCost") });
  const toggle = canUse3d() ? h("button", { type: "button", class: "cb-btn sm hm-3d" }) : null;
  const section = h("section", { class: "hm-hero", "aria-labelledby": "hm-title" },
    h("div", { class: "hm-qrow" }, title, toggle),
    block,
    h("p", { class: "hm-foot muted small" }, foot.join(" ")));

  // Cảnh 3D (ui/home-3d.js) nâng thước phẳng lên 3D khi máy dùng được và người dùng chưa tắt; nút bên phải bật/tắt và nhớ lựa chọn.
  if (toggle) {
    const rl = block.querySelector(".rl");
    let handle = null, starting = false;
    const label = () => { toggle.textContent = handle || starting ? t("home.hm.off3d") : t("home.hm.on3d"); };
    const start = async () => {
      if (handle || starting) return;
      starting = true; label();
      handle = await enable3d(rl, block.rulerModel, section);
      starting = false; label();
    };
    const stop = () => { if (handle) { handle.destroy(); handle = null; } label(); };
    toggle.addEventListener("click", () => { const on = !(handle || starting); savePref(on); if (on) start(); else stop(); });
    label();
    if (prefersOn()) start();
  }
  return section;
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

/** Thanh phân đoạn Ổn / Chú ý / Vượt (và "chưa chốt kỳ" nếu `tally.NONE`) kèm chú giải. Dùng ở Trang chủ (đếm dự án) và B4 (đếm mã chi phí).
 *  `title`/`note` = null thì bỏ dòng đó. Trả null nếu không có gì để đếm. */
export function healthBlock(tally, levelNames, { title = t("home.hm.healthTitle"), note = t("home.hm.healthNote") } = {}) {
  const total = tally.ON + tally.CHU_Y + tally.VUOT + (tally.NONE || 0);
  if (!total) return null;                        // không có gì để đếm (ví dụ không có quyền xem chi phí): không kết luận
  const segs = [...LEVELS.map(([key, kind]) => [kind, tally[key], levelNames[key]]), ["none", tally.NONE || 0, t("home.hm.noPeriod")]].filter(([, n]) => n > 0);
  const label = segs.map(([, n, name]) => `${name}: ${n}`).join(", ");
  const bar = h("div", { class: "hm-bar", role: "img", "aria-label": `${title || ""}${title ? ". " : ""}${label}` },
    segs.map(([kind, n]) => { const s = h("span", { class: `hm-seg ${kind}` }); s.style.setProperty("--n", String(n)); return s; }));
  return h("div", { class: "hm-health" },
    title ? h("h3", {}, title) : null, bar,
    h("ul", { class: "hm-legend" }, segs.map(([kind, n, name]) => h("li", {}, h("span", { class: `hm-sw ${kind}`, "aria-hidden": "true" }), h("strong", {}, String(n)), name))),
    note ? h("p", { class: "muted small hm-health-note" }, note) : null);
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
