// Một thanh toán (spec 017): đầu hồ sơ theo STT của sổ tay, các giá trị tự tính, bill hoặc chi tiết, tài liệu, đường duyệt.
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
import { openImport } from "../ui/import-dialog.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { openPaymentDialog } from "../ui/payment-form.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";
import { payLink } from "./payments.js";

export async function render({ query }) {
  const projectId = state.projectId;
  const id = Number(query.id) || null;
  if (projectId == null || !id) {
    return h("section", { class: "stack" }, pageHead(t("qltc.pay.title"), t("qltc.pay.titleEm")),
      emptyState({ title: t("qltc.pay.pickProject"), hint: t("qltc.pay.pickProjectHint"), iconName: "folder" }));
  }
  const base = `/projects/${projectId}/payments/${id}`;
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
    const p = data.item;
    const bill = p.kind === "NTP";
    const v = p.values;
    const mine = data.is_admin || p.created_by === data.me;
    const canEdit = data.can_edit && mine && !p.submitted;       // chỉ sửa hồ sơ do mình lập và chưa gửi duyệt
    const canNotice = data.can_notice && bill && !p.submitted;

    const actions = h("div", { class: "toolbar" },
      bill ? h("a", { class: "cb-btn", href: `/api${base}/print`, download: "" }, icon("download", 14), t("qltc.out.printNotice")) : null,
      h("a", { class: "cb-btn", href: `/api${base}/export`, download: "" }, icon("download", 14), t("qltc.out.exportExcel")),
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: editInfo }, t("qltc.pay.editInfo")) : null,
      canEdit && p.can_load ? h("button", { type: "button", class: "cb-btn", onclick: () => loadBill(p) }, t("qltc.pay.loadBill")) : null,
      data.can_submit && !p.submitted ? h("button", { type: "button", class: "cb-btn primary", onclick: () => submit(p) }, t("qltc.pay.submit")) : null,
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: () => remove(p) }, t("qltc.pay.remove")) : null,
      h("a", { class: "cb-btn", href: "/hop-dong/thanh-toan" }, t("qltc.pay.backToList")));

    const kv = (label, value, auto = false) => h("div", {}, h("dt", {}, label, auto ? h("span", { class: "tag-auto" }, t("qltc.pay.auto")) : null), h("dd", {}, value ?? ""));
    const none = t("qltc.pay.none");
    const auto = (label, value, isAuto) => h("div", {}, h("dt", {}, label, h("span", { class: "tag-auto" }, isAuto ? t("qltc.pay.autoValue") : t("qltc.pay.manualValue"))), h("dd", {}, value));
    const submittedKv = kv(t("qltc.pay.submittedFlag"), p.submitted ? badge("ok", t("qltc.pay.yes")) : badge("neutral", t("qltc.pay.no")), true);
    let items;
    if (bill) {
      items = [
        kv(t("qltc.pay.fDate"), date(p.date)), kv(t("qltc.pay.number"), p.number, true), kv(t("qltc.pay.fPackage"), p.package_name || p.package),
        kv(t("qltc.pay.fContract"), p.contract ? h("a", { href: link("/hop-dong/hop-dong/chi-tiet", { id: p.contract.id, project: projectId }) }, p.contract.number) : t("qltc.pay.noContract")),
        kv(t("qltc.pay.partner"), p.partner ? `${p.partner.code} – ${p.partner.name}` : none, !!p.contract),
        kv(t("qltc.pay.requestNo"), `${p.request_no}${p.prev ? ` (${t("qltc.pay.prevPayment")}: ${p.prev.number})` : ""}`, true),
        kv(t("qltc.pay.fWorks"), p.works_names.length ? p.works_names.join(", ") : none), kv(t("qltc.pay.fType"), `${p.pay_type}: ${p.pay_type_name || ""}`),
        kv(t("qltc.pay.contractType"), p.contract?.contract_type_name || none, true),
        kv(t("qltc.pay.initial"), p.contract ? money(v.contract_incl) : none, true), kv(t("qltc.pay.adjust"), p.contract ? money(v.adjust_incl) : none, true),
        kv(t("qltc.pay.adjusted"), p.contract ? money(v.adjusted_incl) : none, true),
        kv(t("qltc.pay.contractTotal"), money(v.contract_total), true), kv(t("qltc.pay.done"), money(v.done_ex), true), kv(t("qltc.pay.doneIncl"), money(v.done_incl), true),
        auto(t("qltc.pay.advance"), money(v.advance), v.advance_auto), auto(t("qltc.pay.recoup"), money(v.recoup), v.recoup_auto),
        kv(t("qltc.pay.toDate"), money(v.total_to_date), true), kv(t("qltc.pay.prevTotal"), money(v.prev_total), true),
        kv(t("qltc.pay.request"), h("strong", {}, money(v.request)), true),
        kv(t("qltc.pay.fProcess"), p.process ? p.process.name : none), kv(t("qltc.pay.fNote"), p.note || none), submittedKv];
    } else {
      items = [
        kv(t("qltc.pay.fDate"), date(p.date)), kv(t("qltc.pay.number"), p.number, true), kv(t("qltc.pay.fType"), `${p.pay_type}: ${p.pay_type_name || ""}`), kv(t("qltc.pay.fPackage"), p.package_name || p.package),
        p.custodian ? kv(t("qltc.pay.fCustodian"), p.custodian.full_name) : null,
        kv(t("qltc.pay.requestNo"), String(p.request_no), !p.is_first), kv(t("qltc.pay.fProcess"), p.process ? p.process.name : none),
        kv(t("qltc.pay.prevTotal"), money(v.prev_total), !p.is_first), kv(t("qltc.pay.thisPeriod"), money(v.this), true), kv(t("qltc.pay.toDate"), h("strong", {}, money(v.total_to_date)), true),
        kv(t("qltc.pay.fNote"), p.note || none), submittedKv];
    }
    const notices = [];
    if (!canEdit && data.can_edit && !p.submitted) notices.push(h("p", { class: "hint" }, t("qltc.pay.ownerOnly")));
    if (p.submitted) notices.push(h("p", { class: "hint" }, t("qltc.pay.locked")));
    if (p.blockers?.length && data.can_submit) notices.push(h("div", { class: "warn-box", role: "note" }, h("strong", {}, t("qltc.pay.blockersTitle")), h("ul", {}, ...p.blockers.map((b) => h("li", {}, b)))));

    const lineTable = bill
      ? dataTable({
        caption: t("qltc.pay.linesTitleBill"), stickyFirst: true, rowClass: (l) => (l.is_group ? "row-group" : null),
        columns: [
          { key: "seq", label: t("qltc.pay.colSeq"), render: (l) => h("span", { class: "cell-title" }, l.seq) },
          { key: "item", label: t("qltc.pay.colItem"), render: (l) => h("span", {}, l.item, l.is_group ? [" ", badge("neutral", t("qltc.pay.group"))] : null, l.locked ? [" ", h("span", { class: "tag-auto" }, t("qltc.pay.lockedTag"))] : null) },
          { key: "unit", label: t("qltc.pay.colUnit"), render: (l) => l.unit || "" },
          { key: "contract_qty", label: t("qltc.pay.colCQty"), align: "right", render: (l) => (l.is_group || l.formula ? "" : l.contract_qty) },
          { key: "unit_price", label: t("qltc.pay.colPrice"), align: "right", render: (l) => (l.is_group || l.formula ? "" : money(l.unit_price)) },
          { key: "work_qty", label: t("qltc.pay.colWQty"), align: "right", render: (l) => (l.is_group || l.formula ? "" : l.work_qty) },
          { key: "formula", label: t("qltc.pay.colFormula"), render: (l) => l.formula || "" },
          { key: "amount", label: t("qltc.pay.colAmount"), align: "right", render: (l) => money(l.amount) },
          canEdit ? { key: "act", label: "", className: "sticky-last", render: (l) => h("button", { type: "button", class: "cb-btn sm", onclick: () => lineDialog(l, p) }, t("common.edit")) } : null,
        ].filter(Boolean),
        rows: p.lines, empty: { title: canEdit ? t("qltc.pay.lineEmpty") : t("qltc.pay.lineEmptyView"), hint: canEdit ? t("qltc.pay.lineEmptyBill") : "", iconName: "grid" },
      })
      : dataTable({
        caption: t("qltc.pay.linesTitleDetail"), stickyFirst: true,
        columns: [
          { key: "seq", label: t("qltc.pay.colSeq"), render: (l) => h("span", { class: "cell-title" }, l.seq) },
          { key: "item", label: t("qltc.pay.colContent") },
          { key: "amount", label: t("qltc.pay.colMoney"), align: "right", render: (l) => money(l.amount) },
          { key: "note", label: t("qltc.pay.colNote"), render: (l) => l.note || "" },
          canEdit ? { key: "act", label: "", className: "sticky-last", render: (l) => h("span", { class: "row" },
            h("button", { type: "button", class: "cb-btn sm", onclick: () => lineDialog(l, p) }, t("common.edit")),
            h("button", { type: "button", class: "cb-btn sm", onclick: () => removeLine(l) }, t("qltc.pay.removeLineOk"))) } : null,
        ].filter(Boolean),
        rows: p.lines, empty: { title: canEdit ? t("qltc.pay.lineEmpty") : t("qltc.pay.lineEmptyView"), hint: canEdit ? t("qltc.pay.lineEmptyDetail") : "", iconName: "grid" },
      });
    const lineBar = canEdit ? h("div", { class: "toolbar" },
      h("button", { type: "button", class: "cb-btn primary", onclick: () => lineDialog(null, p) }, icon("plus", 14), t("qltc.pay.addLine")),
      h("button", { type: "button", class: "cb-btn", onclick: () => importLines(p) }, t("qltc.pay.importLines")),
      bill ? h("span", { class: "hint" }, t("qltc.pay.billNote")) : null) : null;

    const docRow = (d, can) => h("li", {}, h("span", { class: "acct-main" }, fileLink(d.name, `/api${base}/docs/${d.id}/download`), ` · ${datetime(d.at)}`),
      can ? h("button", { type: "button", class: "cb-btn sm", onclick: () => removeDoc(d) }, t("qltc.pay.docRemove")) : null);
    const docs = p.docs.filter((d) => d.kind === "TAI_LIEU");
    const notices2 = p.docs.filter((d) => d.kind === "THONG_BAO");
    const docsBox = h("div", { class: "stack" }, h("h3", { class: "sub-title" }, t("qltc.pay.docsTitle")),
      docs.length ? h("ul", { class: "acct-list" }, ...docs.map((d) => docRow(d, canEdit))) : h("p", { class: "hint" }, t("qltc.pay.docNone")),
      canEdit ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: () => addDoc("TAI_LIEU") }, icon("plus", 14), t("qltc.pay.docAdd"))) : null,
      bill ? [h("h3", { class: "sub-title" }, t("qltc.pay.noticeTitle")), h("p", { class: "hint" }, t("qltc.pay.noticeHint")),
        notices2.length ? h("ul", { class: "acct-list" }, ...notices2.map((d) => docRow(d, canNotice))) : h("p", { class: "hint" }, t("qltc.pay.noticeNone")),
        canNotice ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: () => addDoc("THONG_BAO") }, icon("plus", 14), t("qltc.pay.noticeAdd"))) : null] : null);

    let approvalBox = null;
    if (inst) {
      const { timeline, history } = approvalTimeline(inst);
      approvalBox = panel(h("h3", { class: "sub-title" }, t("qltc.pay.approvalTitle")), timeline, history ? [h("h3", { class: "sub-title" }, t("qltc.approvals.history")), history] : null);
    }
    mount(root,
      pageHead(p.number, `${t("qltc.pay.requestNo").toLowerCase()} ${p.request_no}`, p.kind_name),
      h("div", { class: "row" }, badge(STATUS_KIND[p.status], p.status_name)),
      actions, panel(h("dl", { class: "kv" }, ...items), ...notices), approvalBox,
      panel(h("h3", { class: "sub-title" }, bill ? t("qltc.pay.linesTitleBill") : t("qltc.pay.linesTitleDetail")), lineBar, lineTable),
      panel(docsBox));
  }

  async function editInfo() {
    const item = (await api.get(base)).item;
    const done = await openPaymentDialog(projectId, { item });
    if (done) { toast(t("qltc.pay.updated"), { type: "ok" }); load(); }
  }

  async function loadBill(p) {
    const from = p.is_first ? t("qltc.pay.loadBillFirst") : t("qltc.pay.loadBillNext");
    if (!(await confirmBox(t("qltc.pay.loadBillTitle"), t("qltc.pay.loadBillMsg", { from: from.toLowerCase() }), { okText: t("qltc.pay.loadBillOk") }))) return;
    try { await api.post(`${base}/load-bill`, {}); toast(t("qltc.pay.billLoaded"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function lineDialog(line, p) {
    const bill = p.kind === "NTP";
    const lockedLine = !!line?.locked;
    const input = (name, value, max, disabled = false) => h("input", { type: "text", name, autocomplete: "off", maxlength: String(max), value: value || "", disabled });
    const seq = input("seq", line?.seq, 30, lockedLine);
    const item = input("item", line?.item, 500, lockedLine);
    const unit = input("unit", line?.unit, 30, lockedLine);
    const cqty = h("input", { type: "text", name: "cqty", inputmode: "decimal", autocomplete: "off", value: line ? line.contract_qty : "", disabled: lockedLine });
    const price = moneyInput("price", line ? line.unit_price : "", { disabled: lockedLine });
    const wqty = h("input", { type: "text", name: "wqty", inputmode: "decimal", autocomplete: "off", value: line ? line.work_qty : "" });
    const formulaIn = input("formula", line?.formula, 300, lockedLine);
    const amount = moneyInput("amount", line ? line.amount : "", { negative: true });
    const note = input("note", line?.note, 500);
    const body = bill
      ? h("div", { class: "stack" },
        h("div", { class: "cb-cols" }, field(t("qltc.pay.fSeq"), seq, t("qltc.pay.seqHint")), field(t("qltc.pay.fUnit"), unit)),
        field(t("qltc.pay.fItem"), item),
        h("div", { class: "cb-cols" }, field(t("qltc.pay.fCQty"), cqty), field(t("qltc.pay.fPrice"), price)),
        field(t("qltc.pay.fWQty"), wqty, t("qltc.pay.wqtyHint")),
        field(t("qltc.pay.fFormula"), formulaIn), field(t("qltc.pay.fLineNote"), note))
      : h("div", { class: "stack" }, field(t("qltc.pay.fSeq"), seq, t("qltc.pay.seqHint")), field(t("qltc.pay.fContent"), item), field(t("qltc.pay.fAmount"), amount), field(t("qltc.pay.fLineNote"), note));
    const done = await modal({
      title: line ? t("qltc.pay.lineTitleEdit", { seq: line.seq }) : t("qltc.pay.lineTitleAdd"), okText: line ? t("common.save") : t("common.add"), wide: true, body,
      onSubmit: () => {
        let data;
        if (!bill) data = { seq: seq.value, item: item.value, amount: moneyValue(amount) || "0", note: note.value };
        else if (lockedLine) data = { wqty: wqty.value.trim() || "0", note: note.value };
        else data = { seq: seq.value, item: item.value, unit: unit.value, cqty: cqty.value.trim() || "0", price: moneyValue(price) || "0", wqty: wqty.value.trim() || "0", formula: formulaIn.value, note: note.value };
        return line ? api.patch(`${base}/lines/${line.id}`, { ...data, version: line.version }) : api.post(`${base}/lines`, data);
      },
    });
    if (done) { toast(line ? t("qltc.pay.lineSaved") : t("qltc.pay.lineAdded"), { type: "ok" }); load(); }
  }

  async function removeLine(line) {
    if (!(await confirmBox(t("qltc.pay.removeLineTitle", { seq: line.seq }), t("qltc.pay.removeLineMsg"), { okText: t("qltc.pay.removeLineOk"), danger: true }))) return;
    try { await api.post(`${base}/lines/${line.id}/remove`, {}); toast(t("qltc.pay.lineRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function importLines(p) {
    const bill = p.kind === "NTP";
    const done = await openImport({ title: t("qltc.pay.importTitle"), url: `${base}/import`, columns: bill ? t("qltc.pay.importColumnsBill") : t("qltc.pay.importColumnsDetail"),
      templateUrl: `/api/projects/${projectId}/payments/import-template?kind=${p.kind}` });
    if (done?.imported) { toast(t("qltc.pay.imported", { n: done.imported }), { type: "ok" }); load(); }
  }

  async function submit(p) {
    if (!p.process) { toast(t("qltc.pay.noProcess"), { type: "error", ms: 7000 }); return; }
    let info;
    try { info = await api.get(`${base}/approvers`); } catch (error) { reportError(error); return; }
    const label = (x) => t("qltc.pay.stepLine", { n: x.seq, level: x.level, department: x.department, days: x.days });
    const selects = info.steps.map((x) => h("select", { "aria-label": label(x) }, h("option", { value: "" }, t("qltc.pay.anyone")), ...x.users.map((u) => h("option", { value: String(u.id) }, `${u.full_name} – ${u.email}`))));
    const done = await modal({
      title: t("qltc.pay.submitTitle"), message: t("qltc.pay.submitLead"), okText: t("qltc.pay.submitOk"), wide: true,
      body: h("div", { class: "stack" }, ...info.steps.map((x, i) => field(label(x), selects[i], x.users.length ? "" : t("qltc.pay.noUsers")))),
      onSubmit: () => {
        const assignees = {};
        info.steps.forEach((x, i) => { if (selects[i].value) assignees[x.seq] = Number(selects[i].value); });
        return api.post(`${base}/submit`, { assignees });
      },
    });
    if (done) { toast(t("qltc.pay.submitted"), { type: "ok" }); load(); }
  }

  async function remove(p) {
    if (!(await confirmBox(t("qltc.pay.removeTitle", { no: p.number }), t("qltc.pay.removeMsg"), { okText: t("qltc.pay.removeOk"), danger: true }))) return;
    try { await api.post(`${base}/remove`, {}); toast(t("qltc.pay.removed"), { type: "ok" }); navigate("/hop-dong/thanh-toan"); } catch (error) { reportError(error); }
  }

  async function addDoc(kind) {
    let file = null;
    const picker = createFilePicker({ accept: [".pdf", ".png", ".jpg", ".jpeg", ".docx", ".doc", ".xlsx", ".xls"], onChange: (f) => { file = f[0] || null; } });
    const done = await modal({
      title: kind === "THONG_BAO" ? t("qltc.pay.noticeAdd") : t("qltc.pay.docAdd"), okText: kind === "THONG_BAO" ? t("qltc.pay.noticeAdd") : t("qltc.pay.docAdd"),
      body: h("div", { class: "stack" }, h("p", { class: "hint" }, t("qltc.pay.docPick")), picker.element),
      onSubmit: () => {
        if (!file) return false;
        const fd = new FormData();
        fd.append("file", file);
        fd.append("kind", kind);
        return api.upload(`${base}/docs`, fd);
      },
    });
    if (done) { toast(t("qltc.pay.docAdded"), { type: "ok" }); load(); }
  }

  async function removeDoc(d) {
    if (!(await confirmBox(t("qltc.pay.removeDocTitle", { name: d.name }), t("qltc.pay.removeDocMsg"), { okText: t("qltc.pay.removeDocOk"), danger: true }))) return;
    try { await api.post(`${base}/docs/${d.id}/remove`, {}); toast(t("qltc.pay.docRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  await load();
  return root;
}
