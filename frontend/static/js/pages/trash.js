// Thùng rác của dự án đang chọn: xem mục đã xoá và khôi phục. Không có xoá vĩnh viễn.
import { api } from "../api.js";
import { h, mount } from "../dom.js";
import { datetime } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { confirmBox, toast } from "../ui/dialogs.js";
import { debounce, pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("trash.title"), t("trash.titleEm"), t("trash.lead")));

  // Người thường phải chọn dự án; quản trị không chọn thì xem toàn bộ.
  if (state.projectId == null && !state.isAdmin) {
    root.append(emptyState({ title: t("trash.pickProject"), hint: t("trash.pickProjectHint"), iconName: "folder" }));
    return root;
  }

  let q = "";
  let page = 1;
  const box = h("div");
  const search = h("input", { type: "search", placeholder: t("trash.searchPlaceholder"), "aria-label": t("trash.searchPlaceholder") });
  root.append(h("div", { class: "toolbar" }, h("label", { class: "cb-field grow" }, h("span", {}, t("common.search")), search)), box);

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/trash", { project_id: state.projectId, q, page, page_size: 20 });
      mount(box, dataTable({
        caption: t("nav.trash"),
        stickyFirst: true,
        columns: [
          { key: "label", label: t("trash.colItem"), render: (r) => h("span", { class: "cell-title" }, r.label) },
          { key: "type_label", label: t("trash.colType") },
          { key: "deleted_by_name", label: t("trash.colDeletedBy"), render: (r) => r.deleted_by_name || "–" },
          { key: "deleted_at", label: t("trash.colDeletedAt"), render: (r) => datetime(r.deleted_at) },
          { key: "reason", label: t("trash.colReason"), render: (r) => r.reason || "–" },
          { key: "restore", label: "", render: (r) => h("button", { type: "button", class: "cb-btn sm", onclick: () => restore(r) }, t("trash.restore")) },
        ],
        rows: data.items,
        empty: q
          ? { title: t("common.noResults"), hint: t("common.noResultsHint"), iconName: "search" }
          : { title: t("trash.empty"), hint: t("trash.emptyHint"), iconName: "trash" },
        pager: { page, pageSize: data.page_size, total: data.total, onPage: (p) => { page = p; load(); } },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function restore(row) {
    if (!(await confirmBox(t("trash.restoreTitle", { label: row.label }), t("trash.restoreMsg"), { okText: t("trash.restoreOk") }))) return;
    try {
      await api.post(`/trash/${encodeURIComponent(row.type)}/${row.id}/restore`);
      toast(t("trash.restored"), { type: "ok" });
      load();
    } catch (error) {
      reportError(error);
    }
  }

  search.addEventListener("input", debounce(() => { q = search.value.trim(); page = 1; load(); }));
  await load();
  return root;
}
