// B5: phiếu đổi ngân sách (spec 010): lập phiếu VO hoặc code vượt, xem tác động lên Rev và lãi, duyệt 2 cấp, sinh Rev mới, so sánh Rev.
import { api } from "../api.js";
import { scopeEntry } from "../ui/scope-toggle.js";
import { h, icon, mount } from "../dom.js";
import { datetime, money } from "../fmt.js";
import { link } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, confirmBox, modal, toast } from "../ui/dialogs.js";
import { field, moneyInput, moneyValue } from "../ui/forms.js";
import { beforeAfterTable } from "../ui/money-strip.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const signed = (n) => (n > 0 ? `+${money(n)}` : money(n));
const STATUS_KIND = { NHAP: "info", CHO_PM: "warn", CHO_TGD: "warn", DA_DUYET: "ok" };

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("b5.title"), t("b5.titleEm"), t("b5.lead")));
  if (await scopeEntry("b5", root)) return root;   // chế độ "Tất cả dự án" (spec 021)
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b5.pickProject"), iconName: "folder" }));
    return root;
  }
  const base = `/projects/${state.projectId}`;
  const box = h("div");
  root.append(box);
  let openId = null;
  let pickable = null;

  async function load() {
    mount(box, loadingState());
    try {
      if (openId) {
        const { change } = await api.get(`${base}/change-requests/${openId}`);
        mount(box, detailView(change));
      } else {
        mount(box, listView(await api.get(`${base}/change-requests`)));
      }
    } catch (error) {
      if (openId && error.status === 404) { openId = null; await load(); return; }
      mount(box, error.status === 403 ? emptyState({ title: t("b5.noAccess"), hint: t("b5.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  async function run(fn, okText) {
    try { const r = await fn(); if (okText) toast(okText, { type: "ok" }); await load(); return r; } catch (error) { reportError(error); if (error.status === 409 || error.status === 422) await load(); return null; }
  }

  // ---------- hộp thoại ----------

  function headForm(c = null) {
    const kind = h("select", { name: "kind", "aria-label": t("b5.kind"), disabled: c ? true : null },
      ...["VO", "VUOT"].map((k) => h("option", { value: k, selected: (c?.kind || "VO") === k }, t(`b5.kind_${k}`))));
    const title = h("input", { type: "text", name: "title", value: c?.title || "", maxlength: "200", autocomplete: "off" });
    const reason = h("textarea", { name: "reason", rows: 3 }, c?.reason || "");
    const note = h("input", { type: "text", name: "link_note", value: c?.link_note || "", maxlength: "500", autocomplete: "off" });
    const delta = moneyInput("contract_delta", String(c?.contract_delta ?? 0), { negative: true });
    const deltaField = field(t("b5.contractDelta"), delta, t("b5.contractHint"));
    const sync = () => { deltaField.hidden = kind.value !== "VO"; };
    kind.addEventListener("change", sync);
    sync();
    const body = h("div", { class: "stack" }, field(t("b5.kind"), kind), field(t("b5.titleLabel"), title), field(t("b5.reasonLabel"), reason), deltaField, field(t("b5.linkNote"), note));
    const values = () => ({ kind: kind.value, title: title.value, reason: reason.value, link_note: note.value || null, contract_delta: kind.value === "VO" ? moneyValue(delta) : 0 });
    return { body, values };
  }

  async function createChange() {
    const f = headForm();
    const id = await modal({ title: t("b5.createTitle"), okText: t("b5.createOk"), body: f.body, wide: true,
      onSubmit: async () => (await api.post(`${base}/change-requests`, f.values())).id });
    if (id) { toast(t("b5.created"), { type: "ok" }); openId = id; await load(); }
  }

  async function editHead(c) {
    const f = headForm(c);
    const done = await modal({ title: t("b5.editHead"), okText: t("common.save"), body: f.body, wide: true,
      onSubmit: () => api.patch(`${base}/change-requests/${c.id}`, { ...f.values(), version: c.version }) });
    if (done) { toast(t("b5.saved"), { type: "ok" }); await load(); }
  }

  async function codeSelect(current = null) {
    if (!pickable) pickable = (await api.get(`${base}/cost-codes/pickable`)).items;
    return h("select", { name: "project_code_id", "data-search": "", "aria-label": t("b5.colCode"), disabled: current ? true : null },
      h("option", { value: "" }, t("b5.pickCode")),
      ...pickable.map((n) => h("option", { value: String(n.id), selected: n.id === current }, `${n.code} – ${n.name}`)));
  }

  async function editLine(c, l = null) {
    const code = await codeSelect(l?.project_code_id || null);
    const delta = moneyInput("delta", l ? String(l.delta) : "", { negative: true });
    const note = h("input", { type: "text", name: "note", value: l?.note || "", autocomplete: "off" });
    const done = await modal({ title: t("b5.lineTitle"), message: t("b5.lineHint"), okText: t("common.save"),
      body: h("div", { class: "stack" }, field(t("b5.colCode"), code), field(t("b5.delta"), delta), field(t("b5.note"), note)),
      onSubmit: () => {
        const nodeId = l ? l.project_code_id : Number(code.value);
        if (!nodeId) { code.focus(); return false; }
        return api.put(`${base}/change-requests/${c.id}/lines`, { project_code_id: nodeId, delta: moneyValue(delta), note: note.value || null, version: l?.version ?? null });
      } });
    if (done) { toast(t("b5.saved"), { type: "ok" }); await load(); }
  }

  async function removeLine(c, l) {
    if (await confirmBox(t("b5.removeLine"), `${l.code}: ${signed(l.delta)}`, { okText: t("b5.removeLine"), danger: true })) {
      await run(() => api.post(`${base}/change-requests/${c.id}/lines/${l.id}/remove`));
    }
  }

  async function discard(c) {
    if (await confirmBox(t("b5.discardTitle"), t("b5.discardMsg"), { okText: t("b5.discard"), danger: true })) {
      await run(() => api.post(`${base}/change-requests/${c.id}/discard`), t("b5.discarded"));
      openId = null;
      await load();
    }
  }

  async function approve(c, what) {
    const loss = c.preview?.negative;
    let reason = null;
    if (loss) {
      reason = await ask({ title: t("b5.lossTitle"), label: t("b5.rejectReason"), multiline: true, okText: t("b5.approveLoss") });
      if (!reason) return;
    } else if (!(await confirmBox(t("b5.approveTitle"), what === "approve-final" ? t("b5.approveFinalMsg") : "", { okText: what === "approve-pm" ? t("b5.approvePm") : t("b5.approveFinal") }))) return;
    const r = await run(() => api.post(`${base}/change-requests/${c.id}/${what}`, { loss_reason: reason }), t("b5.approved"));
    if (r?.new_rev_id) toast(t("b5.newRevDone"), { type: "ok" });
  }

  async function reject(c) {
    const reason = await ask({ title: t("b5.rejectTitle"), label: t("b5.rejectReason"), multiline: true, okText: t("b5.reject") });
    if (reason) await run(() => api.post(`${base}/change-requests/${c.id}/reject`, { reason }), t("b5.rejected"));
  }

  async function compare(prev, cur) {
    try {
      const d = await api.get(`${base}/rev-compare?a=${prev.id}&b=${cur.id}`);
      const rows = d.rows.filter((r) => r.diff !== 0);
      await modal({ title: t("b5.compareTitle", { a: prev.number, b: cur.number }), okText: t("common.close"), hideCancel: true, wide: true,
        body: h("div", { class: "stack" },
          d.totals ? h("p", {}, h("strong", {}, `${money(d.totals.a)} → ${money(d.totals.b)} (${signed(d.totals.diff)})`)) : null,
          dataTable({ caption: t("b5.revs"), stickyFirst: true, rows, empty: { title: t("b5.noDiff"), iconName: "inbox" }, columns: [
            { key: "code", label: t("b5.colCode"), render: (r) => h("span", { class: r.level === 1 ? "cell-title" : "" }, `${"· ".repeat(r.level - 1)}${r.code}`) },
            { key: "name", label: t("b5.colName") },
            { key: "a", label: t("b5.colA", { n: prev.number }), align: "right", render: (r) => money(r.a) },
            { key: "b", label: t("b5.colA", { n: cur.number }), align: "right", render: (r) => money(r.b) },
            { key: "diff", label: t("b5.colDiff"), align: "right", render: (r) => signed(r.diff) },
          ] })) });
    } catch (error) { reportError(error); }
  }

  // ---------- màn hình ----------

  function listView(list) {
    const showMoney = list.items.some((c) => "contract_delta" in c);
    const columns = [
      { key: "code", label: t("b5.colNo"), render: (c) => h("span", { class: "cell-title" }, c.code) },
      { key: "kind", label: t("b5.colKind"), render: (c) => t(`b5.kindShort_${c.kind}`) },
      { key: "title", label: t("b5.colTitle") },
      { key: "status", label: t("b5.colStatus"), render: (c) => h("span", {}, badge(STATUS_KIND[c.status], t(`b5.st_${c.status}`)), c.cycle > 1 ? h("span", { class: "muted small" }, ` ${t("b5.round", { n: c.cycle })}`) : null) },
      showMoney ? { key: "contract_delta", label: t("b5.colContract"), align: "right", render: (c) => money(c.contract_delta) } : null,
      { key: "x", label: "", render: (c) => h("button", { type: "button", class: "cb-btn sm", onclick: () => { openId = c.id; load(); } }, t("b5.open")) },
    ].filter(Boolean);
    const revCols = [
      { key: "number", label: t("b5.revNo"), render: (r) => h("span", { class: "cell-title" }, `Rev${String(r.number).padStart(2, "0")}`) },
      { key: "source", label: t("b5.revSource"), render: (r) => (r.source === "change" ? t("b5.src_change") : t(`b5.src_${r.source}`)) },
      { key: "at", label: t("b5.revAt"), render: (r) => (r.approved_at ? datetime(r.approved_at) : "") },
      { key: "now", label: "", render: (r) => (r.number === list.effective_rev ? badge("ok", t("b5.effective")) : "") },
      { key: "cmp", label: "", render: (r) => { const i = list.revs.indexOf(r); return i > 0 ? h("button", { type: "button", class: "cb-btn sm", onclick: () => compare(list.revs[i - 1], r) }, t("b5.compare")) : ""; } },
    ];
    return h("div", { class: "stack" },
      list.can_create ? h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn primary", onclick: createChange }, t("b5.create"))) : null,
      panel(list.items.length
        ? dataTable({ caption: t("b5.title"), rows: list.items, empty: { title: t("b5.none"), iconName: "inbox" }, columns })
        : emptyState({ title: t("b5.none"), hint: t("b5.noneHint"), iconName: "inbox" })),
      panel(h("h3", {}, t("b5.revs")), dataTable({ caption: t("b5.revs"), rows: list.revs, empty: { title: t("b5.empty"), iconName: "inbox" }, columns: revCols })));
  }

  function previewBlock(p) {
    // Bảng trước → sau → chênh (03/12/2026, thay sáu ô cùng cỡ): mỗi khoản một hàng, thấy ngay phiếu làm đổi bao nhiêu.
    const row = (label, before, after, neg = false, extra = "") => ({ label, before: money(before), after: `${money(after)}${extra}`, delta: signed(after - before), neg });
    return panel(h("h3", {}, t("b5.preview")),
      beforeAfterTable([
        row(t("b5.rowContract"), p.contract_before, p.contract_after),
        row(t("b5.rowTotal"), p.total_before, p.total_after),
        row(t("b5.rowProfit"), p.profit_before, p.profit_after, p.profit_after < 0, p.profit_pct_after != null ? ` (${p.profit_pct_after}%)` : ""),
      ], { label: "", before: t("b5.pvBefore"), after: t("b5.pvAfter"), delta: t("b5.pvDelta") }, t("b5.previewCaption")),
      p.negative ? h("p", { class: "warn-box", role: "status" }, icon("alert", 16), t("b5.profitNeg")) : null);
  }

  function detailView(c) {
    const p = c.permissions;
    const columns = [
      { key: "code", label: t("b5.colCode") },
      { key: "name", label: t("b5.colName") },
      { key: "before", label: t("b5.colBefore"), align: "right", render: (l) => money(l.before) },
      { key: "delta", label: t("b5.colDelta"), align: "right", render: (l) => signed(l.delta) },
      { key: "after", label: t("b5.colAfter"), align: "right", render: (l) => money(l.after) },
      { key: "note", label: t("b5.note"), render: (l) => l.note || "" },
      p.edit ? { key: "x", label: "", render: (l) => h("div", { class: "row" },
        h("button", { type: "button", class: "cb-btn sm", onclick: () => editLine(c, l) }, t("b5.editLine")),
        h("button", { type: "button", class: "cb-btn sm danger", onclick: () => removeLine(c, l) }, t("b5.removeLine"))) } : null,
    ].filter(Boolean);
    const head = h("div", { class: "row between" },
      h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn sm", onclick: () => { openId = null; load(); } }, t("b5.back")),
        h("h2", { class: "h3" }, `${c.code} · ${c.title}`), badge(STATUS_KIND[c.status], t(`b5.st_${c.status}`)), badge("info", t(`b5.kindShort_${c.kind}`)),
        c.cycle > 1 ? h("span", { class: "muted small" }, t("b5.round", { n: c.cycle })) : null),
      p.edit ? h("button", { type: "button", class: "cb-btn sm", onclick: () => editHead(c) }, t("b5.editHead")) : null);
    const actions = h("div", { class: "row" },
      p.edit ? h("button", { type: "button", class: "cb-btn", onclick: () => editLine(c) }, t("b5.addLine")) : null,
      p.submit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => run(() => api.post(`${base}/change-requests/${c.id}/submit`), t("b5.submitted")) }, t("b5.submit")) : null,
      p.edit ? h("button", { type: "button", class: "cb-btn danger", onclick: () => discard(c) }, t("b5.discard")) : null,
      p.approve_pm ? h("button", { type: "button", class: "cb-btn primary", onclick: () => approve(c, "approve-pm") }, c.preview?.negative ? t("b5.approveLoss") : t("b5.approvePm")) : null,
      p.approve_final ? h("button", { type: "button", class: "cb-btn primary", onclick: () => approve(c, "approve-final") }, c.preview?.negative ? t("b5.approveLoss") : t("b5.approveFinal")) : null,
      (p.approve_pm || p.approve_final) ? h("button", { type: "button", class: "cb-btn danger", onclick: () => reject(c) }, t("b5.reject")) : null);
    const history = panel(h("h3", {}, t("b5.history")),
      dataTable({ caption: t("b5.history"), rows: c.history, empty: { title: t("b5.empty"), iconName: "inbox" }, columns: [
        { key: "step", label: t("b5.hStep"), render: (a) => t(`b5.step_${a.step}`) },
        { key: "user", label: t("b5.hBy") },
        { key: "decision", label: t("b5.hDecision"), render: (a) => h("span", {}, t(`b5.d_${a.decision}`), a.previous ? h("span", { class: "muted small" }, ` (${t("b5.previous")})`) : null) },
        { key: "comment", label: t("b5.hComment"), render: (a) => a.comment || "" },
        { key: "at", label: t("b5.hAt"), render: (a) => datetime(a.at) },
      ] }));
    return h("div", { class: "stack" }, head,
      h("p", {}, c.reason), c.link_note ? h("p", { class: "muted small" }, `${t("b5.linkNote")}: ${c.link_note}`) : null,
      c.replan_hint ? h("p", { class: "warn-box", role: "status" }, icon("alert", 16), t("b5.replan"), " ", h("a", { href: link("/du-an/b6") }, t("b5.replanGo"))) : null,
      c.preview ? previewBlock(c.preview) : null,
      c.problems?.length ? h("div", { class: "warn-box", role: "alert" }, icon("alert", 16), h("div", {}, h("strong", {}, t("b5.problems")), h("ul", {}, ...c.problems.map((x) => h("li", {}, x))))) : null,
      actions, c.partial ? h("p", { class: "muted small" }, t("b5.partial")) : null,
      panel(dataTable({ caption: t("b5.title"), stickyFirst: true, rows: c.lines, empty: { title: t("b5.noLines"), iconName: "inbox" }, columns })), history);
  }

  const wanted = new URLSearchParams(window.location.search).get("change");
  if (wanted && Number(wanted)) openId = Number(wanted);
  await load();
  return root;
}
