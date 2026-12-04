// Danh mục công việc (kiểu Bravo): cây nhóm bên trái, công việc/vật tư bên phải. Ai xem được QLTC thì xem; người có `qltc.edit` thêm, sửa.
// Không xoá công việc: bỏ tích "Đang dùng" để ngừng dùng (hồ sơ cũ vẫn giữ tên).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { groupTree } from "../ui/group-tree.js";
import { debounce, pageHead, reportError } from "../ui/page.js";
import { errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

export async function render() {
  const canEdit = state.canEditQltc;
  const tree = await api.get("/qltc/work-tree");
  const total = tree.groups.filter((g) => !g.parent).reduce((n, g) => n + g.count, 0) + tree.ungrouped;
  let group = "";
  let page = 1;
  const PAGE_SIZE = 50;
  const box = h("div");
  const search = h("input", { type: "search", autocomplete: "off", placeholder: t("work.search"), "aria-label": t("work.search") });
  const treeEl = groupTree({
    nodes: tree.groups, rootLabel: t("work.treeRoot"), rootCount: total, label: t("work.treeLabel"),
    extra: tree.ungrouped ? [{ code: "-", name: t("work.ungrouped"), count: tree.ungrouped }] : [],
    onSelect: (code) => { group = code; page = 1; load(); },
  });
  const root = h("section", { class: "stack" },
    pageHead(t("work.title"), t("work.titleEm"), t("work.lead")),
    h("div", { class: "toolbar" },
      h("label", { class: "cb-field grow" }, h("span", { class: "visually-hidden" }, t("common.search")), search),
      canEdit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => open(null) }, icon("plus", 14), t("work.add")) : null),
    h("div", { class: "obj-split" }, h("div", { class: "panel code-tree-panel" }, treeEl), h("div", { class: "obj-main" }, box)));

  async function load() {
    mount(box, loadingState());
    try {
      const q = search.value.trim();
      const data = await api.get("/qltc/work-items", { group, q, page, page_size: PAGE_SIZE });
      mount(box, dataTable({
        caption: t("nav.workCatalog"),
        stickyFirst: true,
        columns: [
          { key: "code", label: t("work.colCode"), render: (i) => h("span", { class: "cell-title" }, i.code) },
          { key: "name", label: t("work.colName") },
          { key: "unit", label: t("work.colUnit"), render: (i) => i.unit || "" },
          { key: "cost", label: t("work.colCost"), render: (i) => i.cost_type_name || "" },
          { key: "kind", label: t("work.colKind"), render: (i) => i.item_kind_name || "" },
          { key: "active", label: t("work.colStatus"), render: (i) => (i.active ? badge("ok", t("common.active")) : badge("neutral", t("work.stop"))) },
          canEdit ? { key: "act", label: "", className: "sticky-last", render: (i) => h("button", { type: "button", class: "cb-btn sm", onclick: () => open(i) }, t("common.edit")) } : null,
        ].filter(Boolean),
        rows: data.items,
        pager: { page: data.page, pageSize: data.page_size, total: data.total, onPage: (n) => { page = n; load(); } },
        empty: { title: t("work.empty"), hint: t("common.noResultsHint"), iconName: q || group ? "search" : "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function open(item) {
    const creating = !item;
    const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "40", value: item?.code || "" });
    const name = h("input", { type: "text", name: "name", autocomplete: "off", maxlength: "400", value: item?.name || "" });
    const unit = h("input", { type: "text", name: "unit", autocomplete: "off", maxlength: "30", value: item?.unit || "" });
    const sel = item?.group_code || (group && group !== "-" ? group : "");
    const grp = h("select", { name: "group_code" }, h("option", { value: "" }, t("work.ungrouped")),
      ...tree.groups.map((g) => h("option", { value: g.code, selected: sel === g.code }, `${"— ".repeat(Math.max(0, g.level - 1))}${g.code} ${g.name}`)));
    const cost = h("select", { name: "cost_type" }, h("option", { value: "" }, "—"),
      ...tree.cost_types.map((c) => h("option", { value: c.code, selected: item?.cost_type === c.code }, c.name)));
    const active = h("input", { type: "checkbox", name: "active", checked: item ? item.active : true });
    const saved = await modal({
      title: creating ? t("work.createTitle") : t("work.editTitle", { code: item.code }),
      okText: creating ? t("common.add") : t("common.save"), wide: true,
      body: h("div", { class: "stack" },
        h("div", { class: "cb-cols" }, field(t("work.colCode"), code, creating ? "" : t("work.codeHint")), field(t("work.colUnit"), unit)),
        field(t("work.colName"), name),
        h("div", { class: "cb-cols" }, field(t("work.fieldGroup"), grp), field(t("work.colCost"), cost)),
        creating ? null : h("label", { class: "cb-check" }, active, t("work.fieldActive"))),
      onSubmit: () => {
        const body = { code: code.value, name: name.value, unit: unit.value, group_code: grp.value, cost_type: cost.value };
        if (creating) return api.post("/qltc/work-items", body);
        return api.patch(`/qltc/work-items/${item.id}`, { ...body, active: active.checked, version: item.version });
      },
    });
    if (saved) { toast(creating ? t("work.created") : t("work.updated"), { type: "ok" }); load(); }
  }

  search.addEventListener("input", debounce(() => { page = 1; load(); }, 300));
  await load();
  return root;
}
