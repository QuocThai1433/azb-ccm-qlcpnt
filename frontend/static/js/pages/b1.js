// B1: Rev ngân sách (spec 004): lập, nhập số theo lá, gửi lấy ý kiến, xác nhận phòng, duyệt, xuất Excel.
import { api } from "../api.js";
import { scopeEntry } from "../ui/scope-toggle.js";
import { h, icon, mount } from "../dom.js";
import { datetime, money } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, askChoice, confirmBox, modal, toast } from "../ui/dialogs.js";
import { field, moneyInput, moneyValue } from "../ui/forms.js";
import { openImport } from "../ui/import-dialog.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { link, navigate } from "../router.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("b1.title"), t("b1.titleEm"), t("b1.lead")));
  if (await scopeEntry("b1", root)) return root;   // chế độ "Tất cả dự án" (spec 021)
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b1.pickProject"), iconName: "folder" }));
    return root;
  }
  const pid = state.projectId;
  const base = `/projects/${pid}`;
  const box = h("div");
  root.append(box);
  let list = null;

  async function load() {
    mount(box, loadingState());
    try {
      list = await api.get(`${base}/revs`);
      mount(box, view());
    } catch (error) {
      mount(box, error.status === 403 ? emptyState({ title: t("b1.noAccess"), hint: t("b1.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  async function run(fn, okText) {
    try { const r = await fn(); if (okText) toast(okText, { type: "ok" }); await load(); return r; } catch (error) { reportError(error); if (error.status === 409) await load(); return null; }
  }

  async function createRev() {
    const source = await askChoice({ title: t("b1.createTitle"), okText: t("b1.createOk"), value: "blank",
      options: [{ value: "blank", label: t("b1.srcBlank") }, { value: "excel", label: t("b1.srcExcel") }] });
    if (!source) return;
    const r = await run(() => api.post(`${base}/revs`, { source }), t("b1.created"));
    if (r && source === "excel") await importExcel({ id: r.id });   // chọn Excel thì mở luôn hộp tải file
  }

  // Nút tắt ở trạng thái rỗng: lập Rev trống rồi tải Excel lên ngay.
  async function createFromExcel() {
    const r = await run(() => api.post(`${base}/revs`, { source: "excel" }), t("b1.created"));
    if (r) await importExcel({ id: r.id });
  }

  async function editLine(rev, n) {
    const amount = moneyInput("amount", String(n.amount), { negative: true });
    const note = h("input", { type: "text", name: "note", value: n.note || "", autocomplete: "off" });
    const done = await modal({ title: t("b1.editTitle", { code: n.code }), okText: t("common.save"),
      body: h("div", { class: "stack" }, field(t("b1.amount"), amount), field(t("b1.note"), note)),
      onSubmit: () => api.put(`${base}/revs/${rev.id}/lines`, { project_code_id: n.id, amount: moneyValue(amount), note: note.value || null, version: n.version }) });
    if (done) { toast(t("b1.saved"), { type: "ok" }); await load(); }
  }

  async function importExcel(rev) {
    const r = await openImport({ title: t("b1.import"), url: `${base}/revs/${rev.id}/import`, columns: "Mã chi phí, Số tiền, Ghi chú",
      templateUrl: `/api${base}/rev-import-template` });
    if (r?.imported != null) { toast(t("imp.imported", { count: r.imported }), { type: "ok" }); await load(); }
  }

  async function withReason(title, path, okText, doneText) {
    const reason = await ask({ title, label: t("b1.reasonLabel"), multiline: true, okText });
    if (reason) await run(() => api.post(`${base}/revs/${path}`, { reason }), doneText);
  }

  async function approve(rev, what) {
    let loss = null;
    if (rev.profit?.negative) {
      loss = await ask({ title: t("b1.lossTitle"), label: t("b1.reasonLabel"), multiline: true, okText: t("b1.approveLoss") });
      if (!loss) return;
    } else if (!(await confirmBox(what === "approve-pm" ? t("b1.approvePm") : t("b1.approveFinal"), "", { okText: t("b1.approvePm") }))) return;
    await run(() => api.post(`${base}/revs/${rev.id}/${what}`, { loss_reason: loss }), t("b1.approved"));
  }

  async function confirmDept(rev, d, decision) {
    let comment = null;
    if (decision === "YEU_CAU_SUA") {
      comment = await ask({ title: t("b1.changeTitle"), label: t("b1.reasonLabel"), multiline: true, okText: t("b1.askChange") });
      if (!comment) return;
    }
    await run(() => api.post(`${base}/revs/${rev.id}/confirm`, { department_id: d, decision, comment }), t("b1.sent"));
  }

  function view() {
    const rev = list.current;
    if (!rev) {
      return h("div", { class: "stack" }, emptyState({ title: t("b1.noRev"), hint: list.create_hint || t("b1.noRevHint"), iconName: "inbox",
        // Dự án còn ở Bàn giao thì nút chính đưa sang B0 để nhận bàn giao; có thể lập Rev thì nút chính là "Lập Rev".
        actionLabel: list.can_create ? t("b1.create") : (list.project_status === "BAN_GIAO" ? t("b1.goB0") : ""),
        onAction: list.can_create ? createRev : () => navigate(link("/du-an/b0")) }),
      list.can_create ? h("div", { class: "row center" }, h("button", { type: "button", class: "cb-btn", onclick: createFromExcel }, t("b1.uploadExcel"))) : null);
    }
    const p = rev.permissions;
    const columns = [
      { key: "code", label: t("b1.colCode"), render: (n) => h("span", { class: n.level === 1 ? "cell-title" : "" }, `${"· ".repeat(n.level - 1)}${n.code}`) },
      { key: "name", label: t("b1.colName") },
      { key: "amount", label: t("b1.colAmount"), align: "right", render: (n) => money(n.amount) },
      p.edit ? { key: "x", label: "", render: (n) => (n.is_leaf ? h("button", { type: "button", class: "cb-btn sm", onclick: () => editLine(rev, n) }, t("b1.edit")) : "") } : null,
    ].filter(Boolean);
    const head = h("div", { class: "row between" },
      h("div", { class: "row" }, h("h2", { class: "h3" }, `Rev${String(rev.number).padStart(2, "0")}`), badge("info", t(`b1.st_${rev.status}`)), rev.cycle > 1 ? h("span", { class: "muted small" }, `lần ${rev.cycle}`) : null),
      h("div", { class: "row" },
        p.edit ? h("button", { type: "button", class: "cb-btn sm", onclick: () => importExcel(rev) }, t("b1.import")) : null,
        h("a", { class: "cb-btn sm", href: `/api${base}/revs/${rev.id}/export` }, t("b1.export"))));
    const money_line = rev.total != null ? h("div", { class: "row" }, h("strong", {}, `${t("b1.total")}: ${money(rev.total)}`),
      rev.profit ? h("span", {}, `${t("b1.contractValue")}: ${money(rev.profit.contract_value)} · ${t("b1.profit")}: ${money(rev.profit.profit)} (${rev.profit.profit_pct}%)`) : null,
      rev.profit?.negative ? badge("bad", t("b1.profitNeg")) : null) : null;
    const actions = h("div", { class: "row" },
      p.submit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => run(() => api.post(`${base}/revs/${rev.id}/submit`), t("b1.submitted")) }, t("b1.submit")) : null,
      p.approve_pm ? h("button", { type: "button", class: "cb-btn primary", onclick: () => approve(rev, "approve-pm") }, rev.profit?.negative ? t("b1.approveLoss") : t("b1.approvePm")) : null,
      p.approve_final ? h("button", { type: "button", class: "cb-btn primary", onclick: () => approve(rev, "approve-final") }, rev.profit?.negative ? t("b1.approveLoss") : t("b1.approveFinal")) : null,
      (p.approve_pm || p.approve_final) ? h("button", { type: "button", class: "cb-btn danger", onclick: () => withReason(t("b1.rejectTitle"), `${rev.id}/reject`, t("b1.reject"), t("b1.rejected")) }, t("b1.reject")) : null);
    const depts = rev.departments.length ? panel(h("div", { class: "stack" }, h("h3", {}, t("b1.departments")),
      ...rev.departments.map((d) => h("div", { class: "row between" }, h("span", {}, d.name, " ", d.confirmed ? badge("ok", t("b1.confirmed")) : badge("warn", t("b1.waiting"))),
        p.confirm_departments.includes(d.id) ? h("div", { class: "row" },
          h("button", { type: "button", class: "cb-btn sm primary", onclick: () => confirmDept(rev, d.id, "DONG_Y") }, t("b1.agree")),
          h("button", { type: "button", class: "cb-btn sm", onclick: () => confirmDept(rev, d.id, "YEU_CAU_SUA") }, t("b1.askChange"))) : null)))) : null;
    const history = panel(h("div", { class: "stack" }, h("h3", {}, t("b1.history")),
      dataTable({ caption: t("b1.history"), rows: rev.history, empty: { title: t("b1.empty"), iconName: "inbox" }, columns: [
        { key: "step", label: t("b1.hStep"), render: (a) => `${t(`b1.step_${a.step}`)}${a.department ? ` ${a.department}` : ""}` },
        { key: "user", label: t("b1.hBy") },
        { key: "decision", label: t("b1.hDecision"), render: (a) => h("span", {}, t(`b1.d_${a.decision}`), a.previous ? h("span", { class: "muted small" }, ` (${t("b1.previous")})`) : null) },
        { key: "comment", label: t("b1.hComment"), render: (a) => a.comment || "" },
        { key: "at", label: t("b1.hAt"), render: (a) => datetime(a.at) },
      ] })));
    return h("div", { class: "stack" }, head, money_line,
      ...(rev.warnings || []).map((w) => h("p", { class: "warn-box", role: "status" }, icon("alert", 16), w)),
      actions, depts,
      panel(dataTable({ caption: "Rev", stickyFirst: true, rows: rev.nodes, empty: { title: t("b1.empty"), iconName: "inbox" }, columns })), history);
  }

  await load();
  if (state.canViewCashflow && state.projectId != null) {   // Dòng tiền nằm cuối trang B1 (spec 023, lão đại chỉ đạo 04/12/2026)
    const { cashflowSection } = await import("./cashflow.js");
    root.append(h("section", { class: "stack b1-cashflow", id: "dong-tien", "aria-labelledby": "b1-cf-title" },
      h("h2", { class: "sub-title", id: "b1-cf-title" }, t("cashflow.title"), " ", h("span", { class: "muted" }, t("cashflow.titleEm"))),
      h("p", { class: "hint" }, t("cashflow.lead")), await cashflowSection(state.projectId)));
  }
  return root;
}
