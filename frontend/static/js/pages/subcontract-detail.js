// Một hợp đồng hoặc phụ lục (spec 016): đầu hồ sơ theo STT của sổ tay, phương thức thanh toán, bảng đơn giá, tài liệu, đường duyệt.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, datetime, money, percent } from "../fmt.js";
import { link, navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { fileLink } from "../ui/filelink.js";
import { createFilePicker } from "../ui/filepicker.js";
import { approvalTimeline } from "../ui/approval-timeline.js";
import { dateField, field, moneyInput, moneyValue } from "../ui/forms.js";
import { openImport } from "../ui/import-dialog.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { openScDialog } from "../ui/subcontract-form.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";
import { scLink } from "./subcontracts.js";

const pct = (bp) => `${String(bp / 100).replace(".", ",")}%`;

export async function render({ query }) {
  const projectId = state.projectId;
  const id = Number(query.id) || null;
  if (projectId == null || !id) {
    return h("section", { class: "stack" }, pageHead(t("qltc.sc.title"), t("qltc.sc.titleEm")),
      emptyState({ title: t("qltc.sc.pickProject"), hint: t("qltc.sc.pickProjectHint"), iconName: "folder" }));
  }
  const base = `/projects/${projectId}/subcontracts/${id}`;
  const root = h("section", { class: "stack" });
  let methods = null;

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
    const s = data.item;
    const hd = s.kind === "HD";
    const mine = data.is_admin || s.created_by === data.me;
    const canEdit = data.can_edit && mine && !s.submitted;          // chỉ sửa hồ sơ do mình lập và chưa gửi duyệt
    const v = s.values;
    const termsOk = hd || s.adjust_terms;

    const actions = h("div", { class: "toolbar" },
      h("a", { class: "cb-btn", href: `/api${base}/print`, download: "" }, icon("download", 14), t("qltc.out.printContract")),
      h("a", { class: "cb-btn", href: `/api${base}/export`, download: "" }, icon("download", 14), t("qltc.out.exportExcel")),
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: editInfo }, t("qltc.sc.editInfo")) : null,
      data.can_submit && !s.submitted ? h("button", { type: "button", class: "cb-btn primary", onclick: () => submit(s) }, t("qltc.sc.submit")) : null,
      hd && data.can_edit && s.status === "DA_DUYET" ? h("button", { type: "button", class: "cb-btn primary", onclick: () => addAppendix(s) }, t("qltc.sc.addAppendix")) : null,
      canEdit ? h("button", { type: "button", class: "cb-btn", onclick: () => remove(s) }, t("qltc.sc.remove")) : null,
      h("a", { class: "cb-btn", href: "/hop-dong/hop-dong" }, t("qltc.sc.backToList")));

    const kv = (label, value, auto = false) => h("div", {}, h("dt", {}, label, auto ? h("span", { class: "tag-auto" }, t("qltc.sc.auto")) : null), h("dd", {}, value ?? ""));
    const names = (list, group) => list.length ? list.join(", ") : t("qltc.sc.none");
    const common = [
      kv(t("qltc.sc.fDate"), date(s.date)),
      kv(t("qltc.sc.number"), s.number, true),
      kv(t("qltc.sc.fPackage"), s.package_name || s.package),
      s.parent ? kv(t("qltc.sc.parent"), h("a", { href: scLink(projectId, s.parent.id) }, s.parent.number), true) : null,
      kv(t("qltc.sc.fContent"), s.content),
      kv(t("qltc.sc.fFields"), names(s.fields_names)),
      kv(t("qltc.sc.fWorks"), names(s.works_names)),
      kv(t("qltc.sc.fType"), s.contract_type_name || t("qltc.sc.none"), !hd),
      kv(t("qltc.sc.fPartner"), s.partner ? `${s.partner.code} – ${s.partner.name}` : t("qltc.sc.none"), !hd),
      kv(t("qltc.sc.address"), s.partner?.address || t("qltc.sc.none"), true),
      kv(t("qltc.sc.fSigner"), s.signer_name || t("qltc.sc.none")),
      kv(t("qltc.sc.fSignerTitle"), s.signer_title_name || t("qltc.sc.none")),
      kv(t("qltc.sc.fAuthNo"), s.auth_no || t("qltc.sc.none")),
      kv(t("qltc.sc.fAuthDate"), s.auth_date ? date(s.auth_date) : t("qltc.sc.none")),
      kv(t("qltc.sc.fAccount"), s.account ? s.account.account_no : t("qltc.sc.none"), true),
      kv(t("qltc.sc.bank"), s.account?.bank_name || t("qltc.sc.none"), true),
      kv(t("qltc.sc.fCurrency"), s.currency, !hd),
    ];
    const money1 = hd
      ? [kv(t("qltc.sc.valueEx"), h("strong", {}, money(v.value_ex)), true),
        kv(t("qltc.sc.fByActual"), s.by_actual ? t("common.yes") : t("common.no")),
        kv(t("qltc.sc.fTax"), s.tax_code ? pct(v.tax_rate_bp) : t("qltc.sc.noTax")),
        kv(t("qltc.sc.valueIncl"), h("strong", {}, money(v.value_incl)), true)]
      : [kv(t("qltc.sc.contractValue"), money(v.contract_value), true),
        kv(t("qltc.sc.prevValue"), money(v.prev_value), true),
        kv(t("qltc.sc.tableValue"), money(v.table_value), true),
        kv(t("qltc.sc.fAdjustment"), h("strong", {}, money(s.adjustment))),
        kv(t("qltc.sc.fByActual"), s.by_actual ? t("common.yes") : t("common.no")),
        kv(t("qltc.sc.totalEx"), h("strong", {}, money(v.value_ex)), true),
        kv(t("qltc.sc.fTax"), s.tax_code ? pct(v.tax_rate_bp) : t("qltc.sc.noTax"), true),
        kv(t("qltc.sc.valueIncl"), h("strong", {}, money(v.value_incl)), true)];
    const rest = [
      kv(t("qltc.sc.fWarrantyPct"), pct(s.warranty_bp)),
      kv(t("qltc.sc.warrantyValue"), money(v.warranty_value), true),
      kv(t("qltc.sc.fWarrantyMonths"), s.warranty_months ?? t("qltc.sc.none"), !hd),
      !hd ? kv(t("qltc.sc.fCanPay"), s.can_pay ? t("common.yes") : t("common.no")) : null,
      !hd ? kv(t("qltc.sc.fAdjustTerms"), s.adjust_terms ? t("common.yes") : t("common.no")) : null,
      kv(t("qltc.sc.fProcess"), s.process ? s.process.name : t("qltc.sc.none")),
      hd && s.effective ? kv(t("qltc.sc.effective"), h("strong", {}, money(s.effective.value_ex)), true) : null,
      kv(t("qltc.sc.submittedFlag"), s.submitted ? badge("ok", t("qltc.sc.yes")) : badge("neutral", t("qltc.sc.no")), true),
    ];
    const header = h("dl", { class: "kv" }, ...common, ...money1, ...rest);

    const notices = [];
    if (!canEdit && data.can_edit && !s.submitted) notices.push(h("p", { class: "hint" }, t("qltc.sc.ownerOnly")));
    if (s.submitted) notices.push(h("p", { class: "hint" }, t("qltc.sc.locked")));
    if (s.blockers?.length && data.can_submit) {
      notices.push(h("div", { class: "warn-box", role: "note" }, h("strong", {}, t("qltc.sc.blockersTitle")), h("ul", {}, ...s.blockers.map((b) => h("li", {}, b)))));
    }

    // CCM (STT 27–33 hoặc 32–38)
    const ccmItems = [
      kv(t("qltc.sc.fHandlingDept"), s.ccm.handling_dept || t("qltc.sc.none")), kv(t("qltc.sc.fReceived"), s.ccm.received_date ? date(s.ccm.received_date) : t("qltc.sc.none")),
      kv(t("qltc.sc.fFrom"), s.ccm.from_date ? date(s.ccm.from_date) : t("qltc.sc.none")), kv(t("qltc.sc.fTo"), s.ccm.to_date ? date(s.ccm.to_date) : t("qltc.sc.none")),
      kv(t("qltc.sc.fHardcopy"), s.ccm.hardcopy_note || t("qltc.sc.none")), kv(t("qltc.sc.fDistribution"), s.ccm.distribution || t("qltc.sc.none")),
      kv(t("qltc.sc.fDistributionDate"), s.ccm.distribution_date ? date(s.ccm.distribution_date) : t("qltc.sc.none"))];
    const ccmBox = panel(h("h3", { class: "sub-title" }, t("qltc.sc.ccmTitle")), h("dl", { class: "kv" }, ...ccmItems),
      data.can_attach ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: () => ccmDialog(s) }, t("qltc.sc.ccmEdit"))) : null);

    // phương thức thanh toán
    const termsTable = dataTable({
      caption: t("qltc.sc.termsTitle"),
      columns: [
        { key: "method_name", label: t("qltc.sc.colMethod"), render: (x) => h("span", { class: "cell-title" }, x.method_name) },
        { key: "description", label: t("qltc.sc.colDesc"), render: (x) => x.description || "" },
        { key: "percent_bp", label: t("qltc.sc.colPercent"), align: "right", render: (x) => pct(x.percent_bp) },
        { key: "value", label: t("qltc.sc.colTermValue"), align: "right", render: (x) => money(x.value) },
        { key: "days", label: t("qltc.sc.colDays"), align: "right" },
        { key: "guarantee", label: t("qltc.sc.colGuarantee"), render: (x) => (x.guarantee ? t("common.yes") : t("common.no")) },
        { key: "guarantee_bp", label: t("qltc.sc.colGuaranteeBp"), align: "right", render: (x) => (x.guarantee ? pct(x.guarantee_bp) : "") },
        canEdit && termsOk ? { key: "act", label: "", className: "sticky-last", render: (x) => h("span", { class: "row" },
          h("button", { type: "button", class: "cb-btn sm", onclick: () => termDialog(x) }, t("qltc.sc.editTerm")),
          h("button", { type: "button", class: "cb-btn sm", onclick: () => removeTerm(x) }, t("qltc.sc.removeTerm"))) } : null,
      ].filter(Boolean),
      rows: s.terms,
      empty: { title: !termsOk ? t("qltc.sc.termsNeedTick") : (canEdit ? t("qltc.sc.termsEmpty") : t("qltc.sc.termsEmptyView")), hint: canEdit && termsOk ? t("qltc.sc.termsEmptyHint") : "", iconName: "grid" },
    });
    const termsBar = canEdit && termsOk ? h("div", { class: "toolbar" },
      h("button", { type: "button", class: "cb-btn primary", onclick: () => termDialog(null) }, icon("plus", 14), t("qltc.sc.addTerm")),
      s.terms.length ? h("span", { class: "hint" }, t("qltc.sc.termsTotal", { p: String(s.terms_percent / 100).replace(".", ",") })) : null) : null;

    // bảng đơn giá
    const lineTable = dataTable({
      caption: t("qltc.sc.linesTitle"),
      stickyFirst: true,
      rowClass: (l) => (l.is_group ? "row-group" : null),
      columns: [
        { key: "seq", label: t("qltc.sc.colSeq"), render: (l) => h("span", { class: "cell-title" }, l.seq) },
        { key: "item", label: t("qltc.sc.colItem"), render: (l) => h("span", {}, l.item, l.is_group ? [" ", badge("neutral", t("qltc.sc.group"))] : null) },
        { key: "unit", label: t("qltc.sc.colUnit"), render: (l) => l.unit || "" },
        { key: "qty", label: t("qltc.sc.colQty"), align: "right", render: (l) => (l.is_group || l.formula ? "" : l.qty.replace(".", ",")) },
        { key: "unit_price", label: t("qltc.sc.colPrice"), align: "right", render: (l) => (l.is_group || l.formula ? "" : money(l.unit_price)) },
        { key: "formula", label: t("qltc.sc.colFormula"), render: (l) => l.formula || "" },
        { key: "amount", label: t("qltc.sc.colAmount"), align: "right", render: (l) => money(l.amount) },
        canEdit ? { key: "act", label: "", className: "sticky-last", render: (l) => h("span", { class: "row" },
          h("button", { type: "button", class: "cb-btn sm", onclick: () => lineDialog(l) }, t("common.edit")),
          h("button", { type: "button", class: "cb-btn sm", onclick: () => removeLine(l) }, t("qltc.sc.removeTerm"))) } : null,
      ].filter(Boolean),
      rows: s.lines,
      empty: { title: canEdit ? t("qltc.sc.lineEmpty") : t("qltc.sc.lineEmptyView"), hint: canEdit ? t("qltc.sc.lineEmptyHint") : "", iconName: "grid" },
    });
    const lineBar = canEdit ? h("div", { class: "toolbar" },
      h("button", { type: "button", class: "cb-btn primary", onclick: () => lineDialog(null) }, icon("plus", 14), t("qltc.sc.addLine")),
      h("button", { type: "button", class: "cb-btn", onclick: importLines }, t("qltc.sc.importLines")),
      h("span", { class: "hint" }, t("qltc.sc.sumNote"))) : null;

    // tài liệu
    const docs = s.docs.filter((d) => d.kind === "TAI_LIEU");
    const signed = s.docs.filter((d) => d.kind === "DA_KY");
    const docRow = (d, can) => h("li", {}, h("span", { class: "acct-main" }, fileLink(d.name, `/api${base}/docs/${d.id}/download`), ` · ${datetime(d.at)}`),
      can ? h("button", { type: "button", class: "cb-btn sm", onclick: () => removeDoc(d) }, t("qltc.sc.docRemove")) : null);
    const docsBox = h("div", { class: "stack" },
      h("h3", { class: "sub-title" }, t("qltc.sc.docsTitle")),
      docs.length ? h("ul", { class: "acct-list" }, ...docs.map((d) => docRow(d, canEdit))) : h("p", { class: "hint" }, t("qltc.sc.docNone")),
      h("p", { class: "hint" }, t("qltc.sc.docHint")),
      canEdit ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: () => addDoc("TAI_LIEU") }, icon("plus", 14), t("qltc.sc.docAdd"))) : null,
      h("h3", { class: "sub-title" }, t("qltc.sc.signedTitle")),
      signed.length ? h("ul", { class: "acct-list" }, ...signed.map((d) => docRow(d, data.can_attach))) : h("p", { class: "hint" }, s.status === "DA_DUYET" ? t("qltc.sc.signedNone") : t("qltc.sc.signedWait")),
      data.can_attach && s.status === "DA_DUYET" ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn", onclick: () => addDoc("DA_KY") }, icon("plus", 14), t("qltc.sc.signedAdd"))) : null);

    let approvalBox = null;
    if (inst) {
      const { timeline, history } = approvalTimeline(inst);
      approvalBox = panel(h("h3", { class: "sub-title" }, t("qltc.sc.approvalTitle")), timeline, history ? [h("h3", { class: "sub-title" }, t("qltc.approvals.history")), history] : null);
    }
    const appendices = hd ? panel(h("h3", { class: "sub-title" }, t("qltc.sc.appendicesTitle")),
      s.appendices?.length ? h("ul", { class: "acct-list" }, ...s.appendices.map((a) => h("li", {},
        h("span", { class: "acct-main" }, h("a", { class: "cell-title", href: scLink(projectId, a.id) }, a.number), badge(STATUS_KIND[a.status], a.status_name), ` · ${money(a.adjustment)}`))))
        : h("p", { class: "hint" }, t("qltc.sc.noAppendix"))) : null;

    mount(root,
      pageHead(s.number, s.kind_name, `${s.package_name || s.package}`),
      h("div", { class: "row" }, badge(STATUS_KIND[s.status], s.status_name)),
      actions,
      panel(header, ...notices),
      approvalBox,
      panel(h("h3", { class: "sub-title" }, t("qltc.sc.termsTitle")), termsBar, termsTable),
      panel(h("h3", { class: "sub-title" }, t("qltc.sc.linesTitle")), lineBar, lineTable),
      appendices,
      panel(docsBox),
      ccmBox);
  }

  async function editInfo() {
    const item = (await api.get(base)).item;
    const done = await openScDialog(projectId, { kind: item.kind, item, parent: item.parent ? { id: item.parent.id, number: item.parent.number, package: item.package, warranty_pct: item.warranty_pct } : null });
    if (done) { toast(t("qltc.sc.updated"), { type: "ok" }); load(); }
  }

  async function addAppendix(parent) {
    const full = (await api.get(base)).item;
    const done = await openScDialog(projectId, { kind: "PL", parent: { id: full.id, number: full.number, package: full.package, warranty_pct: full.warranty_pct } });
    if (done) { toast(t("qltc.sc.created"), { type: "ok" }); navigate(scLink(projectId, done.item.id)); }
  }

  async function lineDialog(line) {
    const seq = h("input", { type: "text", name: "seq", autocomplete: "off", maxlength: "30", value: line?.seq || "" });
    const item = h("input", { type: "text", name: "item", autocomplete: "off", maxlength: "500", value: line?.item || "" });
    const unit = h("input", { type: "text", name: "unit", autocomplete: "off", maxlength: "30", value: line?.unit || "" });
    const qty = h("input", { type: "text", name: "qty", inputmode: "decimal", autocomplete: "off", value: line ? line.qty.replace(".", ",") : "" });
    const price = moneyInput("price", line ? line.unit_price : "", { negative: true });
    const formulaIn = h("input", { type: "text", name: "formula", autocomplete: "off", maxlength: "300", value: line?.formula || "" });
    const done = await modal({
      title: line ? t("qltc.sc.lineTitleEdit", { seq: line.seq }) : t("qltc.sc.lineTitleAdd"), okText: line ? t("common.save") : t("common.add"), wide: true,
      body: h("div", { class: "stack" },
        h("div", { class: "cb-cols" }, field(t("qltc.sc.fSeq"), seq, t("qltc.sc.seqHint")), field(t("qltc.sc.fUnit"), unit)),
        field(t("qltc.sc.fItem"), item),
        h("div", { class: "cb-cols" }, field(t("qltc.sc.fQty"), qty), field(t("qltc.sc.fPrice"), price)),
        field(t("qltc.sc.fFormula"), formulaIn, t("qltc.sc.formulaHint"))),
      onSubmit: () => {
        const body = { seq: seq.value, item: item.value, unit: unit.value, qty: qty.value.trim() || "0", price: moneyValue(price) || "0", formula: formulaIn.value };
        return line ? api.patch(`${base}/lines/${line.id}`, { ...body, version: line.version }) : api.post(`${base}/lines`, body);
      },
    });
    if (done) { toast(line ? t("qltc.sc.lineSaved") : t("qltc.sc.lineAdded"), { type: "ok" }); load(); }
  }

  async function removeLine(line) {
    if (!(await confirmBox(t("qltc.sc.removeLineTitle", { seq: line.seq }), t("qltc.sc.removeLineMsg"), { okText: t("qltc.sc.removeLineOk"), danger: true }))) return;
    try { await api.post(`${base}/lines/${line.id}/remove`, {}); toast(t("qltc.sc.lineRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function importLines() {
    const done = await openImport({ title: t("qltc.sc.importTitle"), url: `${base}/import`, columns: t("qltc.sc.importColumns"), templateUrl: `/api/projects/${projectId}/subcontracts/import-template` });
    if (done?.imported) { toast(t("qltc.sc.imported", { n: done.imported }), { type: "ok" }); load(); }
  }

  async function termDialog(term) {
    if (!methods) methods = (await api.get("/qltc/catalogs", { kind: "PTTT", include_inactive: false })).items;
    const method = h("select", { name: "method" }, ...methods.map((m) => h("option", { value: m.code, selected: term?.method === m.code }, m.name)));
    const percentIn = h("input", { type: "text", name: "percent", inputmode: "decimal", autocomplete: "off", value: term ? String(term.percent_bp / 100).replace(".", ",") : "" });
    const days = h("input", { type: "text", name: "days", inputmode: "numeric", autocomplete: "off", value: term ? String(term.days) : "30" });
    const guarantee = h("input", { type: "checkbox", name: "guarantee", checked: term?.guarantee || false });
    const done = await modal({
      title: term ? t("qltc.sc.termTitleEdit") : t("qltc.sc.termTitleAdd"), okText: term ? t("common.save") : t("common.add"),
      body: h("div", { class: "stack" },
        field(t("qltc.sc.fMethod"), method),
        h("div", { class: "cb-cols" }, field(t("qltc.sc.fPercent"), percentIn), field(t("qltc.sc.fDays"), days)),
        h("label", { class: "cb-check" }, guarantee, t("qltc.sc.fGuarantee"))),
      onSubmit: () => {
        const body = { method: method.value, percent: percentIn.value.trim() || "0", days: days.value.trim() || "0", guarantee: guarantee.checked };
        return term ? api.patch(`${base}/terms/${term.id}`, { ...body, version: term.version }) : api.post(`${base}/terms`, body);
      },
    });
    if (done) { toast(term ? t("qltc.sc.termSaved") : t("qltc.sc.termAdded"), { type: "ok" }); load(); }
  }

  async function removeTerm(term) {
    if (!(await confirmBox(t("qltc.sc.removeTermTitle"), t("qltc.sc.removeTermMsg"), { okText: t("qltc.sc.removeTermOk"), danger: true }))) return;
    try { await api.post(`${base}/terms/${term.id}/remove`, {}); toast(t("qltc.sc.termRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function submit(s) {
    if (!s.process) { toast(t("qltc.sc.noProcess"), { type: "error", ms: 7000 }); return; }
    let info;
    try { info = await api.get(`${base}/approvers`); } catch (error) { reportError(error); return; }
    const label = (x) => t("qltc.sc.stepLine", { n: x.seq, level: x.level, department: x.department, days: x.days });
    const selects = info.steps.map((x) => h("select", { "aria-label": label(x) }, h("option", { value: "" }, t("qltc.sc.anyone")),
      ...x.users.map((u) => h("option", { value: String(u.id) }, `${u.full_name} – ${u.email}`))));
    const done = await modal({
      title: t("qltc.sc.submitTitle"), message: t("qltc.sc.submitLead"), okText: t("qltc.sc.submitOk"), wide: true,
      body: h("div", { class: "stack" }, ...info.steps.map((x, i) => field(label(x), selects[i], x.users.length ? "" : t("qltc.sc.noUsers")))),
      onSubmit: () => {
        const assignees = {};
        info.steps.forEach((x, i) => { if (selects[i].value) assignees[x.seq] = Number(selects[i].value); });
        return api.post(`${base}/submit`, { assignees });
      },
    });
    if (done) { toast(t("qltc.sc.submitted"), { type: "ok" }); load(); }
  }

  async function remove(s) {
    if (!(await confirmBox(t("qltc.sc.removeTitle", { no: s.number }), t("qltc.sc.removeMsg"), { okText: t("qltc.sc.removeOk"), danger: true }))) return;
    try { await api.post(`${base}/remove`, {}); toast(t("qltc.sc.removed"), { type: "ok" }); navigate("/hop-dong/hop-dong"); } catch (error) { reportError(error); }
  }

  async function addDoc(kind) {
    let file = null;
    const picker = createFilePicker({ accept: [".pdf", ".png", ".jpg", ".jpeg", ".docx", ".doc", ".xlsx", ".xls"], onChange: (f) => { file = f[0] || null; } });
    const done = await modal({
      title: kind === "DA_KY" ? t("qltc.sc.signedAdd") : t("qltc.sc.docAdd"), okText: kind === "DA_KY" ? t("qltc.sc.signedAdd") : t("qltc.sc.docAdd"),
      body: h("div", { class: "stack" }, h("p", { class: "hint" }, t("qltc.sc.docPick")), picker.element),
      onSubmit: () => {
        if (!file) return false;
        const fd = new FormData();
        fd.append("file", file);
        fd.append("kind", kind);
        return api.upload(`${base}/docs`, fd);
      },
    });
    if (done) { toast(t("qltc.sc.docAdded"), { type: "ok" }); load(); }
  }

  async function removeDoc(d) {
    if (!(await confirmBox(t("qltc.sc.removeDocTitle", { name: d.name }), t("qltc.sc.removeDocMsg"), { okText: t("qltc.sc.removeDocOk"), danger: true }))) return;
    try { await api.post(`${base}/docs/${d.id}/remove`, {}); toast(t("qltc.sc.docRemoved"), { type: "ok" }); load(); } catch (error) { reportError(error); }
  }

  async function ccmDialog(s) {
    const text = (name, value, max) => h("input", { type: "text", name, autocomplete: "off", maxlength: String(max), value: value || "" });
    const dept = text("handling_dept", s.ccm.handling_dept, 200);
    const hard = text("hardcopy_note", s.ccm.hardcopy_note, 200);
    const dist = text("distribution", s.ccm.distribution, 300);
    const dates = ["received_date", "from_date", "to_date", "distribution_date"].map((k, i) =>
      dateField([t("qltc.sc.fReceived"), t("qltc.sc.fFrom"), t("qltc.sc.fTo"), t("qltc.sc.fDistributionDate")][i], k, s.ccm[k] ? date(s.ccm[k]) : ""));
    const done = await modal({
      title: t("qltc.sc.ccmTitle"), okText: t("common.save"), wide: true,
      body: h("div", { class: "stack" },
        field(t("qltc.sc.fHandlingDept"), dept),
        h("div", { class: "cb-cols" }, dates[0].element, dates[1].element, dates[2].element),
        field(t("qltc.sc.fHardcopy"), hard),
        h("div", { class: "cb-cols" }, field(t("qltc.sc.fDistribution"), dist), dates[3].element)),
      onSubmit: () => {
        const read = dates.map((d) => d.read());
        if (read.some((r) => !r.valid)) { toast(t("qltc.sc.dateBad"), { type: "error" }); return false; }
        return api.patch(`${base}/ccm`, { handling_dept: dept.value, hardcopy_note: hard.value, distribution: dist.value,
          received_date: read[0].iso, from_date: read[1].iso, to_date: read[2].iso, distribution_date: read[3].iso });
      },
    });
    if (done) { toast(t("qltc.sc.ccmSaved"), { type: "ok" }); load(); }
  }

  await load();
  return root;
}
