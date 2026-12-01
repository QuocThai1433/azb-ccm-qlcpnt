// Bảng báo cáo tổng các dự án ở trang chủ (spec 020): mã, tên, tổng giá trị, bắt đầu, kết thúc, cập nhật.
// Tiến độ (biểu đồ cột, Gantt) nằm ở khối riêng bên dưới: ui/portfolio-progress.js. Dữ liệu từ /dashboard/portfolio.
import { h } from "../dom.js";
import { date, datetime, money, moneyWords } from "../fmt.js";
import { t } from "../texts.js";
import { dataTable } from "./table.js";

function valueCell(row) {
  if (row.value == null) return h("span", { class: "muted", title: t("home.pf.noValueHint") }, "—");
  if (!row.has_contract) return h("span", { class: "muted" }, t("home.pf.noContract"));
  return h("span", { title: money(row.value) }, moneyWords(row.value));
}

const dateOrDash = (iso) => (iso ? date(iso) : h("span", { class: "muted" }, "—"));

/** `onOpen(row)` được gọi khi bấm dòng hoặc nút ở cột Mã. */
/** Ô "Dời hạn lần cuối": chip cam kèm ngày dời, rê chuột thấy ngày cũ, ngày mới và lý do; chưa dời thì "—". */
function movedCell(r) {
  if (!r.updated_at) return h("span", { class: "muted" }, "—");
  const tip = t("home.pf.movedTip", { from: date(r.moved_from), to: date(r.end_date), reason: r.moved_reason || "" }) + " (" + datetime(r.updated_at) + ")";
  return h("span", { class: "pf-moved", title: tip }, t("home.pf.moved", { date: date(r.updated_at) }));
}

export function portfolioTable(data, { onOpen, currentId = null }) {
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
      { key: "updated_at", label: t("home.pf.colUpdated"), sortable: true, render: movedCell },
    ],
  });
}
