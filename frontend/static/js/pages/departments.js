// Phòng ban (chỉ quản trị): thêm, đổi tên, ngừng dùng. Không xoá phòng ban.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

export async function render() {
  const box = h("div");
  const root = h(
    "section", { class: "stack" },
    pageHead(t("departments.title"), t("departments.titleEm"), t("departments.lead")),
    h("div", { class: "toolbar" }, h("button", { type: "button", class: "cb-btn primary", onclick: createDepartment }, icon("plus", 14), t("departments.add"))),
    box,
  );

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/departments");
      mount(box, dataTable({
        caption: t("nav.departments"),
        stickyFirst: true,
        columns: [
          { key: "code", label: t("departments.colCode"), sortable: true, render: (d) => h("span", { class: "cell-title" }, d.code) },
          { key: "name", label: t("departments.colName"), sortable: true },
          { key: "is_active", label: t("departments.colStatus"), render: (d) => (d.is_active ? badge("ok", t("common.active")) : badge("neutral", t("departments.stop"))) },
          { key: "edit", label: "", render: (d) => h("button", { type: "button", class: "cb-btn sm", onclick: () => edit(d) }, t("common.edit")) },
        ],
        rows: data.items,
        empty: { title: t("common.none"), iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function createDepartment() {
    const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "30" });
    const name = h("input", { type: "text", name: "name", autocomplete: "off", maxlength: "100" });
    const created = await modal({
      title: t("departments.createTitle"), okText: t("common.add"),
      body: h("div", { class: "stack" },
        h("label", { class: "cb-field" }, h("span", {}, t("departments.fieldCode")), code, h("div", { class: "hint" }, t("departments.codeHint"))),
        h("label", { class: "cb-field" }, h("span", {}, t("departments.fieldName")), name)),
      onSubmit: () => api.post("/departments", { code: code.value, name: name.value }),
    });
    if (created) { toast(t("departments.created"), { type: "ok" }); load(); }
  }

  async function edit(dept) {
    const name = h("input", { type: "text", name: "name", value: dept.name, maxlength: "100" });
    const active = h("input", { type: "checkbox", checked: dept.is_active });
    const saved = await modal({
      title: t("departments.editTitle", { code: dept.code }),
      body: h("div", { class: "stack" },
        h("label", { class: "cb-field" }, h("span", {}, t("departments.fieldName")), name),
        h("label", { class: "cb-check" }, active, t("departments.fieldActive"))),
      onSubmit: async () => {
        if (dept.is_active && !active.checked
          && !(await confirmBox(t("departments.stopTitle", { code: dept.code }), t("departments.stopMsg"), { okText: t("departments.stopOk"), danger: true }))) {
          return false;
        }
        return api.patch(`/departments/${dept.id}`, { name: name.value, is_active: active.checked, version: dept.version });
      },
    });
    if (saved) { toast(t("departments.updated"), { type: "ok" }); load(); }
  }

  await load().catch(reportError);
  return root;
}
