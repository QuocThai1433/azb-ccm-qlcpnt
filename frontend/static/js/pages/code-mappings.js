// Bảng ánh xạ mã nguồn (Bravo, Excel công trường, mã cũ) sang mã chi phí của dự án đang chọn.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { openImport } from "../ui/import-dialog.js";
import { debounce, pageHead, reportError } from "../ui/page.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("mappings.title"), t("mappings.titleEm"), t("mappings.lead")));
  if (state.projectId == null) {
    root.append(emptyState({ title: t("mappings.pickProject"), hint: t("mappings.pickProjectHint"), iconName: "folder" }));
    return root;
  }
  const pid = state.projectId;
  const base = `/projects/${pid}/code-mappings`;
  const [{ project }, sourceData] = await Promise.all([api.get(`/projects/${pid}`), api.get("/code-mapping-sources")]);
  const canEdit = project.permissions.edit_codes;
  const sources = sourceData.items;

  let q = "";
  let source = "";
  const box = h("div");
  const search = h("input", { type: "search", placeholder: t("mappings.searchPlaceholder"), "aria-label": t("mappings.searchPlaceholder") });
  const sourceSelect = h("select", { "aria-label": t("mappings.filterSource") },
    h("option", { value: "" }, t("mappings.allSources")), ...sources.map((s) => h("option", { value: s.key }, s.name)));
  root.append(h("div", { class: "toolbar" },
    h("label", { class: "cb-field grow" }, h("span", {}, t("common.search")), search),
    h("label", { class: "cb-field" }, h("span", {}, t("mappings.filterSource")), sourceSelect),
    canEdit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => form(null) }, icon("plus", 14), t("mappings.add")) : null,
    canEdit ? h("button", { type: "button", class: "cb-btn", onclick: importExcel }, t("mappings.importExcel")) : null), box);

  async function load() {
    mount(box, loadingState());
    try {
      const { items } = await api.get(base, { q, source });
      mount(box, dataTable({
        caption: t("nav.codeMappings"), stickyFirst: true,
        columns: [
          { key: "source_name", label: t("mappings.colSource"), sortable: true },
          { key: "source_code", label: t("mappings.colSourceCode"), sortable: true, render: (m) => h("span", { class: "cell-title" }, m.source_code) },
          { key: "target_code", label: t("mappings.colTarget"), sortable: true, render: (m) => h("div", {}, h("div", { class: "cell-title" }, m.target_code), h("div", { class: "cell-sub" }, m.target_name)) },
          canEdit ? { key: "actions", label: "", render: (m) => h("div", { class: "row" },
            h("button", { type: "button", class: "cb-btn sm", onclick: () => form(m) }, t("mappings.edit")),
            h("button", { type: "button", class: "cb-btn sm danger", onclick: () => remove(m) }, t("mappings.remove"))) } : null,
        ].filter(Boolean),
        rows: items,
        empty: (q || source)
          ? { title: t("common.noResults"), hint: t("common.noResultsHint"), iconName: "search" }
          : { title: t("mappings.empty"), hint: canEdit ? t("mappings.emptyEdit") : t("mappings.emptyHint"), iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function form(existing) {
    const { items: targets } = await api.get(`/projects/${pid}/cost-codes/pickable`);
    const sourceField = h("select", { name: "source", "aria-label": t("mappings.fieldSource") },
      h("option", { value: "" }, t("mappings.pickSource")), ...sources.map((s) => h("option", { value: s.key }, s.name)));
    const code = h("input", { type: "text", name: "source_code", autocomplete: "off", maxlength: "50", value: existing?.source_code || "" });
    const target = h("select", { name: "project_code_id", "aria-label": t("mappings.fieldTarget"), "data-search": "" },
      h("option", { value: "" }, t("mappings.pickTarget")),
      ...targets.map((n) => h("option", { value: String(n.id) }, `${n.code} – ${n.name}`)));
    if (existing) { sourceField.value = existing.source; target.value = String(existing.project_code_id); }
    const done = await modal({
      title: existing ? t("mappings.editTitle", { code: existing.source_code }) : t("mappings.addTitle"),
      okText: existing ? t("mappings.editOk") : t("mappings.addOk"),
      body: h("div", { class: "stack" }, field(t("mappings.fieldSource"), sourceField), field(t("mappings.fieldSourceCode"), code), field(t("mappings.fieldTarget"), target)),
      onSubmit: () => {
        const body = { source: sourceField.value, source_code: code.value, project_code_id: target.value ? Number(target.value) : null };
        return existing ? api.patch(`${base}/${existing.id}`, { ...body, version: existing.version }) : api.post(base, body);
      },
    });
    if (done) { toast(existing ? t("mappings.saved") : t("mappings.added"), { type: "ok" }); load(); }
  }

  async function remove(m) {
    if (!(await confirmBox(t("mappings.removeTitle", { code: m.source_code }), t("mappings.removeMsg"), { okText: t("mappings.removeOk"), danger: true }))) return;
    try {
      await api.post(`${base}/${m.id}/remove`);
      toast(t("mappings.removed"), { type: "ok" });
      load();
    } catch (error) {
      reportError(error);
    }
  }

  async function importExcel() {
    const result = await openImport({ title: t("imp.title"), url: `${base}/import`, columns: "Nguồn, Mã nguồn, Mã chi phí của dự án", templateKind: "mappings" });
    if (result?.imported != null) { toast(t("imp.imported", { count: result.imported }), { type: "ok" }); load(); }
  }

  search.addEventListener("input", debounce(() => { q = search.value.trim(); load(); }));
  sourceSelect.addEventListener("change", () => { source = sourceSelect.value; load(); });
  await load();
  return root;
}
