// B3: ghi nhận thực tế (spec 006): chi phí, kho, sản lượng, đối chiếu nguồn, kiểm tra, điều chỉnh, chốt kỳ.
import { api } from "../api.js";
import { scopeEntry } from "../ui/scope-toggle.js";
import { h, icon, mount } from "../dom.js";
import { date, money, number } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, askChoice, confirmBox, modal, toast } from "../ui/dialogs.js";
import { dateField, field, moneyInput, moneyValue } from "../ui/forms.js";
import { openCrossEntry } from "../ui/cross-entry.js";
import { openImport } from "../ui/import-dialog.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const TABS = ["costs", "stock", "output", "recon", "periods"];
const DOC_TYPES = ["HOA_DON", "NGHIEM_THU", "CHAM_CONG", "KHAC"];
const milli = (v) => number(v / 1000, 3);

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("b3.title"), t("b3.titleEm"), t("b3.lead")));
  if (await scopeEntry("b3", root)) return root;   // chế độ "Tất cả dự án" (spec 021)
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b3.pickProject"), iconName: "folder" }));
    return root;
  }
  const base = `/projects/${state.projectId}`;
  const tabsBox = h("div", { class: "row", role: "tablist" });
  const box = h("div");
  root.append(tabsBox, box);
  let tab = "costs";
  let pickable = null;
  let filter = { period: "", check: "" };
  const selected = new Set();

  function paintTabs() {
    tabsBox.replaceChildren(...TABS.map((k) => h("button", { type: "button", role: "tab", "aria-selected": String(k === tab), class: `cb-btn sm${k === tab ? " primary" : ""}`,
      onclick: () => { tab = k; selected.clear(); paintTabs(); load(); } }, t(`b3.tab_${k}`))));
  }

  async function codes() {
    if (!pickable) pickable = (await api.get(`${base}/cost-codes/pickable`)).items;
    return pickable;
  }

  async function codeSelect(name = "project_code_id") {
    const items = await codes();
    return h("select", { name, "data-search": "", "aria-label": t("b3.colCode") }, h("option", { value: "" }, t("b3.pickCode")),
      ...items.map((n) => h("option", { value: String(n.id) }, `${n.code} – ${n.name}`)));
  }

  async function run(fn, okText) {
    try { const r = await fn(); if (okText) toast(okText, { type: "ok" }); await load(); return r; } catch (error) { reportError(error); if (error.status === 409) await load(); return null; }
  }

  async function load() {
    mount(box, loadingState());
    try {
      mount(box, await views[tab]());
    } catch (error) {
      mount(box, error.status === 403 ? emptyState({ title: t("b3.noAccess"), hint: t("b3.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  // ---------- chi phí ----------
  async function lineDialog() {
    const code = await codeSelect();
    const dt = dateField(t("b3.colDate"), "date");
    const f = { type: h("select", { name: "doc_type" }, ...DOC_TYPES.map((k) => h("option", { value: k }, t(`b3.doc_${k}`)))),
      no: h("input", { type: "text", name: "doc_no", autocomplete: "off" }), party: h("input", { type: "text", name: "party", autocomplete: "off" }),
      amount: moneyInput("amount"), days: h("input", { type: "text", name: "work_days", inputmode: "decimal", autocomplete: "off" }),
      desc: h("input", { type: "text", name: "description", autocomplete: "off" }) };
    const done = await modal({ title: t("b3.addLine"), okText: t("common.add"),
      body: h("div", { class: "stack" }, dt.element, field(t("b3.colCode"), code), field(t("b3.colDoc"), f.type), field(t("b3.colDocNo"), f.no),
        field(t("b3.colParty"), f.party), field(t("b3.colAmount"), f.amount), field(t("b3.workDays"), f.days, t("b3.workDaysHint")), field(t("b3.colDesc"), f.desc)),
      onSubmit: () => api.post(`${base}/costs`, { date: dt.read().iso, project_code_id: Number(code.value) || null, doc_type: f.type.value, doc_no: f.no.value || null,
        party: f.party.value || null, amount: moneyValue(f.amount), work_days: f.days.value || null, description: f.desc.value || null }) });
    if (done) { toast(t("b3.added"), { type: "ok" }); await load(); }
  }

  async function adjustDialog(line) {
    const amount = moneyInput("amount", "", { negative: true });
    const reason = h("textarea", { name: "reason", rows: 3 });
    const code = await codeSelect("move_to_code_id");
    const done = await modal({ title: t("b3.adjustTitle", { code: line.code }), okText: t("b3.adjustOk"),
      body: h("div", { class: "stack" }, h("p", { class: "muted small" }, t("b3.adjustHint")), field(t("b3.adjustAmount"), amount), field(t("b3.moveTo"), code, t("b3.moveToHint")), field(t("b3.reason"), reason)),
      onSubmit: () => api.post(`${base}/costs/${line.id}/adjust`, { amount: moneyValue(amount) || null, reason: reason.value, move_to_code_id: Number(code.value) || null }) });
    if (done) { toast(t("b3.adjusted"), { type: "ok" }); await load(); }
  }

  async function verify(decision) {
    if (!selected.size) { toast(t("b3.selectFirst"), { type: "error" }); return; }
    let reason = null;
    if (decision === "CAN_XEM_LAI") { reason = await ask({ title: t("b3.reviewTitle"), label: t("b3.reasonLabel"), multiline: true, okText: t("b3.review") }); if (!reason) return; }
    try {
      const r = await api.post(`${base}/costs/verify`, { line_ids: [...selected], decision, reason });
      selected.clear();
      toast(t("b3.verified", { n: r.updated.length, s: r.skipped.length }), { type: r.skipped.length ? "info" : "ok" });
      await load();
    } catch (error) { reportError(error); }
  }

  async function importCosts() {
    const source = await askChoice({ title: t("b3.importSource"), okText: t("common.select"), value: "BRAVO",
      options: [{ value: "BRAVO", label: "Bravo" }, { value: "CONG_TRUONG", label: t("b3.src_CONG_TRUONG") }] });
    if (!source) return;
    const r = await openImport({ title: t("b3.import"), url: `${base}/costs/import`, columns: "Ngày, Mã chi phí, Loại chứng từ, Số chứng từ, Đối tượng, Số tiền, Diễn giải",
      templateUrl: `/api${base}/cost-import-template?source=${source}`, extra: { source } });
    if (r?.imported != null) { toast(t("imp.imported", { count: r.imported }), { type: "ok" }); await load(); }
  }

  async function importCrossCosts() {
    const source = await askChoice({ title: t("b3.importSource"), okText: t("common.select"), value: "BRAVO",
      options: [{ value: "BRAVO", label: "Bravo" }, { value: "CONG_TRUONG", label: t("b3.src_CONG_TRUONG") }] });
    if (!source) return;
    const r = await openImport({ title: t("cross.entry.importTitle"), url: "/cross/costs/import", columns: t("cross.entry.importColumns"), groups: true,
      templateUrl: "/api/cross/costs/import-template", extra: { source } });
    if (r?.imported != null) { toast(t("imp.importedGroups", { rows: r.imported, n: r.projects }), { type: "ok" }); await load(); }
  }

  async function costs() {
    const q = new URLSearchParams(Object.entries(filter).filter(([, v]) => v)).toString();
    const d = await api.get(`${base}/costs${q ? `?${q}` : ""}`);
    const periodSel = h("select", { "aria-label": t("b3.colPeriod"), onchange: (e) => { filter.period = e.target.value; load(); } },
      h("option", { value: "" }, t("b3.allPeriods")), ...[...new Set(d.lines.map((x) => x.period))].sort((a, b) => a - b).map((k) => h("option", { value: String(k), selected: String(k) === filter.period }, `${t("b3.period")} ${k}`)));
    const checkSel = h("select", { "aria-label": t("b3.colCheck"), onchange: (e) => { filter.check = e.target.value; load(); } },
      h("option", { value: "" }, t("b3.allChecks")), ...["MOI", "DA_KIEM", "CAN_XEM_LAI"].map((k) => h("option", { value: k, selected: k === filter.check }, t(`b3.chk_${k}`))));
    const columns = [
      d.can_verify ? { key: "sel", label: "", render: (x) => h("input", { type: "checkbox", "aria-label": t("b3.select"), checked: selected.has(x.id), onchange: (e) => { e.target.checked ? selected.add(x.id) : selected.delete(x.id); } }) } : null,
      { key: "date", label: t("b3.colDate"), render: (x) => date(x.date) }, { key: "period", label: t("b3.colPeriod") }, { key: "code", label: t("b3.colCode") },
      { key: "doc", label: t("b3.colDoc"), render: (x) => `${x.doc_type_name}${x.doc_no ? ` ${x.doc_no}` : ""}` }, { key: "party", label: t("b3.colParty"), render: (x) => x.party || "" },
      { key: "amount", label: t("b3.colAmount"), align: "right", render: (x) => money(x.amount) },
      { key: "source", label: t("b3.colSource"), render: (x) => h("span", {}, x.source_name, " ", x.counted ? null : badge("info", t("b3.reference"))) },
      { key: "check", label: t("b3.colCheck"), render: (x) => badge(x.check_status === "DA_KIEM" ? "ok" : x.check_status === "CAN_XEM_LAI" ? "warn" : "info", x.check_name) },
      d.can_enter ? { key: "act", label: "", render: (x) => h("div", { class: "cell-actions nowrap" },
        h("button", { type: "button", class: "cb-btn sm", title: t("b3.adjust"), onclick: () => adjustDialog(x) }, t("b3.adjustShort")),
        ["NHAP_TAY", "BRAVO", "CONG_TRUONG"].includes(x.source) && !x.period_closed ? h("button", { type: "button", class: "cb-btn sm danger-soft", onclick: async () => {
          if (await confirmBox(t("b3.removeTitle"), t("b3.removeMsg"), { okText: t("b3.remove"), danger: true })) await run(() => api.post(`${base}/costs/${x.id}/remove`, {}), t("b3.removed")); } }, t("b3.remove")) : null) } : null,
    ].filter(Boolean);
    return h("div", { class: "stack" },
      h("div", { class: "row between" }, h("div", { class: "row" }, periodSel, checkSel),
        h("div", { class: "row" },
          d.can_enter ? h("button", { type: "button", class: "cb-btn primary sm", onclick: lineDialog }, t("b3.addLine")) : null,
          d.can_enter ? h("button", { type: "button", class: "cb-btn sm", onclick: () => openCrossEntry({ defaultProjectId: state.projectId, onDone: load }) }, t("cross.entry.open")) : null,
          d.can_import ? h("button", { type: "button", class: "cb-btn sm", onclick: importCosts }, t("b3.import")) : null,
          d.can_import ? h("button", { type: "button", class: "cb-btn sm", onclick: importCrossCosts }, t("cross.entry.importOpen")) : null,
          d.can_verify ? h("button", { type: "button", class: "cb-btn sm", onclick: () => verify("DA_KIEM") }, t("b3.verifyOk")) : null,
          d.can_verify ? h("button", { type: "button", class: "cb-btn sm", onclick: () => verify("CAN_XEM_LAI") }, t("b3.review")) : null,
          h("a", { class: "cb-btn sm", href: `/api${base}/costs-export` }, t("b3.export")))),
      h("p", {}, h("strong", {}, `${t("b3.totalCounted")}: ${money(d.total_counted)}`), "  ", h("span", { class: "muted" }, `${t("b3.totalRef")}: ${money(d.total_reference)}`)),
      panel(dataTable({ caption: t("b3.tab_costs"), rows: d.lines, empty: { title: t("b3.noLines"), hint: t("b3.noLinesHint"), iconName: "inbox" }, columns })));
  }

  // ---------- kho ----------
  async function moveDialog(kind) {
    const code = await codeSelect();
    const dt = dateField(t("b3.colDate"), "date");
    const f = { qty: h("input", { type: "text", name: "qty", inputmode: "decimal", autocomplete: "off" }),
      price: moneyInput("unit_price"), no: h("input", { type: "text", name: "doc_no", autocomplete: "off" }) };
    const done = await modal({ title: t(kind === "XUAT" ? "b3.issue" : "b3.receive"), okText: t("common.add"),
      body: h("div", { class: "stack" }, dt.element, field(t("b3.material"), code), field(t("b3.qty"), f.qty), field(t("b3.unitPrice"), f.price), field(t("b3.docNo"), f.no)),
      onSubmit: () => api.post(`${base}/stock-moves`, { kind, date: dt.read().iso, project_code_id: Number(code.value) || null, qty: f.qty.value, unit_price: moneyValue(f.price), doc_no: f.no.value || null }) });
    if (done) { (done.warnings || []).forEach((w) => toast(w, { type: "info", ms: 9000 })); toast(t("b3.added"), { type: "ok" }); await load(); }
  }

  async function stock() {
    const d = await api.get(`${base}/stock`);
    return h("div", { class: "stack" },
      h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn primary sm", onclick: () => moveDialog("XUAT") }, t("b3.issue")), h("button", { type: "button", class: "cb-btn sm", onclick: () => moveDialog("NHAP") }, t("b3.receive"))),
      panel(h("h3", {}, t("b3.stockNow")), dataTable({ caption: t("b3.stockNow"), rows: d.stock, empty: { title: t("b3.noStock"), iconName: "inbox" }, columns: [
        { key: "code", label: t("b3.material"), render: (x) => `${x.code} – ${x.name}` },
        { key: "s", label: t("b3.stockQty"), align: "right", render: (x) => (x.stock_milli < 0 ? badge("warn", milli(x.stock_milli)) : milli(x.stock_milli)) }] })),
      panel(h("h3", {}, t("b3.stockDaily")), dataTable({ caption: t("b3.stockDaily"), rows: d.rows, empty: { title: t("b3.noStock"), iconName: "inbox" }, columns: [
        { key: "date", label: t("b3.colDate"), render: (x) => date(x.date) }, { key: "code", label: t("b3.material") },
        { key: "in", label: t("b3.in"), align: "right", render: (x) => milli(x.in_milli) }, { key: "out", label: t("b3.out"), align: "right", render: (x) => milli(x.out_milli) },
        { key: "s", label: t("b3.stockQty"), align: "right", render: (x) => milli(x.stock_milli) }] })));
  }

  // ---------- sản lượng ----------
  async function outputDialog() {
    const code = await codeSelect();
    const dt = dateField(t("b3.colDate"), "date");
    const f = { party: h("input", { type: "text", name: "party", autocomplete: "off" }),
      qty: h("input", { type: "text", name: "qty", inputmode: "decimal", autocomplete: "off" }), unit: h("input", { type: "text", name: "unit", autocomplete: "off" }) };
    const done = await modal({ title: t("b3.addOutput"), okText: t("common.add"),
      body: h("div", { class: "stack" }, dt.element, field(t("b3.colCode"), code), field(t("b3.colParty"), f.party), field(t("b3.qty"), f.qty), field(t("b3.unit"), f.unit)),
      onSubmit: () => api.post(`${base}/outputs`, { date: dt.read().iso, project_code_id: Number(code.value) || null, party: f.party.value || null, qty: f.qty.value, unit: f.unit.value || null }) });
    if (done) { toast(t("b3.added"), { type: "ok" }); await load(); }
  }

  async function output() {
    const d = await api.get(`${base}/outputs`);
    return h("div", { class: "stack" }, h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn primary sm", onclick: outputDialog }, t("b3.addOutput"))),
      panel(h("h3", {}, t("b3.outTotals")), dataTable({ caption: t("b3.outTotals"), rows: d.totals, empty: { title: t("b3.noOutput"), iconName: "inbox" }, columns: [
        { key: "code", label: t("b3.colCode") }, { key: "party", label: t("b3.colParty") }, { key: "q", label: t("b3.qty"), align: "right", render: (x) => milli(x.qty_milli) }] })));
  }

  // ---------- đối chiếu ----------
  async function recon() {
    const d = await api.get(`${base}/cost-reconciliation`);
    const names = { NHAP_TAY: t("b3.src_NHAP_TAY"), BRAVO: "Bravo", CONG_TRUONG: t("b3.src_CONG_TRUONG"), XUAT_KHO: t("b3.src_XUAT_KHO"), DIEU_CHINH: t("b3.src_DIEU_CHINH") };
    return h("div", { class: "stack" },
      panel(h("h3", {}, t("b3.rules")), h("p", { class: "muted small" }, t("b3.rulesHint")),
        ...d.rules.map((r) => h("div", { class: "row between" }, h("span", {}, `${r.code} – ${r.name}`), h("span", {}, r.sources.map((s) => names[s]).join(", "))))),
      panel(h("h3", {}, t("b3.tab_recon")), dataTable({ caption: t("b3.tab_recon"), rows: d.rows, empty: { title: t("b3.noLines"), iconName: "inbox" }, columns: [
        { key: "root_code", label: t("b3.colCode"), render: (x) => `${x.root_code} – ${x.root_name}` }, { key: "period", label: t("b3.colPeriod") },
        { key: "src", label: t("b3.bySource"), render: (x) => h("div", {}, ...Object.entries(x.by_source).map(([k, v]) => h("div", { class: "small" }, `${names[k] || k}: ${money(v)}`))) },
        { key: "counted", label: t("b3.totalCounted"), align: "right", render: (x) => money(x.counted) },
        { key: "diff", label: t("b3.diff"), align: "right", render: (x) => money(x.diff) }] })));
  }

  // ---------- kỳ ----------
  async function closeDialog(p) {
    const pre = await api.get(`${base}/periods/${p.number}/precheck`);
    const tick = h("input", { type: "checkbox", name: "ack" });
    const lines = [h("p", {}, t("b3.preLines", { n: pre.lines })), h("p", {}, t("b3.preUnchecked", { n: pre.unchecked_count, amount: money(pre.unchecked_amount) })),
      h("p", {}, t("b3.preReview", { n: pre.review_count })), ...pre.missing_main_source.map((m) => h("p", { class: "warn-box" }, icon("alert", 16), t("b3.preMissing", { code: m.code, source: m.source })))];
    const done = await modal({ title: t("b3.closeTitle", { k: p.number }), okText: t("b3.close"), danger: true,
      body: h("div", { class: "stack" }, ...lines, pre.has_warnings ? h("label", { class: "cb-check" }, tick, t("b3.ack")) : null, h("p", { class: "muted small" }, t("b3.closeHint"))),
      onSubmit: () => api.post(`${base}/periods/${p.number}/close`, { acknowledged: tick.checked }) });
    if (done) { toast(t("b3.closed"), { type: "ok" }); await load(); }
  }

  async function periodsView() {
    const d = await api.get(`${base}/periods`);
    if (d.message) return emptyState({ title: d.message, iconName: "calendar" });
    return panel(dataTable({ caption: t("b3.tab_periods"), rows: d.periods, empty: { title: t("b3.noPeriods"), iconName: "inbox" }, columns: [
      { key: "number", label: t("b3.period") }, { key: "start", label: t("b3.from"), render: (x) => date(x.start) }, { key: "end", label: t("b3.to"), render: (x) => date(x.end) },
      { key: "status", label: t("b3.colStatus"), render: (x) => (x.status === "DA_CHOT" ? badge("ok", t("b3.st_DA_CHOT")) : badge("info", x.ended ? t("b3.st_ENDED") : t("b3.st_MO"))) },
      { key: "act", label: "", render: (x) => (d.can_close && x.closable ? h("button", { type: "button", class: "cb-btn sm primary", onclick: () => closeDialog(x) }, t("b3.close")) : "") }] }));
  }

  const views = { costs, stock, output, recon, periods: periodsView };
  paintTabs();
  await load();
  return root;
}
