// Bảng báo cáo tổng các dự án ở trang chủ (spec 020): mã, tên, tổng giá trị, bắt đầu, kết thúc, cập nhật.
// Tiến độ (biểu đồ cột, Gantt) nằm ở khối riêng bên dưới: ui/portfolio-progress.js. Dữ liệu từ /dashboard/portfolio.
import { h } from "../dom.js";
import { date, money, moneyWords } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { dataTable } from "./table.js";

const STATUS_KIND = { BAN_GIAO: "info", LAP_NGAN_SACH: "info", LAP_KE_HOACH: "info", THUC_HIEN: "ok", DONG: "warn" };

/** Dự án đã kết thúc = đã đóng ở B7 (trạng thái DONG); mọi trạng thái còn lại là đang hoạt động. */
export const isFinished = (row) => row.status === "DONG";

function valueCell(row) {
  if (row.value == null) return h("span", { class: "muted", title: t("home.pf.noValueHint") }, "—");
  if (!row.has_contract) return h("span", { class: "muted" }, t("home.pf.noContract"));
  return h("span", { title: money(row.value) }, moneyWords(row.value));
}

const dateOrDash = (iso) => (iso ? date(iso) : h("span", { class: "muted" }, "—"));

/** `onOpen(row)` được gọi khi bấm dòng hoặc nút ở cột Mã. */
/** Ô "So với hợp đồng": so ngày hoàn thành hiện tại với ngày chốt hợp đồng. Sớm hơn = chip xanh "Vượt tiến độ N ngày",
 *  muộn hơn = chip cam "Trễ tiến độ N ngày" (kèm lý do dời nếu có); đúng hạn hoặc thiếu ngày thì "—". Không hiện ngày. */
function scheduleCell(r) {
  const d = r.schedule_days;
  if (!d) return h("span", { class: "muted" }, "—");
  const n = Math.abs(d);
  let tip = t("home.pf.scheduleTip", { base: date(r.end_baseline), to: date(r.end_date) });
  if (d < 0 && r.moved_reason) tip += t("home.pf.scheduleReason", { reason: r.moved_reason });
  return h("span", { class: d > 0 ? "pf-moved ahead" : "pf-moved", title: tip }, t(d > 0 ? "home.pf.ahead" : "home.pf.late", { n }));
}

const LEVELS = [["ON", "ok"], ["CHU_Y", "warn"], ["VUOT", "bad"]];

/** Ô "Tình hình" (gộp từ thẻ dự án cũ, 02/12/2026): thanh Ổn/Chú ý/Vượt của báo cáo kỳ chốt mới nhất, kỳ, NCR.
 *  Có chữ kèm chấm màu để người mù màu vẫn đọc được. `info` là một phần tử của /dashboard/overview. */
function healthCell(info, levelNames) {
  if (!info) return h("span", { class: "muted" }, "—");
  const total = LEVELS.reduce((s, [key]) => s + (info.counts[key] || 0), 0);
  const ncr = info.open_ncr
    ? h("span", { class: info.overdue_ncr ? "proj-ncr late" : "proj-ncr" }, t("home.pf.ncrCell", { n: info.open_ncr }) + (info.overdue_ncr ? t("home.pf.ncrLate", { n: info.overdue_ncr }) : ""))
    : null;
  if (!total) return h("div", { class: "pf-health" }, h("span", { class: "muted small" }, t("home.pf.noReport")), ncr);
  const seg = (kind, n) => { const el = h("span", { class: `seg ${kind}` }); el.style.setProperty("--w", `${(n / total) * 100}%`); return el; };
  const label = LEVELS.map(([key]) => `${levelNames[key]}: ${info.counts[key] || 0}`).join(", ");
  return h("div", { class: "pf-health" },
    h("div", { class: "proj-health" }, h("div", { class: "bar", role: "img", "aria-label": label }, ...LEVELS.map(([key, kind]) => (info.counts[key] ? seg(kind, info.counts[key]) : null)))),
    h("div", { class: "pf-lv-row small" },
      ...LEVELS.filter(([key]) => info.counts[key]).map(([key, kind]) => h("span", { class: "pf-lv" }, h("span", { class: `dot ${kind}`, "aria-hidden": "true" }), `${info.counts[key]} ${levelNames[key]}`)),
      info.last_period ? h("span", { class: "muted" }, t("home.pf.period", { k: info.last_period })) : null),
    ncr);
}

/** `overview`: Map project_id → số liệu tổng hợp (có thể rỗng nếu người xem không có quyền xem báo cáo: ẩn cột Tình hình). */
export function portfolioTable(data, { onOpen, currentId = null, overview = null }) {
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
      { key: "status", label: t("home.pf.colStatus"), sortable: true, render: (r) => badge(STATUS_KIND[r.status] || "neutral", r.status_name || r.status), sortValue: (r) => r.status_name },
      { key: "value", label: t("home.pf.colValue"), sortable: true, align: "right", render: valueCell, sortValue: (r) => r.value },
      { key: "start_date", label: t("home.pf.colStart"), sortable: true, render: (r) => dateOrDash(r.start_date) },
      { key: "end_date", label: t("home.pf.colEnd"), sortable: true, render: (r) => dateOrDash(r.end_date) },
      { key: "schedule_days", label: t("home.pf.colUpdated"), sortable: true, render: scheduleCell, sortValue: (r) => r.schedule_days },
      ...(overview && overview.size ? [{ key: "health", label: t("home.pf.colHealth"), className: "pf-health-col", render: (r) => healthCell(overview.get(r.project_id), data.level_names) }] : []),
    ],
  });
}
