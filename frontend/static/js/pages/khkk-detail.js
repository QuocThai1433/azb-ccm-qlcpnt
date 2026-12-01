// Một bản kế hoạch ký kết hợp đồng (spec 014): đầu hồ sơ theo đúng STT của sổ tay, đường duyệt, dòng chi tiết, bản đã ký.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, datetime, money } from "../fmt.js";
import { navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { fileLink } from "../ui/filelink.js";
import { createFilePicker } from "../ui/filepicker.js";
import { field, moneyInput, moneyValue } from "../ui/forms.js";
import { approvalTimeline } from "../ui/approval-timeline.js";
import { openImport } from "../ui/import-dialog.js";
import { openPlanDialog } from "../ui/khkk-form.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND, detailLink } from "./khkk.js";

export async function render({ query }) {
  const projectId = state.projectId;
  const planId = Number(query.id) || null;
  if (projectId == null || !planId) {
    return h("section", { class: "stack" }, pageHead(t("qltc.khkk.title"), t("qltc.khkk.titleEm")),
      emptyState({ title: t("qltc.khkk.pickProject"), hint: t("qltc.khkk.pickProjectHint"), iconName: "folder" }));
  }
  const base = `/projects/${projectId}/khkk/${planId}`;
  const root = h("section", { class: "stack" });
  let partners = null;

  async function load() {
    mount(root, loadingState());
    try {
      const data = await api.get(base);
      let inst = null;
      if (data.plan.approval_id) {
        try { inst = (await api.get(`/approval/instances/${data.plan.approval_id}`)).instance; } catch { inst = null; }
      }
      paint(data, inst);
    } catch (error) {
      mount(root, errorState(error, load));
    }
  }

  function paint(data, inst) {
    const p = data.plan;
    const mine = data.is_admin || p.created_by === data.me;
    const canEdit = data.can_edit && mine && !p.submitted;       // chỉ sửa hồ sơ do mình lập và chưa gửi duyệt
    const canRevise = data.can_edit && p.status === "DA_DUYET" && p.is_latest;

    const actions = h("div", { class: "toolbar" },
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: editInfo }, t("qltc.khkk.editInfo")) : null,
      data.can_submit && !p.submitted ? h("button", { type: "button", class: "cb-btn primary", onclick: () => submit(p) }, t("qltc.khkk.submit")) : null,
      canRevise ? h("button", { type: "button", class: "cb-btn primary", onclick: revise }, t("qltc.khkk.revise")) : null,
      h("a", { class: "cb-btn", href: `/api${base}/export`, download: "" }, icon("download", 14), t("qltc.khkk.export")),
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: () => remove(p) }, t("qltc.khkk.remove")) : null,
      h("a", { class: "cb-btn", href: "/hop-dong/ke-hoach-ky-ket" }, t("qltc.khkk.backToList")));

    const kv = (label, value, auto = false) => h("div", {}, h("dt", {}, label, auto ? h("span", { class: "tag-auto" }, t("qltc.khkk.auto")) : null), h("dd", {}, value ?? ""));
    // Thứ tự và tên đúng 11 trường của sổ tay mục 1.2 (01 đến 11).
    const header = h("dl", { class: "kv" },
      kv(t("qltc.khkk.fDate"), date(p.date)),
      kv(t("qltc.khkk.number"), `${p.number} · ${t("qltc.khkk.revisionOf", { n: p.revision })}`, true),
      kv(t("qltc.khkk.fPackage"), p.package_name || p.package),
      kv(t("qltc.khkk.investor"), p.investor || t("qltc.khkk.none"), true),
      kv(t("qltc.khkk.fStage"), p.stage_name || t("qltc.khkk.none")),
      kv(t("qltc.khkk.address"), p.address || t("qltc.khkk.none"), true),
      kv(t("qltc.khkk.fProcess"), p.process ? p.process.name : t("qltc.khkk.none")),
      kv(t("qltc.khkk.signTotal"), h("strong", {}, money(p.sign_total)), true),
      kv(t("qltc.khkk.payTotal"), h("strong", {}, money(p.payment_total)), true),
      kv(t("qltc.khkk.signedCopy"), p.signed_files.length ? p.signed_files.map((f) => fileLink(f.name, `/api${base}/signed/${f.id}/download`)) : t("qltc.khkk.none")),
      kv(t("qltc.khkk.submittedFlag"), p.submitted ? badge("ok", t("qltc.khkk.yes")) : badge("neutral", t("qltc.khkk.no")), true));

    const notices = [];
    if (!canEdit && data.can_edit && !p.submitted) notices.push(h("p", { class: "hint" }, t("qltc.khkk.ownerOnly")));
    if (p.submitted) notices.push(h("p", { class: "hint" }, t("qltc.khkk.locked")));

    const lineTable = dataTable({
      caption: t("qltc.khkk.lines"),
      stickyFirst: true,
      columns: [
        { key: "seq", label: t("qltc.khkk.colSeq"), render: (l) => h("span", { class: "cell-title" }, l.seq) },
        { key: "partner_name", label: t("qltc.khkk.colPartner"), render: (l) => h("span", {}, h("strong", {}, l.partner_code), " ", l.partner_name) },
        { key: "work", label: t("qltc.khkk.colWork") },
        { key: "sign_value", label: t("qltc.khkk.colLineSign"), align: "right", render: (l) => money(l.sign_value) },
        { key: "payment_value", label: t("qltc.khkk.colLinePay"), align: "right", render: (l) => money(l.payment_value) },
        { key: "note", label: t("qltc.khkk.colNote"), render: (l) => l.note || "" },
        canEdit ? { key: "act", label: "", className: "sticky-last", render: (l) => h("span", { class: "row" },
          h("button", { type: "button", class: "cb-btn sm", onclick: () => lineDialog(l) }, t("qltc.khkk.editLine")),
          h("button", { type: "button", class: "cb-btn sm", onclick: () => removeLine(l) }, t("qltc.khkk.removeLine"))) } : null,
      ].filter(Boolean),
      rows: p.lines,
      empty: { title: canEdit ? t("qltc.khkk.lineEmpty") : t("qltc.khkk.lineEmptyView"), hint: canEdit ? t("qltc.khkk.lineEmptyHint") : "", iconName: "grid" },
    });

    const lineBar = canEdit ? h("div", { class: "toolbar" },
      h("button", { type: "button", class: "cb-btn primary", onclick: () => lineDialog(null) }, icon("plus", 14), t("qltc.khkk.addLine")),
      h("button", { type: "button", class: "cb-btn", onclick: importLines }, t("qltc.khkk.importLines"))) : null;

    const signedBox = h("div", { class: "stack" }, h("h3", { class: "sub-title" }, t("qltc.khkk.signedTitle")),
      p.signed_files.length
        ? h("ul", { class: "acct-list" }, ...p.signed_files.map((f) => h("li", {},
          h("span", { class: "acct-main" }, fileLink(f.name, `/api${base}/signed/${f.id}/download`), ` · ${datetime(f.at)}`),
          data.can_attach ? h("button", { type: "button", class: "cb-btn sm", onclick: () => removeSigned(f) }, t("qltc.khkk.signedRemove")) : null)))
        : h("p", { class: "hint" }, p.status === "DA_DUYET" ? t("qltc.khkk.signedNone") : t("qltc.khkk.signedWait")),
      data.can_attach && p.status === "DA_DUYET" ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: addSigned }, icon("plus", 14), t("qltc.khkk.signedAdd"))) : null);

    let approvalBox = null;
    if (inst) {
      const { timeline, history } = approvalTimeline(inst);
      approvalBox = panel(h("h3", { class: "sub-title" }, t("qltc.khkk.approvalTitle")), timeline,
        history ? [h("h3", { class: "sub-title" }, t("qltc.approvals.history")), history] : null);
    }

    mount(root,
      pageHead(p.number, t("qltc.khkk.revisionOf", { n: p.revision }), `${p.package_name || p.package}${p.is_latest ? "" : ` · ${t("qltc.khkk.notLatest")}`}`),
      h("div", { class: "row" }, badge(STATUS_KIND[p.status], p.status_name)),
      actions,
      panel(header, ...notices),
      approvalBox,
      panel(h("h3", { class: "sub-title" }, t("qltc.khkk.lines")), lineBar, lineTable),
      panel(signedBox));
  }

  async function editInfo() {
    const plan = (await api.get(base)).plan;
    const done = await openPlanDialog(projectId, plan);
    if (done) { toast(t("qltc.khkk.updated"), { type: "ok" }); load(); }
  }

  async function lineDialog(line) {
    if (!partners) partners = (await api.get("/qltc/partners", { include_inactive: false })).items;
    const list = partners.some((x) => x.id === line?.partner_id) || !line ? partners : [...partners, { id: line.partner_id, code: line.partner_code, name: line.partner_name }];
    const seq = h("input", { type: "text", name: "seq", autocomplete: "off", maxlength: "30", value: line?.seq || "" });
    const partner = h("select", { name: "partner_id", "data-search": "" }, h("option", { value: "" }, t("qltc.khkk.pickPartner")),
      ...list.map((x) => h("option", { value: String(x.id), selected: line?.partner_id === x.id }, `${x.code} – ${x.name}`)));
    const work = h("input", { type: "text", name: "work", autocomplete: "off", maxlength: "500", value: line?.work || "" });
    const sign = moneyInput("sign_value", line ? line.sign_value : "");
    const pay = moneyInput("payment_value", line ? line.payment_value : "");
    const note = h("input", { type: "text", name: "note", autocomplete: "off", maxlength: "500", value: line?.note || "" });
    const done = await modal({
      title: line ? t("qltc.khkk.lineTitleEdit", { seq: line.seq }) : t("qltc.khkk.lineTitleAdd"), okText: line ? t("common.save") : t("common.add"), wide: true,
      body: h("div", { class: "stack" },
        h("div", { class: "cb-cols" }, field(t("qltc.khkk.fSeq"), seq, t("qltc.khkk.seqHint")), field(t("qltc.khkk.fPartner"), partner)),
        field(t("qltc.khkk.fWork"), work),
        h("div", { class: "cb-cols" }, field(t("qltc.khkk.fSign"), sign), field(t("qltc.khkk.fPay"), pay)),
        field(t("qltc.khkk.fLineNote"), note)),
      onSubmit: () => {
        const body = { seq: seq.value, partner_id: partner.value ? Number(partner.value) : null, work: work.value,
          sign_value: moneyValue(sign), payment_value: moneyValue(pay), note: note.value };
        return line ? api.patch(`${base}/lines/${line.id}`, { ...body, version: line.version }) : api.post(`${base}/lines`, body);
      },
    });
    if (done) { toast(line ? t("qltc.khkk.lineSaved") : t("qltc.khkk.lineAdded"), { type: "ok" }); load(); }
  }

  async function removeLine(line) {
    if (!(await confirmBox(t("qltc.khkk.removeLineTitle", { seq: line.seq }), t("qltc.khkk.removeLineMsg"), { okText: t("qltc.khkk.removeLineOk"), danger: true }))) return;
    try { await api.post(`${base}/lines/${line.id}/remove`, {}); toast(t("qltc.khkk.lineRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function importLines() {
    const done = await openImport({ title: t("qltc.khkk.importTitle"), url: `${base}/import`, columns: t("qltc.khkk.importColumns"),
      templateUrl: `/api/projects/${projectId}/khkk/import-template` });
    if (done?.imported) { toast(t("qltc.khkk.imported", { n: done.imported }), { type: "ok" }); load(); }
  }

  async function submit(plan) {
    if (!plan.process) { toast(t("qltc.khkk.noProcess"), { type: "error", ms: 7000 }); return; }
    let info;
    try { info = await api.get(`${base}/approvers`); } catch (error) { reportError(error); return; }
    const selects = info.steps.map((s) => h("select", { "aria-label": t("qltc.khkk.stepLine", { n: s.seq, level: s.level, department: s.department, days: s.days }) },
      h("option", { value: "" }, t("qltc.khkk.anyone")), ...s.users.map((u) => h("option", { value: String(u.id) }, `${u.full_name} – ${u.email}`))));
    const done = await modal({
      title: t("qltc.khkk.submitTitle"), message: t("qltc.khkk.submitLead"), okText: t("qltc.khkk.submitOk"), wide: true,
      body: h("div", { class: "stack" }, ...info.steps.map((s, i) => field(t("qltc.khkk.stepLine", { n: s.seq, level: s.level, department: s.department, days: s.days }), selects[i],
        s.users.length ? "" : t("qltc.khkk.noUsers")))),
      onSubmit: () => {
        const assignees = {};
        info.steps.forEach((s, i) => { if (selects[i].value) assignees[s.seq] = Number(selects[i].value); });
        return api.post(`${base}/submit`, { assignees });
      },
    });
    if (done) { toast(t("qltc.khkk.submitted"), { type: "ok" }); load(); }
  }

  async function revise() {
    if (!(await confirmBox(t("qltc.khkk.reviseTitle"), t("qltc.khkk.reviseMsg"), { okText: t("qltc.khkk.reviseOk") }))) return;
    try {
      const done = await api.post(`${base}/revise`, {});
      toast(t("qltc.khkk.revised"), { type: "ok" });
      navigate(detailLink(projectId, done.plan.id));
    } catch (error) { reportError(error); }
  }

  async function remove(plan) {
    if (!(await confirmBox(t("qltc.khkk.removeTitle", { no: plan.number }), t("qltc.khkk.removeMsg"), { okText: t("qltc.khkk.removeOk"), danger: true }))) return;
    try { await api.post(`${base}/remove`, {}); toast(t("qltc.khkk.removed"), { type: "ok" }); navigate("/hop-dong/ke-hoach-ky-ket"); } catch (error) { reportError(error); }
  }

  async function addSigned() {
    let file = null;
    const picker = createFilePicker({ accept: [".pdf", ".png", ".jpg", ".jpeg"], onChange: (f) => { file = f[0] || null; } });
    const done = await modal({
      title: t("qltc.khkk.signedAdd"), okText: t("qltc.khkk.signedAdd"),
      body: h("div", { class: "stack" }, h("p", { class: "hint" }, t("qltc.khkk.signedPick")), picker.element),
      onSubmit: () => {
        if (!file) return false;
        const fd = new FormData();
        fd.append("file", file);
        return api.upload(`${base}/signed`, fd);
      },
    });
    if (done) { toast(t("qltc.khkk.signedAdded"), { type: "ok" }); load(); }
  }

  async function removeSigned(f) {
    if (!(await confirmBox(t("qltc.khkk.signedRemoveTitle", { name: f.name }), t("qltc.khkk.signedRemoveMsg"), { okText: t("qltc.khkk.signedRemoveOk"), danger: true }))) return;
    try { await api.post(`${base}/signed/${f.id}/remove`, {}); toast(t("qltc.khkk.signedRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  await load();
  return root;
}
