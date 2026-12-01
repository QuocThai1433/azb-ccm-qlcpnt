// Một quyết toán hợp đồng (spec 018): đầu hồ sơ theo sổ tay mục 9, các giá trị tự tính, bill quyết toán, tài liệu, bản đã ký, đường duyệt.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, datetime, money } from "../fmt.js";
import { link, navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { approvalTimeline } from "../ui/approval-timeline.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { fileLink } from "../ui/filelink.js";
import { createFilePicker } from "../ui/filepicker.js";
import { field, moneyInput, moneyValue } from "../ui/forms.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { openSettlementDialog } from "../ui/settlement-form.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";

export async function render({ query }) {
  const projectId = state.projectId;
  const id = Number(query.id) || null;
  if (projectId == null || !id) {
    return h("section", { class: "stack" }, pageHead(t("qltc.qt.title"), t("qltc.qt.titleEm")),
      emptyState({ title: t("qltc.qt.pickProject"), hint: t("qltc.qt.pickProjectHint"), iconName: "folder" }));
  }
  const base = `/projects/${projectId}/settlements/${id}`;
  const root = h("section", { class: "stack" });

  async function load() {
    mount(root, loadingState());
    try {
      const data = await api.get(base);
      let inst = null;
      if (data.item.approval_id) {
        try { inst = (await api.get(`/approval/instances/${data.item.approval_id}`)).instance; } catch { inst = null; }
      }
      paint(data, inst);
    } catch (error) {
      mount(root, errorState(error, load));
    }
  }

  function paint(data, inst) {
    const q = data.item;
    const v = q.values;
    const mine = data.is_admin || q.created_by === data.me;
    const canEdit = data.can_edit && mine && !q.submitted;
    const none = t("qltc.qt.none");
    const actions = h("div", { class: "toolbar" },
      h("a", { class: "cb-btn", href: `/api${base}/print?doc=notice`, download: "" }, icon("download", 14), t("qltc.out.printQtNotice")),
      h("a", { class: "cb-btn", href: `/api${base}/print?doc=minutes`, download: "" }, icon("download", 14), t("qltc.out.printQtMinutes")),
      h("a", { class: "cb-btn", href: `/api${base}/export`, download: "" }, icon("download", 14), t("qltc.out.exportExcel")),
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: editInfo }, t("qltc.qt.editInfo")) : null,
      canEdit && q.can_load ? h("button", { type: "button", class: "cb-btn", onclick: loadBill }, t("qltc.qt.loadBill")) : null,
      data.can_submit && !q.submitted ? h("button", { type: "button", class: "cb-btn primary", onclick: () => submit(q) }, t("qltc.qt.submit")) : null,
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: () => remove(q) }, t("qltc.qt.remove")) : null,
      h("a", { class: "cb-btn", href: "/hop-dong/quyet-toan" }, t("qltc.qt.backToList")));

    const kv = (label, value, auto = false) => h("div", {}, h("dt", {}, label, auto ? h("span", { class: "tag-auto" }, t("qltc.qt.auto")) : null), h("dd", {}, value ?? ""));
    const names = (list) => (list.length ? list.join(", ") : none);
    const items = [
      kv(t("qltc.qt.fDate"), date(q.date)), kv(t("qltc.qt.number"), q.number, true), kv(t("qltc.qt.package"), q.package_name || q.package),
      kv(t("qltc.qt.contract"), h("a", { href: link("/hop-dong/hop-dong/chi-tiet", { id: q.contract.id, project: projectId }) }, q.contract.number), true),
      kv(t("qltc.qt.fields"), names(q.contract.fields_names), true), kv(t("qltc.qt.contractType"), q.contract.contract_type_name || none, true), kv(t("qltc.qt.works"), names(q.contract.works_names), true),
      kv(t("qltc.qt.partner"), q.partner ? `${q.partner.code} – ${q.partner.name}` : none, true), kv(t("qltc.qt.currency"), q.contract.currency, true),
      kv(t("qltc.qt.fSigner"), q.signer_name || none), kv(t("qltc.qt.fTitle"), q.signer_title_name || none),
      kv(t("qltc.qt.fAuthNo"), q.auth_no || none), kv(t("qltc.qt.fAuthDate"), q.auth_date ? date(q.auth_date) : none),
      kv(t("qltc.qt.contractEx"), money(v.contract_ex), true), kv(t("qltc.qt.appendixEx"), money(v.appendix_ex), true), kv(t("qltc.qt.changeEx"), money(v.change_ex), true),
      kv(t("qltc.qt.settledEx"), money(v.settled_ex), true), kv(t("qltc.qt.tax"), `${v.tax_rate_bp / 100}%`, true), kv(t("qltc.qt.settledIncl"), money(v.settled_incl), true),
      kv(t("qltc.qt.paidBefore"), money(v.paid_before), true),
      kv(t("qltc.qt.retention"), `${money(v.retention)}${v.retention_bp ? ` (${v.retention_bp / 100}%)` : ""}`, true),
      kv(t("qltc.qt.fGuarantee"), q.guarantee ? badge("ok", t("qltc.qt.yes")) : badge("neutral", t("qltc.qt.no"))), kv(t("qltc.qt.guaranteeValue"), money(v.guarantee_value), true),
      kv(t("qltc.qt.fWarrantyStart"), q.warranty_start ? date(q.warranty_start) : none), kv(t("qltc.qt.warrantyMonths"), v.warranty_months ?? none, true),
      kv(t("qltc.qt.warrantyEnd"), v.warranty_end ? date(v.warranty_end) : none, true),
      kv(t("qltc.qt.payNow"), h("strong", {}, money(v.pay_now)), true),
      kv(t("qltc.qt.process"), q.process ? q.process.name : none), kv(t("qltc.qt.fNote"), q.note || none),
      kv(t("qltc.qt.submittedFlag"), q.submitted ? badge("ok", t("qltc.qt.yes")) : badge("neutral", t("qltc.qt.no")), true)];
    const notices = [];
    if (!canEdit && data.can_edit && !q.submitted) notices.push(h("p", { class: "hint" }, t("qltc.qt.ownerOnly")));
    if (q.submitted) notices.push(h("p", { class: "hint" }, t("qltc.qt.locked")));
    if (q.blockers?.length && data.can_submit) notices.push(h("div", { class: "warn-box", role: "note" }, h("strong", {}, t("qltc.qt.blockersTitle")), h("ul", {}, ...q.blockers.map((b) => h("li", {}, b)))));

    const lineTable = dataTable({
      caption: t("qltc.qt.linesTitle"), stickyFirst: true, rowClass: (l) => (l.is_group ? "row-group" : null),
      columns: [
        { key: "seq", label: t("qltc.qt.colSeq"), render: (l) => h("span", { class: "cell-title" }, l.seq) },
        { key: "item", label: t("qltc.qt.colItem"), render: (l) => h("span", {}, l.item, l.is_group ? [" ", badge("neutral", t("qltc.qt.group"))] : null, l.locked ? [" ", h("span", { class: "tag-auto" }, t("qltc.qt.lockedTag"))] : null) },
        { key: "unit", label: t("qltc.qt.colUnit"), render: (l) => l.unit || "" },
        { key: "contract_qty", label: t("qltc.qt.colCQty"), align: "right", render: (l) => (l.is_group || l.formula ? "" : l.contract_qty) },
        { key: "unit_price", label: t("qltc.qt.colPrice"), align: "right", render: (l) => (l.is_group || l.formula ? "" : money(l.unit_price)) },
        { key: "work_qty", label: t("qltc.qt.colQty"), align: "right", render: (l) => (l.is_group || l.formula ? "" : l.work_qty) },
        { key: "formula", label: t("qltc.qt.colFormula"), render: (l) => l.formula || "" },
        { key: "amount", label: t("qltc.qt.colAmount"), align: "right", render: (l) => money(l.amount) },
        canEdit ? { key: "act", label: "", className: "sticky-last", render: (l) => h("button", { type: "button", class: "cb-btn sm", onclick: () => lineDialog(l) }, t("common.edit")) } : null,
      ].filter(Boolean),
      rows: q.lines, empty: { title: canEdit ? t("qltc.qt.lineEmpty") : t("qltc.qt.lineEmptyView"), hint: canEdit ? t("qltc.qt.lineEmptyHint") : "", iconName: "grid" },
    });
    const lineBar = canEdit ? h("div", { class: "toolbar" },
      h("button", { type: "button", class: "cb-btn primary", onclick: () => lineDialog(null) }, icon("plus", 14), t("qltc.qt.addLine")), h("span", { class: "hint" }, t("qltc.qt.billNote"))) : null;

    const docRow = (d, can) => h("li", {}, h("span", { class: "acct-main" }, fileLink(d.name, `/api${base}/docs/${d.id}/download`), ` · ${datetime(d.at)}`),
      can ? h("button", { type: "button", class: "cb-btn sm", onclick: () => removeDoc(d) }, t("qltc.qt.docRemove")) : null);
    const docs = q.docs.filter((d) => d.kind === "TAI_LIEU");
    const signed = q.docs.filter((d) => d.kind === "DA_KY");
    const canSigned = data.can_attach && q.status === "DA_DUYET";
    const docsBox = h("div", { class: "stack" }, h("h3", { class: "sub-title" }, t("qltc.qt.docsTitle")),
      docs.length ? h("ul", { class: "acct-list" }, ...docs.map((d) => docRow(d, canEdit))) : h("p", { class: "hint" }, t("qltc.qt.docNone")),
      canEdit ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: () => addDoc("TAI_LIEU") }, icon("plus", 14), t("qltc.qt.docAdd"))) : null,
      h("h3", { class: "sub-title" }, t("qltc.qt.signedTitle")), h("p", { class: "hint" }, t("qltc.qt.signedHint")),
      signed.length ? h("ul", { class: "acct-list" }, ...signed.map((d) => docRow(d, canSigned))) : h("p", { class: "hint" }, t("qltc.qt.signedNone")),
      canSigned ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: () => addDoc("DA_KY") }, icon("plus", 14), t("qltc.qt.signedAdd"))) : null);

    let approvalBox = null;
    if (inst) {
      const { timeline, history } = approvalTimeline(inst);
      approvalBox = panel(h("h3", { class: "sub-title" }, t("qltc.qt.approvalTitle")), timeline, history ? [h("h3", { class: "sub-title" }, t("qltc.approvals.history")), history] : null);
    }
    mount(root, pageHead(q.number, q.contract.number, t("qltc.qt.title")), h("div", { class: "row" }, badge(STATUS_KIND[q.status], q.status_name)),
      actions, panel(h("dl", { class: "kv" }, ...items), ...notices), approvalBox,
      panel(h("h3", { class: "sub-title" }, t("qltc.qt.linesTitle")), lineBar, lineTable), panel(docsBox));
  }

  async function editInfo() {
    const done = await openSettlementDialog(projectId, { item: (await api.get(base)).item });
    if (done) { toast(t("qltc.qt.updated"), { type: "ok" }); load(); }
  }

  async function loadBill() {
    if (!(await confirmBox(t("qltc.qt.loadBillTitle"), t("qltc.qt.loadBillMsg"), { okText: t("qltc.qt.loadBillOk") }))) return;
    try { await api.post(`${base}/load-bill`, {}); toast(t("qltc.qt.billLoaded"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function lineDialog(line) {
    const lockedLine = !!line?.locked;
    const input = (name, value, max, disabled = false) => h("input", { type: "text", name, autocomplete: "off", maxlength: String(max), value: value || "", disabled });
    const seq = input("seq", line?.seq, 30, lockedLine);
    const item = input("item", line?.item, 500, lockedLine);
    const unit = input("unit", line?.unit, 30, lockedLine);
    const cqty = h("input", { type: "text", name: "cqty", inputmode: "decimal", autocomplete: "off", value: line ? line.contract_qty : "", disabled: lockedLine });
    const price = moneyInput("price", line ? line.unit_price : "", { disabled: lockedLine });
    const wqty = h("input", { type: "text", name: "wqty", inputmode: "decimal", autocomplete: "off", value: line ? line.work_qty : "" });
    const formulaIn = input("formula", line?.formula, 300, lockedLine);
    const note = input("note", line?.note, 500);
    const done = await modal({
      title: line ? t("qltc.qt.lineTitleEdit", { seq: line.seq }) : t("qltc.qt.lineTitleAdd"), okText: line ? t("common.save") : t("common.add"), wide: true,
      body: h("div", { class: "stack" },
        h("div", { class: "cb-cols" }, field(t("qltc.qt.fSeq"), seq, t("qltc.qt.seqHint")), field(t("qltc.qt.fUnit"), unit)), field(t("qltc.qt.fItem"), item),
        h("div", { class: "cb-cols" }, field(t("qltc.qt.fCQty"), cqty), field(t("qltc.qt.fPrice"), price)), field(t("qltc.qt.fQty"), wqty, t("qltc.qt.qtyHint")),
        field(t("qltc.qt.fFormula"), formulaIn), field(t("qltc.qt.fLineNote"), note)),
      onSubmit: () => {
        const data = lockedLine ? { wqty: wqty.value.trim() || "0", note: note.value }
          : { seq: seq.value, item: item.value, unit: unit.value, cqty: cqty.value.trim() || "0", price: moneyValue(price) || "0", wqty: wqty.value.trim() || "0", formula: formulaIn.value, note: note.value };
        return line ? api.patch(`${base}/lines/${line.id}`, { ...data, version: line.version }) : api.post(`${base}/lines`, data);
      },
    });
    if (done) { toast(line ? t("qltc.qt.lineSaved") : t("qltc.qt.lineAdded"), { type: "ok" }); load(); }
  }

  async function submit(q) {
    if (!q.process) { toast(t("qltc.qt.noProcess"), { type: "error", ms: 7000 }); return; }
    let info;
    try { info = await api.get(`${base}/approvers`); } catch (error) { reportError(error); return; }
    const label = (x) => t("qltc.qt.stepLine", { n: x.seq, level: x.level, department: x.department, days: x.days });
    const selects = info.steps.map((x) => h("select", { "aria-label": label(x) }, h("option", { value: "" }, t("qltc.qt.anyone")), ...x.users.map((u) => h("option", { value: String(u.id) }, `${u.full_name} – ${u.email}`))));
    const done = await modal({
      title: t("qltc.qt.submitTitle"), message: t("qltc.qt.submitLead"), okText: t("qltc.qt.submitOk"), wide: true,
      body: h("div", { class: "stack" }, ...info.steps.map((x, i) => field(label(x), selects[i], x.users.length ? "" : t("qltc.qt.noUsers")))),
      onSubmit: () => {
        const assignees = {};
        info.steps.forEach((x, i) => { if (selects[i].value) assignees[x.seq] = Number(selects[i].value); });
        return api.post(`${base}/submit`, { assignees });
      },
    });
    if (done) { toast(t("qltc.qt.submitted"), { type: "ok" }); load(); }
  }

  async function remove(q) {
    if (!(await confirmBox(t("qltc.qt.removeTitle", { no: q.number }), t("qltc.qt.removeMsg"), { okText: t("qltc.qt.removeOk"), danger: true }))) return;
    try { await api.post(`${base}/remove`, {}); toast(t("qltc.qt.removed"), { type: "ok" }); navigate("/hop-dong/quyet-toan"); } catch (error) { reportError(error); }
  }

  async function addDoc(kind) {
    let file = null;
    const picker = createFilePicker({ accept: [".pdf", ".png", ".jpg", ".jpeg", ".docx", ".doc", ".xlsx", ".xls"], onChange: (f) => { file = f[0] || null; } });
    const title = kind === "DA_KY" ? t("qltc.qt.signedAdd") : t("qltc.qt.docAdd");
    const done = await modal({
      title, okText: title, body: h("div", { class: "stack" }, h("p", { class: "hint" }, t("qltc.qt.docPick")), picker.element),
      onSubmit: () => {
        if (!file) return false;
        const fd = new FormData();
        fd.append("file", file);
        fd.append("kind", kind);
        return api.upload(`${base}/docs`, fd);
      },
    });
    if (done) { toast(t("qltc.qt.docAdded"), { type: "ok" }); load(); }
  }

  async function removeDoc(d) {
    if (!(await confirmBox(t("qltc.qt.removeDocTitle", { name: d.name }), t("qltc.qt.removeDocMsg"), { okText: t("qltc.qt.removeDocOk"), danger: true }))) return;
    try { await api.post(`${base}/docs/${d.id}/remove`, {}); toast(t("qltc.qt.docRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  await load();
  return root;
}
