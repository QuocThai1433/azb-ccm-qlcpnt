// Giao diện cây mã chi phí dùng chung cho cây của dự án (/du-an/ma-chi-phi) và danh mục chuẩn (/quan-tri/danh-muc-ma).
// Bên trái là cây (bàn phím được), bên phải là chi tiết nút đang chọn và các thao tác; ở khổ điện thoại chi tiết nằm dưới cây.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { departmentChecks, field } from "../ui/forms.js";
import { openImport } from "../ui/import-dialog.js";
import { debounce, reportError } from "../ui/page.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { createTree } from "../ui/tree.js";
import { buildIndex, pathText } from "../ui/tree-model.js";

/**
 * @param {object} cfg
 * @param {"project"|"catalog"} cfg.mode
 * @param {string} cfg.base         đường dẫn API gốc, ví dụ "/projects/3/cost-codes" hoặc "/cost-code-catalog"
 * @param {boolean} cfg.canEdit     có quyền thêm, sửa, xoá, nhập Excel
 * @param {string} cfg.importColumns  gợi ý cột Excel
 * @param {string} cfg.templateKind
 */
export async function codeTreeView(cfg) {
  const isProject = cfg.mode === "project";
  const treeBox = createTree({ label: t("codes.treeLabel"), onSelect: (node) => showDetail(node.id) });
  const detailBox = h("div", { class: "code-detail panel panel-pad", "aria-live": "polite" }, h("p", { class: "muted" }, t("codes.pickNode")));
  const stateBox = h("div");
  let nodes = [];
  let units = [];
  let departments = [];
  let showInactive = true;

  const search = h("input", { type: "search", placeholder: t("codes.searchPlaceholder"), "aria-label": t("codes.searchPlaceholder") });
  const inactiveBox = h("input", { type: "checkbox", checked: true });
  inactiveBox.addEventListener("change", () => { showInactive = inactiveBox.checked; treeBox.setShowInactive(showInactive); });
  search.addEventListener("input", debounce(() => treeBox.setQuery(search.value), 200));

  const toolbar = h("div", { class: "toolbar" },
    h("label", { class: "cb-field grow" }, h("span", {}, t("common.search")), search),
    h("label", { class: "cb-check" }, inactiveBox, t("codes.showInactive")),
    cfg.canEdit && !isProject ? h("button", { type: "button", class: "cb-btn", onclick: () => addNode(null) }, icon("plus", 14), t("codes.addRoot")) : null,
    cfg.canEdit ? h("button", { type: "button", class: "cb-btn", onclick: importExcel }, t("codes.importExcel")) : null);

  const root = h("div", { class: "stack" }, toolbar, stateBox,
    h("div", { class: "code-split" }, h("div", { class: "panel code-tree-panel" }, treeBox.element), detailBox));

  // ---------- đọc dữ liệu ----------

  async function load(selectId = treeBox.selectedId) {
    mount(stateBox, loadingState());
    try {
      const [data, depts] = await Promise.all([api.get(cfg.base), departments.length ? Promise.resolve({ items: departments }) : api.get("/departments")]);
      nodes = data.items;
      units = data.units || units;
      departments = depts.items;
      mount(stateBox);
      treeBox.setNodes(nodes);
      if (!nodes.length) {
        mount(stateBox, emptyState({ title: isProject ? t("codes.empty") : t("catalog.empty"), hint: cfg.canEdit ? (isProject ? t("codes.emptyEdit") : t("catalog.emptyHint")) : t("codes.emptyHint"), iconName: "folder" }));
      } else if (!treeBox.selectedId) {
        treeBox.expandLevel1();
      }
      if (selectId != null && nodes.some((n) => n.id === selectId && !n.context_only)) { treeBox.select(selectId); await showDetail(selectId); }
      else mount(detailBox, h("p", { class: "muted" }, t("codes.pickNode")));
    } catch (error) {
      mount(stateBox, errorState(error, () => load()));
    }
  }

  async function showDetail(id) {
    const node = nodes.find((n) => n.id === id);
    if (!node) return;
    let extra = { usage: [], mappings: [], locked: false };
    if (isProject) {
      try { extra = (await api.get(`${cfg.base}/${id}`)).node; } catch (error) { reportError(error); }
    }
    mount(detailBox, detailView(node, extra));
  }

  // ---------- chi tiết ----------

  function deptNames(ids) {
    return ids.map((id) => departments.find((d) => d.id === id)?.name).filter(Boolean);
  }

  function detailView(node, extra) {
    const index = buildIndex(nodes).byId;
    const parent = node.parent_id != null ? index.get(node.parent_id) : null;
    const ownNames = deptNames(node.department_ids || []);
    const effNames = deptNames(node.effective_department_ids || []);
    const locked = !!extra.locked;
    const rows = [
      [t("codes.detailCode"), h("strong", {}, node.code)],
      [t("codes.detailName"), node.name],
      [t("codes.level", { level: node.level }), pathText(index, node.id)],
      [t("codes.detailParent"), parent ? `${parent.code} – ${parent.name}` : "–"],
      [t("codes.unit"), node.unit || t("codes.noUnit")],
      [t("codes.detailDepartments"), effNames.length
        ? h("div", {}, effNames.join(", "), h("div", { class: "cell-sub" }, ownNames.length ? t("codes.detailOwn") : t("codes.detailInherited")))
        : t("codes.detailNone")],
    ];
    if (isProject) {
      rows.push([t("codes.detailMappings"), extra.mappings.length
        ? h("ul", { class: "plain-list" }, ...extra.mappings.map((m) => h("li", {}, `${m.source}: ${m.source_code}`)))
        : t("codes.detailNone")]);
      rows.push([t("codes.detailUsage"), extra.usage.length
        ? h("ul", { class: "plain-list" }, ...extra.usage.map((u) => h("li", {}, `${u.name}: ${u.count}`)))
        : t("codes.detailNone")]);
    }
    const status = node.is_active === false ? badge("neutral", t("codes.inactive")) : (node.effective_active === false ? badge("neutral", t("codes.inactiveBranch")) : null);

    const actions = cfg.canEdit ? h("div", { class: "row" },
      node.level < 4 ? h("button", { type: "button", class: "cb-btn sm", onclick: () => addNode(node) }, icon("plus", 14), t("codes.addChild")) : null,
      h("button", { type: "button", class: "cb-btn sm", onclick: () => editNode(node, locked) }, t("codes.edit")),
      (isProject && node.level === 1) ? null : h("button", { type: "button", class: "cb-btn sm", disabled: locked, title: locked ? t("codes.locked") : null, onclick: () => moveNode(node) }, t("codes.move")),
      h("button", { type: "button", class: "cb-btn sm", onclick: () => editDepartments(node) }, t("codes.departments")),
      node.is_active === false
        ? h("button", { type: "button", class: "cb-btn sm", onclick: () => setActive(node, true) }, t("codes.activate"))
        : h("button", { type: "button", class: "cb-btn sm", onclick: () => setActive(node, false) }, t("codes.deactivate")),
      h("button", { type: "button", class: "cb-btn sm danger", onclick: () => trashNode(node) }, icon("trash", 14), t("codes.trash"))) : null;

    return h("div", { class: "stack" },
      h("div", { class: "row between" }, h("h2", { class: "h3" }, `${node.code} – ${node.name}`), status),
      locked ? h("p", { class: "hint cell-sub" }, icon("lock", 13), " ", t("codes.locked")) : null,
      h("dl", { class: "kv" }, ...rows.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v)])),
      actions);
  }

  // ---------- thao tác ----------

  async function call(fn, okText) {
    try {
      const result = await fn();
      if (okText) toast(okText, { type: "ok" });
      return result;
    } catch (error) {
      reportError(error);
      if (error.status === 409 && error.code === "conflict") { toast(t("codes.conflict"), { type: "warn" }); await load(); }
      return null;
    }
  }

  function unitSelect(level, current = "") {
    const select = h("select", { name: "unit", "aria-label": t("codes.fieldUnit") }, h("option", { value: "" }, t("codes.noUnit")),
      ...units.map((u) => h("option", { value: u }, u)));
    select.value = current || "";
    const wrap = field(t("codes.fieldUnit"), select, t("codes.unitHint"));
    wrap.hidden = level < 3;
    return { element: wrap, select };
  }

  async function addNode(parent) {
    const level = parent ? parent.level + 1 : 1;
    const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "30" });
    const name = h("input", { type: "text", name: "name", autocomplete: "off" });
    const unit = unitSelect(level);
    const allow = (!isProject && !parent && state.isAdmin) ? h("input", { type: "checkbox", name: "allow_out_of_range" }) : null;
    const created = await modal({
      title: parent ? t("codes.addTitle", { parent: parent.code }) : t("codes.addRootTitle"), okText: t("codes.addOk"),
      body: h("div", { class: "stack" }, field(t("codes.fieldCode"), code, t("codes.codeHint")), field(t("codes.fieldName"), name), unit.element,
        allow ? h("label", { class: "cb-check" }, allow, t("codes.fieldAllowOut")) : null),
      onSubmit: () => api.post(cfg.base, { parent_id: parent ? parent.id : null, code: code.value, name: name.value, unit: unit.select.value || null, allow_out_of_range: !!allow?.checked }),
    });
    if (created) { toast(t("codes.added", { code: created.node.code }), { type: "ok" }); await load(created.node.id); }
  }

  async function editNode(node, locked) {
    const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "30", value: node.code, readonly: locked });
    const name = h("input", { type: "text", name: "name", autocomplete: "off", value: node.name });
    const unit = unitSelect(node.level, node.unit || "");
    const allow = (!isProject && node.level === 1 && state.isAdmin) ? h("input", { type: "checkbox", name: "allow_out_of_range" }) : null;
    const saved = await modal({
      title: t("codes.editTitle", { code: node.code }), okText: t("codes.editOk"),
      body: h("div", { class: "stack" }, locked ? h("p", { class: "hint cell-sub" }, icon("lock", 13), " ", t("codes.locked")) : null,
        field(t("codes.fieldCode"), code, t("codes.codeHint")), field(t("codes.fieldName"), name), unit.element,
        allow ? h("label", { class: "cb-check" }, allow, t("codes.fieldAllowOut")) : null),
      onSubmit: () => {
        const body = { name: name.value, version: node.version, allow_out_of_range: !!allow?.checked };
        if (code.value.trim() !== node.code) body.code = code.value;
        if (node.level >= 3) body.unit = unit.select.value || null;
        return api.patch(`${cfg.base}/${node.id}`, body);
      },
    });
    if (saved) { toast(t("codes.saved"), { type: "ok" }); await load(node.id); }
  }

  async function moveNode(node) {
    const blocked = new Set();
    const collect = (id) => { blocked.add(id); nodes.filter((n) => n.parent_id === id).forEach((n) => collect(n.id)); };
    collect(node.id);
    const options = nodes.filter((n) => !blocked.has(n.id) && !n.context_only && n.level < 4 && n.is_active !== false);
    const select = h("select", { name: "parent_id", "aria-label": t("codes.moveTo") },
      !isProject ? h("option", { value: "" }, t("codes.moveRoot")) : null,
      ...options.map((n) => h("option", { value: String(n.id) }, `${"· ".repeat(n.level - 1)}${n.code} – ${n.name}`)));
    select.value = node.parent_id != null ? String(node.parent_id) : "";
    const done = await modal({
      title: t("codes.moveTitle", { code: node.code }), okText: t("codes.moveOk"),
      body: field(t("codes.moveTo"), select),
      onSubmit: () => api.patch(`${cfg.base}/${node.id}`, { parent_id: select.value ? Number(select.value) : null, version: node.version }),
    });
    if (done) { toast(t("codes.moved"), { type: "ok" }); await load(node.id); }
  }

  async function editDepartments(node) {
    const picker = departmentChecks(departments, node.department_ids || []);
    const done = await modal({
      title: t("codes.deptTitle", { code: node.code }), okText: t("codes.deptOk"), body: picker.element,
      onSubmit: () => api.put(`${cfg.base}/${node.id}/departments`, { department_ids: picker.selected() }),
    });
    if (done) { toast(t("codes.deptSaved"), { type: "ok" }); await load(node.id); }
  }

  async function setActive(node, active) {
    if (!active && !(await confirmBox(t("codes.deactivateTitle", { code: node.code }), t("codes.deactivateMsg"), { okText: t("codes.deactivateOk"), danger: true }))) return;
    const done = await call(() => api.post(`${cfg.base}/${node.id}/${active ? "activate" : "deactivate"}`, { version: node.version }), active ? t("codes.activated") : t("codes.deactivated"));
    if (done) await load(node.id);
  }

  async function trashNode(node) {
    if (!(await confirmBox(t("codes.trashTitle", { code: node.code }), t("codes.trashMsg"), { okText: t("codes.trashOk"), danger: true }))) return;
    const done = await call(() => api.post(`${cfg.base}/${node.id}/trash`, {}), t("codes.trashed"));
    if (done) await load(null);
  }

  async function importExcel() {
    const result = await openImport({ title: t("imp.title"), url: `${cfg.base}/import`, columns: cfg.importColumns, templateKind: cfg.templateKind });
    if (result?.imported != null) { toast(t("imp.imported", { count: result.imported }), { type: "ok" }); await load(null); }
  }

  await load(null);
  return root;
}

