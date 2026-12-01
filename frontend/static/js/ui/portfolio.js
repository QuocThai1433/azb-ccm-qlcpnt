// Bảng báo cáo tổng các dự án ở trang chủ (spec 020): mã, tên, tổng giá trị, bắt đầu, kết thúc, cập nhật, đánh giá tiến độ.
// Dữ liệu từ /dashboard/portfolio. Đánh giá tiến độ vẽ hai thanh cùng thang 0–100 %: thời gian đã qua và chi phí thực tế
// (vạch đánh dấu là kế hoạch luỹ kế); nhãn Ổn / Chú ý / Vượt lấy từ máy chủ (cùng công thức với B4).
import { h } from "../dom.js";
import { date, datetime, money, moneyWords, number } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { dataTable } from "./table.js";

const LEVEL_KIND = { ON: "ok", CHU_Y: "warn", VUOT: "bad" };
const pct = (v) => `${number(v, 1)}%`;

/** Một thanh: nhãn trái, thanh giữa, số phải. `mark` là vạch đánh dấu (kế hoạch), `tone` quyết định màu. */
function bar({ label, value, text, tone, mark = null }) {
  const fill = h("span", { class: `pf-fill ${tone}` });
  fill.style.setProperty("--w", `${Math.max(0, Math.min(100, value ?? 0))}%`);
  const track = h("span", { class: "pf-track" }, value == null ? null : fill);
  if (mark != null) {
    const tick = h("span", { class: "pf-mark", title: t("home.pf.planMark", { pct: pct(mark) }) });
    tick.style.setProperty("--x", `${Math.max(0, Math.min(100, mark))}%`);
    track.append(tick);
  }
  return h("div", { class: "pf-line" }, h("span", { class: "pf-lbl" }, label), track, h("span", { class: "pf-val" }, text));
}

function timeBar(row) {
  const { state, pct: value } = row.time;
  if (state === "NO_DATES") return h("div", { class: "pf-line" }, h("span", { class: "pf-lbl" }, t("home.pf.time")), h("span", { class: "pf-note" }, t("home.pf.noDates")));
  const text = state === "NOT_STARTED" ? t("home.pf.notStarted") : state === "PAST_END" ? t("home.pf.pastEnd") : pct(value);
  return bar({ label: t("home.pf.time"), value, text, tone: state === "PAST_END" ? "bad" : "info" });
}

function costBar(row) {
  const c = row.cost;
  if (!c) {
    const note = row.cost_note === "NO_REPORT" ? t("home.pf.noReport") : t("home.pf.seeB4");
    return h("div", { class: "pf-line" }, h("span", { class: "pf-lbl" }, t("home.pf.cost")), h("span", { class: "pf-note" }, note));
  }
  if (c.ac_pct == null) return h("div", { class: "pf-line" }, h("span", { class: "pf-lbl" }, t("home.pf.cost")), h("span", { class: "pf-note" }, t("home.pf.zeroBudget")));
  return bar({ label: t("home.pf.cost"), value: c.ac_pct, text: pct(c.ac_pct), tone: LEVEL_KIND[c.level], mark: c.pv_pct });
}

function progressCell(row, levelNames) {
  const parts = [`${t("home.pf.time")}: ${row.time.pct == null ? t("home.pf.noDates") : pct(row.time.pct)}`];
  if (row.cost) parts.push(`${t("home.pf.cost")}: ${row.cost.ac_pct == null ? t("home.pf.zeroBudget") : pct(row.cost.ac_pct)}, ${levelNames[row.cost.level]}`);
  return h("div", { class: "pf-prog", role: "img", "aria-label": parts.join("; ") },
    timeBar(row), costBar(row),
    row.cost ? h("div", { class: "pf-level" }, badge(LEVEL_KIND[row.cost.level], levelNames[row.cost.level]),
      h("span", { class: "pf-period muted small" }, t("home.pf.period", { k: row.cost.period }))) : null);
}

function valueCell(row) {
  if (row.value == null) return h("span", { class: "muted", title: t("home.pf.noValueHint") }, "—");
  if (!row.has_contract) return h("span", { class: "muted" }, t("home.pf.noContract"));
  return h("span", { title: money(row.value) }, moneyWords(row.value));
}

/** `onOpen(row)` được gọi khi bấm dòng hoặc nút ở cột Mã. */
export function portfolioTable(data, { onOpen, currentId = null }) {
  const names = data.level_names;
  const open = (row) => h("button", { type: "button", class: "pf-open", "aria-label": t("home.pf.open", { code: row.code, name: row.name }), onclick: () => onOpen(row) }, row.code);
  return dataTable({
    caption: t("home.pf.title"),
    rows: data.projects,
    stickyFirst: true,
    rowClass: (row) => (row.project_id === currentId ? "is-current" : ""),
    onRowClick: onOpen,
    empty: { title: t("home.noProjects"), hint: t("home.noProjectsHint"), iconName: "folder" },
    columns: [
      { key: "code", label: t("home.colCode"), sortable: true, render: open },
      { key: "name", label: t("home.colName"), sortable: true, className: "pf-name" },
      { key: "value", label: t("home.pf.colValue"), sortable: true, align: "right", render: valueCell, sortValue: (r) => r.value },
      { key: "start_date", label: t("home.pf.colStart"), sortable: true, render: (r) => (r.start_date ? date(r.start_date) : h("span", { class: "muted" }, "—")) },
      { key: "end_date", label: t("home.pf.colEnd"), sortable: true, render: (r) => (r.end_date ? date(r.end_date) : h("span", { class: "muted" }, "—")) },
      { key: "updated_at", label: t("home.pf.colUpdated"), sortable: true, render: (r) => (r.updated_at ? h("span", { title: t("home.pf.movedTip", { from: date(r.moved_from), reason: r.moved_reason || "" }) }, datetime(r.updated_at)) : h("span", { class: "muted" }, "—")) },
      { key: "progress", label: t("home.pf.colProgress"), render: (r) => progressCell(r, names), className: "pf-col-prog" },
    ],
  });
}
