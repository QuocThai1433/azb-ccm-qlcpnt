// Một bản kế hoạch doanh thu chi phí, BCTC (spec 015): đầu hồ sơ theo sổ tay mục 2, đường duyệt, dòng, bản đã ký.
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
import { openPlanDialog } from "../ui/profit-plan-form.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";
import { detailLink, margin } from "./profit-plans.js";

export async function render({ query }) {
  const projectId = state.projectId;
  const planId = Number(query.id) || null;
  if (projectId == null || !planId) {
    return h("section", { class: "stack" }, pageHead(t("qltc.bc.title"), t("qltc.bc.titleEm")),
      emptyState({ title: t("qltc.bc.pickProject"), hint: t("qltc.bc.pickProjectHint"), iconName: "folder" }));
  }
  const base = `/projects/${projectId}/profit-plans/${planId}`;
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
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: editInfo }, t("qltc.bc.editInfo")) : null,
      data.can_submit && !p.submitted ? h("button", { type: "button", class: "cb-btn primary", onclick: () => submit(p) }, t("qltc.bc.submit")) : null,
      canRevise ? h("button", { type: "button", class: "cb-btn primary", onclick: revise }, t("qltc.bc.revise")) : null,
      h("a", { class: "cb-btn", href: `/api${base}/export`, download: "" }, icon("download", 14), t("qltc.bc.export")),
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: () => remove(p) }, t("qltc.bc.remove")) : null,
      h("a", { class: "cb-btn", href: "/hop-dong/doanh-thu-chi-phi" }, t("qltc.bc.backToList")));

    const kv = (label, value, auto = false) => h("div", {}, h("dt", {}, label, auto ? h("span", { class: "tag-auto" }, t("qltc.bc.auto")) : null), h("dd", {}, value ?? ""));
    // Thứ tự và tên đúng 11 trường của sổ tay mục 2.2 (01 đến 11).
    const header = h("dl", { class: "kv" },
      kv(t("qltc.bc.fDate"), date(p.date)),
      kv(t("qltc.bc.number"), `${p.number} · ${t("qltc.bc.revisionOf", { n: p.revision })}`, true),
      kv(t("qltc.bc.fPackage"), p.package_name || p.package),
      kv(t("qltc.bc.fItem"), p.item),
      kv(t("qltc.bc.fProcess"), p.process ? p.process.name : t("qltc.bc.none")),
      kv(t("qltc.bc.revenue"), h("strong", {}, money(p.revenue)), true),
      kv(t("qltc.bc.cost"), h("strong", {}, money(p.cost)), true),
      kv(t("qltc.bc.profit"), h("strong", {}, money(p.profit)), true),
      kv(t("qltc.bc.margin"), p.margin_bp != null && p.margin_bp < 0 ? [margin(p), " ", badge("bad", t("qltc.bc.loss"))] : margin(p), true),
      kv(t("qltc.bc.signedCopy"), p.signed_files.length ? p.signed_files.map((f) => fileLink(f.name, `/api${base}/signed/${f.id}/download`)) : t("qltc.bc.none")),
      kv(t("qltc.bc.submittedFlag"), p.submitted ? badge("ok", t("qltc.bc.yes")) : badge("neutral", t("qltc.bc.no")), true));

    const notices = [];
    if (!canEdit && data.can_edit && !p.submitted) notices.push(h("p", { class: "hint" }, t("qltc.bc.ownerOnly")));
    if (p.submitted) notices.push(h("p", { class: "hint" }, t("qltc.bc.locked")));

    const lineTable = dataTable({
      caption: t("qltc.bc.lines"),
      stickyFirst: true,
      columns: [
        { key: "seq", label: t("qltc.bc.colSeq"), render: (l) => h("span", { class: "cell-title" }, l.seq) },
        { key: "kind", label: t("qltc.bc.colLineSign"), render: (l) => badge(l.kind === "DT" ? "ok" : "info", l.kind_name) },
        { key: "partner_name", label: t("qltc.bc.colPartner"), render: (l) => (l.partner_code ? h("span", {}, h("strong", {}, l.partner_code), " ", l.partner_name) : "") },
        { key: "content", label: t("qltc.bc.colWork") },
        { key: "value", label: t("qltc.bc.colLinePay"), align: "right", render: (l) => money(l.value) },
        { key: "note", label: t("qltc.bc.colNote"), render: (l) => l.note || "" },
        canEdit ? { key: "act", label: "", className: "sticky-last", render: (l) => h("span", { class: "row" },
          h("button", { type: "button", class: "cb-btn sm", onclick: () => lineDialog(l) }, t("qltc.bc.editLine")),
          h("button", { type: "button", class: "cb-btn sm", onclick: () => removeLine(l) }, t("qltc.bc.removeLine"))) } : null,
      ].filter(Boolean),
      rows: p.lines,
      empty: { title: canEdit ? t("qltc.bc.lineEmpty") : t("qltc.bc.lineEmptyView"), hint: canEdit ? t("qltc.bc.lineEmptyHint") : "", iconName: "grid" },
    });

    const lineBar = canEdit ? h("div", { class: "toolbar" },
      h("button", { type: "button", class: "cb-btn primary", onclick: () => lineDialog(null) }, icon("plus", 14), t("qltc.bc.addLine")),
      h("button", { type: "button", class: "cb-btn", onclick: importLines }, t("qltc.bc.importLines"))) : null;

    const signedBox = h("div", { class: "stack" }, h("h3", { class: "sub-title" }, t("qltc.bc.signedTitle")),
      p.signed_files.length
        ? h("ul", { class: "acct-list" }, ...p.signed_files.map((f) => h("li", {},
          h("span", { class: "acct-main" }, fileLink(f.name, `/api${base}/signed/${f.id}/download`), ` · ${datetime(f.at)}`),
          data.can_attach ? h("button", { type: "button", class: "cb-btn sm", onclick: () => removeSigned(f) }, t("qltc.bc.signedRemove")) : null)))
        : h("p", { class: "hint" }, p.status === "DA_DUYET" ? t("qltc.bc.signedNone") : t("qltc.bc.signedWait")),
      data.can_attach && p.status === "DA_DUYET" ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: addSigned }, icon("plus", 14), t("qltc.bc.signedAdd"))) : null);

    let approvalBox = null;
    if (inst) {
      const { timeline, history } = approvalTimeline(inst);
      approvalBox = panel(h("h3", { class: "sub-title" }, t("qltc.bc.approvalTitle")), timeline,
        history ? [h("h3", { class: "sub-title" }, t("qltc.approvals.history")), history] : null);
    }

    mount(root,
      pageHead(p.number, t("qltc.bc.revisionOf", { n: p.revision }), `${p.package_name || p.package}${p.is_latest ? "" : ` · ${t("qltc.bc.notLatest")}`}`),
      h("div", { class: "row" }, badge(STATUS_KIND[p.status], p.status_name)),
      actions,
      panel(header, ...notices),
      approvalBox,
      panel(h("h3", { class: "sub-title" }, t("qltc.bc.lines")), lineBar, lineTable),
      panel(signedBox));
  }

  async function editInfo() {
    const plan = (await api.get(base)).plan;
    const done = await openPlanDialog(projectId, plan);
    if (done) { toast(t("qltc.bc.updated"), { type: "ok" }); load(); }
  }

  async function lineDialog(line) {
    if (!partners) partners = (await api.get("/qltc/partners", { include_inactive: false })).items;
    const list = partners.some((x) => x.id === line?.partner_id) || !line ? partners : [...partners, { id: line.partner_id, code: line.partner_code, name: line.partner_name }];
    const seq = h("input", { type: "text", name: "seq", autocomplete: "off", maxlength: "30", value: line?.seq || "" });
    const partner = h("select", { name: "partner_id", "data-search": "" }, h("option", { value: "" }, t("qltc.bc.pickPartner")),
      ...list.map((x) => h("option", { value: String(x.id), selected: line?.partner_id === x.id }, `${x.code} – ${x.name}`)));
    const work = h("input", { type: "text", name: "content", autocomplete: "off", maxlength: "500", value: line?.content || "" });
    const kind = h("select", { name: "kind" }, h("option", { value: "DT", selected: line?.kind === "DT" }, t("qltc.bc.kindDt")), h("option", { value: "CP", selected: !line || line.kind === "CP" }, t("qltc.bc.kindCp")));
    const value = moneyInput("value", line ? line.value : "");
    const note = h("input", { type: "text", name: "note", autocomplete: "off", maxlength: "500", value: line?.note || "" });
    const done = await modal({
      title: line ? t("qltc.bc.lineTitleEdit", { seq: line.seq }) : t("qltc.bc.lineTitleAdd"), okText: line ? t("common.save") : t("common.add"), wide: true,
      body: h("div", { class: "stack" },
        h("div", { class: "cb-cols" }, field(t("qltc.bc.fSeq"), seq, t("qltc.bc.seqHint")), field(t("qltc.bc.fSign"), kind)),
        field(t("qltc.bc.fPartner"), partner), field(t("qltc.bc.fWork"), work), field(t("qltc.bc.fPay"), value),
        field(t("qltc.bc.fLineNote"), note)),
      onSubmit: () => {
        const body = { seq: seq.value, kind: kind.value, partner_id: kind.value === "CP" && partner.value ? Number(partner.value) : null, content: work.value,
          value: moneyValue(value), note: note.value };
        return line ? api.patch(`${base}/lines/${line.id}`, { ...body, version: line.version }) : api.post(`${base}/lines`, body);
      },
    });
    if (done) { toast(line ? t("qltc.bc.lineSaved") : t("qltc.bc.lineAdded"), { type: "ok" }); load(); }
  }

  async function removeLine(line) {
    if (!(await confirmBox(t("qltc.bc.removeLineTitle", { seq: line.seq }), t("qltc.bc.removeLineMsg"), { okText: t("qltc.bc.removeLineOk"), danger: true }))) return;
    try { await api.post(`${base}/lines/${line.id}/remove`, {}); toast(t("qltc.bc.lineRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function importLines() {
    const done = await openImport({ title: t("qltc.bc.importTitle"), url: `${base}/import`, columns: t("qltc.bc.importColumns"),
      templateUrl: `/api/projects/${projectId}/profit-plans/import-template` });
    if (done?.imported) { toast(t("qltc.bc.imported", { n: done.imported }), { type: "ok" }); load(); }
  }

  async function submit(plan) {
    if (!plan.process) { toast(t("qltc.bc.noProcess"), { type: "error", ms: 7000 }); return; }
    let info;
    try { info = await api.get(`${base}/approvers`); } catch (error) { reportError(error); return; }
    const selects = info.steps.map((s) => h("select", { "aria-label": t("qltc.bc.stepLine", { n: s.seq, level: s.level, department: s.department, days: s.days }) },
      h("option", { value: "" }, t("qltc.bc.anyone")), ...s.users.map((u) => h("option", { value: String(u.id) }, `${u.full_name} – ${u.email}`))));
    const done = await modal({
      title: t("qltc.bc.submitTitle"), message: t("qltc.bc.submitLead"), okText: t("qltc.bc.submitOk"), wide: true,
      body: h("div", { class: "stack" }, ...info.steps.map((s, i) => field(t("qltc.bc.stepLine", { n: s.seq, level: s.level, department: s.department, days: s.days }), selects[i],
        s.users.length ? "" : t("qltc.bc.noUsers")))),
      onSubmit: () => {
        const assignees = {};
        info.steps.forEach((s, i) => { if (selects[i].value) assignees[s.seq] = Number(selects[i].value); });
        return api.post(`${base}/submit`, { assignees });
      },
    });
    if (done) { toast(t("qltc.bc.submitted"), { type: "ok" }); load(); }
  }

  async function revise() {
    if (!(await confirmBox(t("qltc.bc.reviseTitle"), t("qltc.bc.reviseMsg"), { okText: t("qltc.bc.reviseOk") }))) return;
    try {
      const done = await api.post(`${base}/revise`, {});
      toast(t("qltc.bc.revised"), { type: "ok" });
      navigate(detailLink(projectId, done.plan.id));
    } catch (error) { reportError(error); }
  }

  async function remove(plan) {
    if (!(await confirmBox(t("qltc.bc.removeTitle", { no: plan.number }), t("qltc.bc.removeMsg"), { okText: t("qltc.bc.removeOk"), danger: true }))) return;
    try { await api.post(`${base}/remove`, {}); toast(t("qltc.bc.removed"), { type: "ok" }); navigate("/hop-dong/doanh-thu-chi-phi"); } catch (error) { reportError(error); }
  }

  async function addSigned() {
    let file = null;
    const picker = createFilePicker({ accept: [".pdf", ".png", ".jpg", ".jpeg"], onChange: (f) => { file = f[0] || null; } });
    const done = await modal({
      title: t("qltc.bc.signedAdd"), okText: t("qltc.bc.signedAdd"),
      body: h("div", { class: "stack" }, h("p", { class: "hint" }, t("qltc.bc.signedPick")), picker.element),
      onSubmit: () => {
        if (!file) return false;
        const fd = new FormData();
        fd.append("file", file);
        return api.upload(`${base}/signed`, fd);
      },
    });
    if (done) { toast(t("qltc.bc.signedAdded"), { type: "ok" }); load(); }
  }

  async function removeSigned(f) {
    if (!(await confirmBox(t("qltc.bc.signedRemoveTitle", { name: f.name }), t("qltc.bc.signedRemoveMsg"), { okText: t("qltc.bc.signedRemoveOk"), danger: true }))) return;
    try { await api.post(`${base}/signed/${f.id}/remove`, {}); toast(t("qltc.bc.signedRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  await load();
  return root;
}
