// Bảng dữ liệu: sắp xếp (trong trang đang xem), phân trang, trạng thái rỗng, cuộn ngang riêng ở khổ hẹp.
//   dataTable({ caption, columns: [{ key, label, render?, sortable?, align?, className? }], rows, empty: {...}, pager: { page, pageSize, total, onPage } })
// Tìm kiếm và lọc làm ở máy chủ (gửi tham số q, project_id...), bảng chỉ hiển thị trang nhận được.
import { h } from "../dom.js";
import { t } from "../texts.js";
import { emptyState } from "./states.js";

function compare(a, b) {
  if (a == null && b == null) return 0;
  if (a == null) return 1;
  if (b == null) return -1;
  if (typeof a === "number" && typeof b === "number") return a - b;
  return String(a).localeCompare(String(b), "vi", { numeric: true, sensitivity: "base" });
}

export function dataTable({ caption, columns, rows, empty, pager = null, stickyFirst = false, rowClass = null, onRowClick = null }) {
  const wrapper = h("div", { class: "cb-table-block" });
  if (!rows.length) {
    wrapper.append(h("div", { class: "cb-table-wrap" }, emptyState(empty)));
    return wrapper;
  }
  let sortKey = null;
  let sortDir = 1;

  const thead = h("thead");
  const tbody = h("tbody");
  const table = h("table", { class: "cb-table" }, h("caption", { class: "visually-hidden" }, caption), thead, tbody);

  function cell(column, row, first) {
    const content = column.render ? column.render(row) : row[column.key];
    const classes = [column.align === "right" ? "num" : "", column.className || "", stickyFirst && first ? "sticky-first" : ""].filter(Boolean).join(" ");
    return h("td", { class: classes || null }, content ?? "");
  }
  function paintBody() {
    const ordered = sortKey
      ? [...rows].sort((a, b) => sortDir * compare(columns.find((c) => c.key === sortKey).sortValue?.(a) ?? a[sortKey], columns.find((c) => c.key === sortKey).sortValue?.(b) ?? b[sortKey]))
      : rows;
    // onRowClick: bấm cả dòng (chuột, cảm ứng). Người dùng bàn phím vẫn có nút/liên kết trong ô, nên bấm vào nút/liên kết thì để nút tự xử lý.
    const rowProps = (row) => ({
      class: [rowClass ? rowClass(row) : "", onRowClick ? "is-clickable" : ""].filter(Boolean).join(" ") || null,
      onclick: onRowClick ? (e) => { if (!e.target.closest("a, button, input, select, textarea")) onRowClick(row); } : null,
    });
    tbody.replaceChildren(...ordered.map((row) => h("tr", rowProps(row), ...columns.map((c, i) => cell(c, row, i === 0)))));
  }
  function paintHead() {
    thead.replaceChildren(h("tr", {}, ...columns.map((c, i) => {
      const classes = [c.align === "right" ? "num" : "", c.className || "", stickyFirst && i === 0 ? "sticky-first" : ""].filter(Boolean).join(" ");
      const sorted = sortKey === c.key;
      const inner = c.sortable
        ? h("button", { type: "button", class: "sort", onclick: () => { sortDir = sorted ? -sortDir : 1; sortKey = c.key; paintHead(); paintBody(); } },
          c.label, h("span", { "aria-hidden": "true" }, sorted ? (sortDir > 0 ? "▲" : "▼") : "↕"))
        : c.label;
      return h("th", { scope: "col", class: classes || null, "aria-sort": sorted ? (sortDir > 0 ? "ascending" : "descending") : null }, inner);
    })));
  }
  paintHead();
  paintBody();
  // tabindex=0 và role=region: vùng cuộn ngang phải focus được và có tên thì người dùng bàn phím mới cuộn xem hết cột (WCAG 2.1.1)
  wrapper.append(h("div", { class: "cb-table-wrap", tabindex: "0", role: "region", "aria-label": caption }, table));

  if (pager) {
    const pages = Math.max(1, Math.ceil(pager.total / pager.pageSize));
    wrapper.append(h(
      "div", { class: "cb-pager" },
      h("span", {}, `${t("common.totalItems", { total: pager.total })} · ${t("common.pageOf", { page: pager.page, pages })}`),
      pages > 1 ? h("span", { class: "row" },
        h("button", { type: "button", class: "cb-btn sm", disabled: pager.page <= 1, onclick: () => pager.onPage(pager.page - 1) }, t("common.prev")),
        h("button", { type: "button", class: "cb-btn sm", disabled: pager.page >= pages, onclick: () => pager.onPage(pager.page + 1) }, t("common.next")),
      ) : null,
    ));
  }
  return wrapper;
}
