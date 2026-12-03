// B7: hồ sơ quyết toán và đóng dự án (spec 011): điều kiện đóng, số liệu tự lấy, lãi thực tế so với kế hoạch, duyệt 2 cấp.
import { api } from "../api.js";
import { scopeEntry } from "../ui/scope-toggle.js";
import { h, icon, mount } from "../dom.js";
import { date, datetime, money } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, confirmBox, modal, toast } from "../ui/dialogs.js";
import { dateField, field, moneyInput, moneyValue } from "../ui/forms.js";
import { moneyStrip } from "../ui/money-strip.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { profitHero } from "../ui/profit-compare.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const STATUS_KIND = { NHAP: "info", CHO_PM: "warn", CHO_TGD: "warn", DA_DUYET: "ok" };
const signed = (n) => (n > 0 ? `+${money(n)}` : money(n));

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("b7.title"), t("b7.titleEm"), t("b7.lead")));
  if (await scopeEntry("b7", root)) return root;   // chế độ "Tất cả dự án" (spec 021)
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b7.pickProject"), iconName: "folder" }));
    return root;
  }
  const base = `/projects/${state.projectId}`;
  const box = h("div");
  root.append(box);

  async function load() {
    mount(box, loadingState());
    try {
      mount(box, view(await api.get(`${base}/settlement`)));
    } catch (error) {
      mount(box, error.status === 403 ? emptyState({ title: t("b7.noAccess"), hint: t("b7.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  async function run(fn, okText) {
    try { const r = await fn(); if (okText) toast(okText, { type: "ok" }); await load(); return r; } catch (error) { reportError(error); await load(); return null; }
  }

  function form(s = null) {
    const value = moneyInput("settle_value", s?.settle_value != null ? String(s.settle_value) : "");
    const when = dateField(t("b7.settleDate"), "settle_date", s?.settle_date ? date(s.settle_date) : "");
    const lessons = h("textarea", { name: "lessons", rows: 4 }, s?.lessons || "");
    const note = h("input", { type: "text", name: "note", value: s?.note || "", maxlength: "1000", autocomplete: "off" });
    const body = h("div", { class: "stack" }, field(t("b7.settleValue"), value), when.element, field(t("b7.lessons"), lessons), field(t("b7.note"), note));
    const values = () => {
      const d = when.read();
      return { settle_value: moneyValue(value) || 0, settle_date: d.iso, lessons: lessons.value, note: note.value };
    };
    return { body, values };
  }

  async function createSettlement() {
    const f = form();
    const done = await modal({ title: t("b7.createTitle"), okText: t("b7.createOk"), body: f.body, wide: true, onSubmit: () => api.post(`${base}/settlement`, f.values()) });
    if (done) { toast(t("b7.created"), { type: "ok" }); await load(); }
  }

  async function editSettlement(s) {
    const f = form(s);
    const done = await modal({ title: t("b7.editTitle"), okText: t("common.save"), body: f.body, wide: true, onSubmit: () => api.patch(`${base}/settlement`, { ...f.values(), version: s.version }) });
    if (done) { toast(t("b7.saved"), { type: "ok" }); await load(); }
  }

  async function approve(s, what) {
    const neg = s.numbers?.negative;
    let reason = null;
    if (neg) {
      reason = await ask({ title: t("b7.lossTitle"), label: t("b7.rejectReason"), multiline: true, okText: t("b7.approveLoss") });
      if (!reason) return;
    } else if (!(await confirmBox(t("b7.approveTitle"), what === "approve-final" ? t("b7.approveFinalMsg") : "", { okText: what === "approve-pm" ? t("b7.approvePm") : t("b7.approveFinal"), danger: what === "approve-final" }))) return;
    await run(() => api.post(`${base}/settlement/${what}`, { loss_reason: reason }), t("b7.approved"));
    if (what === "approve-final") window.dispatchEvent(new CustomEvent("ccm:projects-changed"));
  }

  async function reject(s) {
    const reason = await ask({ title: t("b7.rejectTitle"), label: t("b7.rejectReason"), multiline: true, okText: t("b7.reject") });
    if (reason) await run(() => api.post(`${base}/settlement/reject`, { reason }), t("b7.rejected"));
  }

  function blockersPanel(items, ready) {
    if (!items.length) return ready ? h("p", { class: "muted", role: "status" }, icon("check", 16), " ", t("b7.allClear")) : null;
    return h("div", { class: "warn-box", role: "alert" }, icon("alert", 16),
      h("div", {}, h("strong", {}, t("b7.blockers")), h("ul", {}, ...items.map((b) => h("li", {}, b.message, " ", h("span", { class: "muted small" }, b.fix))))));
  }

  function numbersBlock(s) {
    const n = s.numbers;
    // Hero là lãi thực tế so với kế hoạch (số quyết toán quan trọng nhất); bốn khoản gốc là một dải bên dưới thay cho bảy ô cùng cỡ.
    return h("div", { class: "stack" },
      h("div", { class: "hm hm-solo" }, profitHero(n)),
      moneyStrip([
        { label: t("b7.contract"), value: n.contract },
        { label: t("b7.budget", { n: String(s.rev_number ?? "").padStart(2, "0") }), value: n.budget },
        { label: t("b7.actual"), value: n.actual },
        { label: t("b7.settle"), value: s.settle_value },
      ], { label: t("b7.stripLabel") }),
      n.negative ? h("p", { class: "warn-box", role: "status" }, icon("alert", 16), t("b7.profitNeg")) : null,
      h("p", { class: "muted small" }, s.snapshot ? t("b7.snap", { at: datetime(s.snap_at) }) : t("b7.live")));
  }

  function view(d) {
    const s = d.settlement;
    if (!s) {
      return h("div", { class: "stack" },
        d.project_status === "DONG"
          ? emptyState({ title: t("b7.noneClosed"), iconName: "lock" })
          : emptyState({ title: t("b7.none"), hint: t("b7.noneHint"), iconName: "inbox", actionLabel: d.can_create ? t("b7.create") : "", onAction: createSettlement }),
        d.blockers.length ? blockersPanel(d.blockers, false) : null);
    }
    const p = s.permissions;
    const head = h("div", { class: "row between" },
      h("div", { class: "row" }, h("h2", { class: "h3" }, t("b7.title")), badge(STATUS_KIND[s.status], t(`b7.st_${s.status}`)), s.cycle > 1 ? h("span", { class: "muted small" }, t("b7.round", { n: s.cycle })) : null),
      h("div", { class: "row" }, p.edit ? h("button", { type: "button", class: "cb-btn sm", onclick: () => editSettlement(s) }, t("b7.edit")) : null,
        h("a", { class: "cb-btn sm", href: `/api${base}/settlement/export` }, t("b7.export"))));
    const actions = h("div", { class: "row" },
      p.submit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => run(() => api.post(`${base}/settlement/submit`), t("b7.submitted")) }, t("b7.submit")) : null,
      p.approve_pm ? h("button", { type: "button", class: "cb-btn primary", onclick: () => approve(s, "approve-pm") }, s.numbers?.negative ? t("b7.approveLoss") : t("b7.approvePm")) : null,
      p.approve_final ? h("button", { type: "button", class: "cb-btn primary", onclick: () => approve(s, "approve-final") }, s.numbers?.negative ? t("b7.approveLoss") : t("b7.approveFinal")) : null,
      (p.approve_pm || p.approve_final) ? h("button", { type: "button", class: "cb-btn danger", onclick: () => reject(s) }, t("b7.reject")) : null);
    const inputs = panel(h("div", { class: "stack" },
      "settle_value" in s ? h("p", {}, h("strong", {}, `${t("b7.settleValue")}: `), money(s.settle_value)) : null,
      s.settle_date ? h("p", {}, h("strong", {}, `${t("b7.settleDate")}: `), date(s.settle_date)) : null,
      h("p", {}, h("strong", {}, `${t("b7.lessons")}: `), s.lessons || "–"),
      s.note ? h("p", {}, h("strong", {}, `${t("b7.note")}: `), s.note) : null,
      s.periods != null ? h("p", { class: "muted small" }, `${t("b7.periods")}: ${s.periods} · ${t("b7.ncrClosed")}: ${s.ncr_closed}`) : null));
    const rows = s.rows ? panel(h("h3", {}, t("b7.byCode")), dataTable({ caption: t("b7.byCode"), stickyFirst: true, rows: s.rows, empty: { title: t("b7.empty"), iconName: "inbox" }, columns: [
      { key: "code", label: t("b7.colCode") }, { key: "name", label: t("b7.colName") },
      { key: "budget", label: t("b7.colBudget"), align: "right", render: (r) => money(r.budget) },
      { key: "actual", label: t("b7.colActual"), align: "right", render: (r) => money(r.actual) },
      { key: "left", label: t("b7.colDiff"), align: "right", render: (r) => signed(r.budget - r.actual) },
    ] })) : null;
    const history = panel(h("h3", {}, t("b7.history")), dataTable({ caption: t("b7.history"), rows: s.history, empty: { title: t("b7.empty"), iconName: "inbox" }, columns: [
      { key: "step", label: t("b7.hStep"), render: (a) => t(`b7.step_${a.step}`) }, { key: "user", label: t("b7.hBy") },
      { key: "decision", label: t("b7.hDecision"), render: (a) => h("span", {}, t(`b7.d_${a.decision}`), a.previous ? h("span", { class: "muted small" }, ` (${t("b7.previous")})`) : null) },
      { key: "comment", label: t("b7.hComment"), render: (a) => a.comment || "" }, { key: "at", label: t("b7.hAt"), render: (a) => datetime(a.at) },
    ] }));
    return h("div", { class: "stack" }, head,
      s.closed ? h("p", { class: "warn-box", role: "status" }, icon("lock", 16), t("b7.closedBanner")) : null,
      blockersPanel(s.blockers, s.status === "NHAP" && p.submit), actions,
      s.numbers ? numbersBlock(s) : null, inputs, rows, history);
  }

  await load();
  return root;
}
