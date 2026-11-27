// B2/B6: kế hoạch chi tiết theo tuần (spec 005) và phiên bản điều chỉnh (spec 008).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, datetime, money, moneyWords } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, confirmBox, modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { openImport } from "../ui/import-dialog.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

export async function render(ctx = {}) {
  const b6 = ctx.b6 === true;     // trang B6 dùng lại màn hình B2: cùng phiên bản kế hoạch, khác tiêu đề
  const root = h("section", { class: "stack" }, b6 ? pageHead(t("b6.title"), t("b6.titleEm"), t("b6.lead")) : pageHead(t("b2.title"), t("b2.titleEm"), t("b2.lead")));
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b2.pickProject"), iconName: "folder" }));
    return root;
  }
  const base = `/projects/${state.projectId}`;
  const box = h("div");
  root.append(box);
  let data = null;
  let mode = "week";
  let versionId = null;

  async function load() {
    mount(box, loadingState());
    try {
      const q = `?mode=${mode}${versionId ? `&version_id=${versionId}` : ""}`;
      data = await api.get(`${base}/plan${q}`);
      mount(box, view());
    } catch (error) {
      mount(box, error.status === 403 ? emptyState({ title: t("b2.noAccess"), hint: t("b2.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  async function run(fn, okText) {
    try { const r = await fn(); if (okText) toast(okText, { type: "ok" }); await load(); return r; } catch (error) {
      if (error.data?.unbalanced?.length) {
        toast(`${error.message} ${error.data.unbalanced.map((b) => `${b.code}: ${money(b.diff)}`).join("; ")}`, { type: "error" });
      } else { reportError(error); }
      if (error.status === 409) await load();
      return null;
    }
  }

  // Thêm 1 tuần: cột mới nằm cuối bảng, nên báo rõ ngày tuần mới và cuộn bảng tới cột đó để người dùng thấy ngay.
  async function addWeek() {
    const ok = await run(() => api.post(`${base}/plan/${data.current.id}/add-weeks`, { count: 1 }), null);
    if (ok === null) return;
    const last = data.current.weeks[data.current.weeks.length - 1];
    toast(t("b2.weekAdded", { week: date(last) }), { type: "ok" });
    const wrap = box.querySelector(".cb-table-wrap");
    if (wrap) wrap.scrollLeft = wrap.scrollWidth;
  }

  // Bớt tuần cuối đã thêm; máy chủ từ chối (409) nếu tuần đó còn tiền, thông báo lỗi nói rõ cách sửa.
  async function removeWeek() {
    const last = data.current.weeks[data.current.weeks.length - 1];
    if (!(await confirmBox(t("b2.removeWeekTitle", { week: date(last) }), t("b2.removeWeekMsg"), { okText: t("b2.removeWeek"), danger: true }))) return;
    await run(() => api.post(`${base}/plan/${data.current.id}/remove-week`), t("b2.weekRemoved", { week: date(last) }));
  }

  async function createFirst() { const r = await run(() => api.post(`${base}/plan`), t("b2.created")); if (r) versionId = r.id; await load(); }

  async function createNext() {
    const reason = h("textarea", { name: "reason", rows: 3 });
    const link = h("input", { type: "text", name: "link_note", autocomplete: "off" });
    const done = await modal({ title: t("b2.nextTitle"), okText: t("b2.nextOk"),
      body: h("div", { class: "stack" }, field(t("b2.reason"), reason), field(t("b2.linkNote"), link)),
      onSubmit: () => api.post(`${base}/plan/next`, { reason: reason.value, link_note: link.value || null }) });
    if (done) { versionId = done.id; toast(t("b2.created"), { type: "ok" }); await load(); }
  }

  async function editRow(cur, r) {
    const inputs = cur.weeks.map((w) => {
      const locked = cur.locked_weeks.includes(w);
      return { w, locked, el: h("input", { type: "text", inputmode: "numeric", autocomplete: "off", value: String(r.cells[w] ?? 0), disabled: locked }) };
    });
    const done = await modal({ title: t("b2.editTitle", { code: r.code }), okText: t("common.save"),
      body: h("div", { class: "stack" }, h("p", { class: "muted small" }, t("b2.editHint", { budget: money(r.budget) })),
        ...inputs.map((i) => field(`${t("b2.weekOf")} ${date(i.w)}${i.locked ? ` (${t("b2.locked")})` : ""}`, i.el))),
      onSubmit: () => api.put(`${base}/plan/${cur.id}/cells`, { cells: inputs.filter((i) => !i.locked && String(r.cells[i.w] ?? 0) !== i.el.value.trim())
        .map((i) => ({ project_code_id: r.id, week_start: i.w, amount: i.el.value.trim() || "0", version: r.versions?.[i.w] })) }) });
    if (done) { toast(t("b2.saved"), { type: "ok" }); await load(); }
  }

  async function rebalance(cur, r) {
    if (await confirmBox(t("b2.rebalanceTitle", { code: r.code }), t("b2.rebalanceMsg"), { okText: t("b2.rebalance") })) {
      await run(() => api.post(`${base}/plan/${cur.id}/tools/rebalance`, { project_code_id: r.id }), t("b2.saved"));
    }
  }

  async function evenRow(cur, r) {
    await run(() => api.post(`${base}/plan/${cur.id}/tools/even`, { project_code_id: r.id, from_week: cur.weeks.find((w) => !cur.locked_weeks.includes(w)), to_week: cur.weeks[cur.weeks.length - 1] }), t("b2.saved"));
  }

  async function importExcel(cur) {
    const r = await openImport({ title: t("b2.import"), url: `${base}/plan/${cur.id}/import`, columns: "Mã chi phí, Tuần bắt đầu, Số tiền", templateUrl: `/api${base}/plan-import-template` });
    if (r?.imported != null) { toast(t("imp.imported", { count: r.imported }), { type: "ok" }); await load(); }
  }

  async function reject(cur) {
    const reason = await ask({ title: t("b2.rejectTitle"), label: t("b2.reasonLabel"), multiline: true, okText: t("b2.reject") });
    if (reason) await run(() => api.post(`${base}/plan/${cur.id}/reject`, { reason }), t("b2.rejected"));
  }

  async function discard(cur) {
    if (await confirmBox(t("b2.discardTitle"), t("b2.discardMsg"), { okText: t("b2.discard"), danger: true })) {
      versionId = null;
      await run(() => api.post(`${base}/plan/${cur.id}/discard`), t("b2.discarded"));
    }
  }

  async function compare(cur) {
    const older = data.versions.filter((v) => v.number < cur.number);
    if (!older.length) return;
    const old = older[older.length - 1];
    try {
      const c = await api.get(`${base}/plan/compare?old=${old.id}&new=${cur.id}`);
      const rows = c.rows.filter((r) => r.changes.length);
      await modal({ title: t("b2.compareTitle", { a: old.number, b: cur.number }), okText: t("common.close"), hideCancel: true,
        body: rows.length ? h("div", { class: "stack" }, ...rows.map((r) => h("div", {}, h("strong", {}, r.code), " ", r.same_total ? badge("ok", t("b2.sameTotal")) : badge("bad", t("b2.diffTotal")),
          h("ul", {}, ...r.changes.map((x) => h("li", {}, `${date(x.week)}: ${money(x.old)} → ${money(x.new)} (${x.diff > 0 ? "+" : ""}${money(x.diff)})`)))))) : h("p", {}, t("b2.noChange")) });
    } catch (error) { reportError(error); }
  }

  function view() {
    const cur = data.current;
    const picker = h("select", { "aria-label": t("b2.version"), onchange: (e) => { versionId = Number(e.target.value); load(); } },
      ...data.versions.map((v) => h("option", { value: String(v.id), selected: cur && v.id === cur.id }, `v${v.number} · ${v.status_name}`)));
    const modeSel = h("select", { "aria-label": t("b2.mode"), onchange: (e) => { mode = e.target.value; load(); } },
      ...["week", "period", "month"].map((m) => h("option", { value: m, selected: m === mode }, t(`b2.mode_${m}`))));
    if (!cur) {
      return emptyState({ title: t("b2.none"), hint: t("b2.noneHint"), iconName: "inbox", actionLabel: data.can_create_first ? t("b2.createFirst") : "", onAction: createFirst });
    }
    const p = cur.permissions;
    const editable = p.edit && mode === "week";
    const columns = [
      { key: "code", label: t("b2.colCode"), render: (r) => h("span", { class: "cell-title" }, r.code) },
      { key: "name", label: t("b2.colName"), className: "col-name" },
      // Cột nút đặt ngay sau Tên (không để cuối bảng) để luôn thấy khi bảng có nhiều tuần phải cuộn ngang.
      editable ? { key: "x", label: "", render: (r) => h("div", { class: "cell-actions nowrap" },
        h("button", { type: "button", class: "cb-btn sm", onclick: () => editRow(cur, r) }, t("b2.edit")),
        h("button", { type: "button", class: "cb-btn sm", onclick: () => evenRow(cur, r) }, t("b2.even")),
        h("button", { type: "button", class: "cb-btn sm", onclick: () => rebalance(cur, r) }, t("b2.rebalance"))) } : null,
      { key: "budget", label: t("b2.colBudget"), align: "right", render: (r) => h("span", { title: money(r.budget) }, moneyWords(r.budget)) },
      ...cur.columns.map((k) => ({ key: k, label: mode === "week" ? date(k) : k, align: "right", render: (r) => h("span", { title: money(r.cells[k] ?? 0) }, moneyWords(r.cells[k] ?? 0)) })),
      { key: "unallocated", label: t("b2.colRest"), align: "right", render: (r) => (r.unallocated === 0 ? badge("ok", "0") : badge("warn", moneyWords(r.unallocated))) },
    ].filter(Boolean);
    const head = h("div", { class: "row between" },
      h("div", { class: "row" }, picker, modeSel, badge("info", cur.status_name)),
      h("div", { class: "row" },
        editable ? h("button", { type: "button", class: "cb-btn sm", onclick: () => importExcel(cur) }, t("b2.import")) : null,
        editable ? h("button", { type: "button", class: "cb-btn sm", onclick: addWeek }, t("b2.addWeek")) : null,
        editable && cur.extra_weeks > 0 ? h("button", { type: "button", class: "cb-btn sm", onclick: removeWeek }, t("b2.removeWeek")) : null,
        cur.number > 1 ? h("button", { type: "button", class: "cb-btn sm", onclick: () => compare(cur) }, t("b2.compare")) : null,
        h("a", { class: "cb-btn sm", href: `/api${base}/plan/${cur.id}/export?mode=${mode}` }, t("b2.export")),
        data.can_create_next ? h("button", { type: "button", class: "cb-btn sm primary", onclick: createNext }, t("b2.createNext")) : null));
    const actions = h("div", { class: "row" },
      p.edit && cur.status === "NHAP" ? h("button", { type: "button", class: "cb-btn primary", onclick: () => run(() => api.post(`${base}/plan/${cur.id}/submit`), t("b2.submitted")) }, t("b2.submit")) : null,
      p.approve ? h("button", { type: "button", class: "cb-btn primary", onclick: async () => { if (await confirmBox(t("b2.approveTitle"), t("b2.approveMsg"), { okText: t("b2.approve") })) await run(() => api.post(`${base}/plan/${cur.id}/approve`, {}), t("b2.approved")); } }, t("b2.approve")) : null,
      p.approve ? h("button", { type: "button", class: "cb-btn danger", onclick: () => reject(cur) }, t("b2.reject")) : null,
      p.edit && cur.status === "NHAP" ? h("button", { type: "button", class: "cb-btn danger", onclick: () => discard(cur) }, t("b2.discard")) : null);
    const why = cur.number > 1 && cur.reason ? h("p", { class: "muted" }, `${t("b2.reason")}: ${cur.reason}${cur.link_note ? ` · ${cur.link_note}` : ""}`) : null;
    const reject_note = cur.reject_reason && cur.status === "NHAP" ? h("p", { class: "warn-box", role: "status" }, icon("alert", 16), `${t("b2.rejectedWhy")}: ${cur.reject_reason}`) : null;
    const warnings = (cur.warnings || []).map((w) => h("p", { class: "warn-box", role: "status" }, icon("alert", 16), w));
    const history = panel(h("div", { class: "stack" }, h("h3", {}, t("b2.history")),
      dataTable({ caption: t("b2.history"), rows: cur.history, empty: { title: t("b2.noHistory"), iconName: "inbox" }, columns: [
        { key: "user", label: t("b2.hBy") }, { key: "decision", label: t("b2.hDecision"), render: (a) => t(`b2.d_${a.decision}`) },
        { key: "comment", label: t("b2.hComment"), render: (a) => a.comment || "" }, { key: "at", label: t("b2.hAt"), render: (a) => datetime(a.at) }] })));
    return h("div", { class: "stack" }, head, why, reject_note, ...warnings, actions,
      panel(dataTable({ caption: t("b2.title"), stickyFirst: true, rows: cur.rows, empty: { title: t("b2.empty"), iconName: "inbox" }, columns })), history);
  }

  await load();
  return root;
}
