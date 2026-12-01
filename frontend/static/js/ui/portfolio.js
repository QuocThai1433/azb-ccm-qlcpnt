// Bảng báo cáo tổng các dự án ở trang chủ (spec 020): mã, tên, tổng giá trị, bắt đầu, kết thúc, cập nhật và biểu đồ Gantt tiến độ.
// Dữ liệu từ /dashboard/portfolio. Cột Gantt dùng một trục thời gian chung cho mọi dòng (gantt-scale.js) nên so được các dự án với nhau:
//   - thanh lớn: từ ngày bắt đầu đến kết thúc, phần đặc là thời gian đã qua; vạch cam đứng là hôm nay;
//   - thanh mỏng bên dưới cùng độ dài: chi phí thực tế so với ngân sách (0–100 % trải trên chiều dài dự án), vạch đen là kế hoạch luỹ kế,
//     màu theo mức Ổn / Chú ý / Vượt (cùng công thức với B4).
import { h } from "../dom.js";
import { date, datetime, money, moneyWords, number } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { dayNum, ganttScale } from "./gantt-scale.js";
import { dataTable } from "./table.js";

const LEVEL_KIND = { ON: "ok", CHU_Y: "warn", VUOT: "bad" };
const pct = (v) => `${number(v, 1)}%`;
const clamp = (v) => Math.max(0, Math.min(100, v));

function setVars(el, vars) {
  for (const [k, v] of Object.entries(vars)) el.style.setProperty(k, `${v}%`);
  return el;
}

/** Đầu cột: tiêu đề và trục thời gian (nhãn tháng/quý/năm, vạch "Hôm nay"). */
function axisHead(scale) {
  const head = h("div", { class: "gt-head" }, h("span", { class: "gt-title" }, t("home.pf.colProgress")));
  if (!scale) return head;
  const axis = h("div", { class: "gt-axis", "aria-hidden": "true" },
    scale.ticks.map((tick) => setVars(h("span", { class: "gt-tick" }, tick.label), { "--x": tick.pct })),
    setVars(h("span", { class: "gt-now-lbl" }, t("home.pf.today")), { "--x": scale.today }));
  head.append(axis);
  return head;
}

function metaLine(row, levelNames) {
  const { state, pct: tp } = row.time;
  const timeText = state === "NO_DATES" ? t("home.pf.noDates") : state === "NOT_STARTED" ? t("home.pf.notStarted") : state === "PAST_END" ? t("home.pf.pastEnd") : pct(tp);
  const c = row.cost;
  const costText = c ? (c.ac_pct == null ? t("home.pf.zeroBudget") : pct(c.ac_pct)) : (row.cost_note === "NO_REPORT" ? t("home.pf.noReport") : t("home.pf.seeB4"));
  return h("div", { class: "gt-meta" },
    h("span", {}, h("span", { class: "gt-key" }, `${t("home.pf.time")} `), h("strong", { class: state === "PAST_END" ? "late" : "" }, timeText)),
    h("span", {}, h("span", { class: "gt-key" }, `${t("home.pf.cost")} `), h("strong", {}, costText)),
    c ? badge(LEVEL_KIND[c.level], levelNames[c.level]) : null,
    c ? h("span", { class: "gt-key" }, t("home.pf.period", { k: c.period })) : null);
}

function ganttCell(row, scale, levelNames) {
  const label = [`${t("home.pf.time")}: ${row.time.pct == null ? t("home.pf.noDates") : pct(row.time.pct)}`];
  if (row.cost) label.push(`${t("home.pf.cost")}: ${row.cost.ac_pct == null ? t("home.pf.zeroBudget") : pct(row.cost.ac_pct)}, ${levelNames[row.cost.level]}`);
  const cell = h("div", { class: "gt-cell", role: "img", "aria-label": label.join("; ") });
  const track = h("div", { class: "gt-track" });
  if (scale) {
    track.append(setVars(h("span", { class: "gt-now" }), { "--x": scale.today }));
    if (row.time.state !== "NO_DATES") {
      const left = scale.pct(dayNum(row.start_date));
      const width = scale.pct(dayNum(row.end_date)) - left;
      const bar = setVars(h("span", { class: "gt-bar" }, setVars(h("span", { class: `gt-done${row.time.state === "PAST_END" ? " late" : ""}` }), { "--w": clamp(row.time.pct ?? 0) })), { "--l": left, "--w": width });
      bar.title = `${date(row.start_date)} – ${date(row.end_date)}`;
      track.append(bar);
      const c = row.cost;
      if (c && c.ac_pct != null) {
        const cost = setVars(h("span", { class: "gt-cost" }, setVars(h("span", { class: `gt-cfill ${LEVEL_KIND[c.level]}` }), { "--w": clamp(c.ac_pct) })), { "--l": left, "--w": width });
        if (c.pv_pct != null) cost.append(setVars(h("span", { class: "gt-pv", title: t("home.pf.planMark", { pct: pct(c.pv_pct) }) }), { "--x": clamp(c.pv_pct) }));
        cost.title = `${t("home.pf.cost")}: ${pct(c.ac_pct)}`;
        track.append(cost);
      }
    }
  }
  cell.append(track, metaLine(row, levelNames));
  return cell;
}

function valueCell(row) {
  if (row.value == null) return h("span", { class: "muted", title: t("home.pf.noValueHint") }, "—");
  if (!row.has_contract) return h("span", { class: "muted" }, t("home.pf.noContract"));
  return h("span", { title: money(row.value) }, moneyWords(row.value));
}

const dateOrDash = (iso) => (iso ? date(iso) : h("span", { class: "muted" }, "—"));

/** `onOpen(row)` được gọi khi bấm dòng hoặc nút ở cột Mã. */
export function portfolioTable(data, { onOpen, currentId = null }) {
  const names = data.level_names;
  const scale = ganttScale(data.projects, data.today);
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
      { key: "start_date", label: t("home.pf.colStart"), sortable: true, render: (r) => dateOrDash(r.start_date) },
      { key: "end_date", label: t("home.pf.colEnd"), sortable: true, render: (r) => dateOrDash(r.end_date) },
      { key: "updated_at", label: t("home.pf.colUpdated"), sortable: true, render: (r) => h("span", { title: datetime(r.updated_at) }, date(r.updated_at)) },
      { key: "gantt", label: axisHead(scale), render: (r) => ganttCell(r, scale, names), className: "gt-col" },
    ],
  });
}
