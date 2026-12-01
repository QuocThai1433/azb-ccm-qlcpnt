// Quy trình duyệt (spec 013): các bước duyệt nối tiếp của từng loại hồ sơ và gói thầu.
// Ai có tài khoản cũng xem được; chỉ người có quyền `approval.config` (quản trị, phòng CCM) sửa được.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

const blankStep = () => ({ department: "", level: "", role: "", days: 1, can_return: true, return_to_seq: 0 });

export async function render() {
  const canEdit = state.canConfigApproval;
  const [meta, packagesRes] = await Promise.all([api.get("/approval/meta"), api.get("/qltc/catalogs", { kind: "GOI_THAU", include_inactive: false })]);
  const packages = packagesRes.items;
  const box = h("div");
  const typeSelect = h("select", { "aria-label": t("qltc.processes.docType") },
    h("option", { value: "" }, t("qltc.processes.allTypes")), ...meta.doc_types.map((d) => h("option", { value: d.code }, d.name)));
  const root = h(
    "section", { class: "stack" },
    pageHead(t("qltc.processes.title"), t("qltc.processes.titleEm"), t("qltc.processes.lead")),
    h("div", { class: "toolbar" },
      h("label", { class: "cb-field" }, h("span", { class: "visually-hidden" }, t("qltc.processes.docType")), typeSelect),
      canEdit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => open(null) }, icon("plus", 14), t("qltc.processes.add")) : null),
    box,
  );

  async function load() {
    mount(box, loadingState());
    try {
      const { items } = await api.get("/approval/processes", { doc_type: typeSelect.value });
      mount(box, dataTable({
        caption: t("nav.approvalProcesses"),
        stickyFirst: true,
        columns: [
          { key: "code", label: t("qltc.processes.colCode"), sortable: true, render: (p) => h("span", { class: "cell-title" }, p.code) },
          { key: "name", label: t("qltc.processes.colName"), sortable: true },
          { key: "doc_type_name", label: t("qltc.processes.colType"), sortable: true },
          { key: "package", label: t("qltc.processes.colPackage"), sortable: true },
          { key: "steps_count", label: t("qltc.processes.colSteps"), align: "right" },
          { key: "active", label: t("qltc.processes.colStatus"), render: (p) => (p.active ? badge("ok", t("common.active")) : badge("neutral", t("qltc.processes.stop"))) },
          { key: "act", label: "", className: "sticky-last", render: (p) => h("span", { class: "row" },
            h("button", { type: "button", class: "cb-btn sm", onclick: () => open(p) }, canEdit ? t("qltc.processes.edit") : t("qltc.processes.open")),
            canEdit ? h("button", { type: "button", class: "cb-btn sm", onclick: () => remove(p) }, t("qltc.processes.remove")) : null) },
        ],
        rows: items,
        empty: { title: t("qltc.processes.empty"), hint: canEdit ? t("qltc.processes.emptyHint") : "", iconName: "clock" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  /** Mở một quy trình (item = dòng danh sách) hoặc tạo mới (null). Người không có quyền sửa chỉ xem. */
  async function open(item) {
    const creating = !item;
    let process = null;
    if (!creating) {
      try { process = (await api.get(`/approval/processes/${item.id}`)).process; } catch (error) { reportError(error); return; }
    }
    const steps = process ? process.steps.map((s) => ({ ...s })) : [blankStep()];

    if (!canEdit) {
      await modal({
        title: t("qltc.processes.viewTitle", { code: process.code }), wide: true, hideOk: true, cancelText: t("common.close"),
        body: h("div", { class: "stack" }, h("p", {}, process.name), stepsTable(steps, meta.roles)),
      });
      return;
    }

    const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "40", value: process?.code || "", disabled: !creating });
    const name = h("input", { type: "text", name: "name", autocomplete: "off", maxlength: "300", value: process?.name || "" });
    const docType = h("select", { name: "doc_type" }, ...meta.doc_types.map((d) => h("option", { value: d.code, selected: (process?.doc_type || "TT") === d.code }, d.name)));
    const pkg = h("select", { name: "package" }, ...packages.map((p) => h("option", { value: p.code, selected: (process?.package || "XD") === p.code }, `${p.code} – ${p.name}`)));
    const active = h("input", { type: "checkbox", name: "active", checked: process ? process.active : true });
    const stepsBox = h("div", { class: "steps-editor" });

    function paintSteps() {
      mount(stepsBox, ...steps.map((s, i) => stepRow(s, i)),
        h("div", { class: "row" }, steps.length >= 10 ? null : h("button", { type: "button", class: "cb-btn sm", onclick: () => { steps.push(blankStep()); paintSteps(); } }, icon("plus", 14), t("qltc.processes.addStep"))));
    }
    function stepRow(s, i) {
      const n = i + 1;
      const dep = h("input", { type: "text", autocomplete: "off", maxlength: "100", value: s.department, "aria-label": `${t("qltc.processes.step", { n })}: ${t("qltc.processes.department")}` });
      const lvl = h("input", { type: "text", autocomplete: "off", maxlength: "100", value: s.level, "aria-label": `${t("qltc.processes.step", { n })}: ${t("qltc.processes.level")}` });
      const role = h("select", { "aria-label": `${t("qltc.processes.step", { n })}: ${t("qltc.processes.role")}` },
        h("option", { value: "" }, t("common.select")), ...meta.roles.map((r) => h("option", { value: r.code, selected: s.role === r.code }, r.name)));
      const days = h("input", { type: "text", inputmode: "numeric", autocomplete: "off", value: String(s.days), "aria-label": `${t("qltc.processes.step", { n })}: ${t("qltc.processes.days")}` });
      const ret = h("input", { type: "checkbox", checked: s.can_return });
      const back = h("select", { disabled: !s.can_return, "aria-label": `${t("qltc.processes.step", { n })}: ${t("qltc.processes.returnTo")}` },
        h("option", { value: "0", selected: !s.return_to_seq }, t("qltc.processes.returnAuthor")),
        ...Array.from({ length: i }, (_, k) => h("option", { value: String(k + 1), selected: s.return_to_seq === k + 1 }, t("qltc.processes.returnStep", { n: k + 1 }))));
      dep.addEventListener("input", () => { s.department = dep.value; });
      lvl.addEventListener("input", () => { s.level = lvl.value; });
      role.addEventListener("change", () => { s.role = role.value; });
      days.addEventListener("input", () => { s.days = Number(days.value) || 0; });
      ret.addEventListener("change", () => { s.can_return = ret.checked; back.disabled = !ret.checked; if (!ret.checked) s.return_to_seq = 0; });
      back.addEventListener("change", () => { s.return_to_seq = Number(back.value); });
      return h("fieldset", { class: "step-row" },
        h("legend", {}, t("qltc.processes.step", { n })),
        h("div", { class: "cb-cols" }, field(t("qltc.processes.department"), dep), field(t("qltc.processes.level"), lvl)),
        h("div", { class: "cb-cols" }, field(t("qltc.processes.role"), role), field(t("qltc.processes.days"), days)),
        h("div", { class: "cb-cols" },
          h("label", { class: "cb-check" }, ret, t("qltc.processes.canReturn")),
          field(t("qltc.processes.returnTo"), back)),
        steps.length > 1 ? h("div", { class: "row end" }, h("button", { type: "button", class: "cb-btn sm", onclick: () => {
          steps.splice(i, 1);
          for (const x of steps) if (x.return_to_seq > steps.indexOf(x)) x.return_to_seq = 0;     // bước trả về không còn thì về người lập
          paintSteps();
        } }, t("qltc.processes.removeStep", { n }))) : null);
    }
    paintSteps();

    const done = await modal({
      title: creating ? t("qltc.processes.createTitle") : t("qltc.processes.editTitle", { code: process.code }),
      okText: creating ? t("common.add") : t("common.save"), wide: true,
      body: h("div", { class: "stack" },
        h("div", { class: "cb-cols" }, field(t("qltc.processes.fieldCode"), code, creating ? t("qltc.processes.codeHint") : ""), field(t("qltc.processes.fieldName"), name)),
        h("div", { class: "cb-cols" }, field(t("qltc.processes.fieldType"), docType), field(t("qltc.processes.fieldPackage"), pkg)),
        creating ? null : h("label", { class: "cb-check" }, active, t("qltc.processes.fieldActive")),
        h("h3", { class: "sub-title" }, t("qltc.processes.stepsTitle")),
        h("p", { class: "hint" }, t("qltc.processes.stepsHint")),
        stepsBox),
      onSubmit: () => {
        const body = { name: name.value, doc_type: docType.value, package: pkg.value, steps };
        if (creating) return api.post("/approval/processes", { ...body, code: code.value });
        return api.put(`/approval/processes/${process.id}`, { ...body, active: active.checked, version: process.version });
      },
    });
    if (done) { toast(creating ? t("qltc.processes.created") : t("qltc.processes.updated"), { type: "ok" }); load(); }
  }

  async function remove(item) {
    if (!(await confirmBox(t("qltc.processes.removeTitle", { code: item.code }), t("qltc.processes.removeMsg"), { okText: t("qltc.processes.removeOk"), danger: true }))) return;
    try {
      await api.post(`/approval/processes/${item.id}/remove`, {});
      toast(t("qltc.processes.removed"), { type: "ok" });
      load();
    } catch (error) { reportError(error); }
  }

  typeSelect.addEventListener("change", load);
  await load();
  return root;
}

/** Bảng chỉ đọc các bước (cho người không có quyền sửa). */
function stepsTable(steps, roles) {
  const roleName = (code) => roles.find((r) => r.code === code)?.name || code;
  return dataTable({
    caption: t("qltc.processes.stepsTitle"),
    columns: [
      { key: "seq", label: "#", align: "right" },
      { key: "department", label: t("qltc.processes.department") },
      { key: "level", label: t("qltc.processes.level") },
      { key: "role", label: t("qltc.processes.role"), render: (s) => roleName(s.role) },
      { key: "days", label: t("qltc.processes.days"), align: "right" },
      { key: "return_to_seq", label: t("qltc.processes.returnTo"), render: (s) => (!s.can_return ? t("qltc.processes.noReturn") : s.return_to_seq ? t("qltc.processes.returnStep", { n: s.return_to_seq }) : t("qltc.processes.returnAuthor")) },
    ],
    rows: steps.map((s, i) => ({ ...s, seq: s.seq || i + 1 })),
    empty: { title: t("qltc.processes.empty") },
  });
}
