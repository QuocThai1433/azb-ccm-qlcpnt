// NCR: phiếu báo cáo không phù hợp khi một code cấp 1 vượt dự trù (spec 007 mục 6).
import { api } from "../api.js";
import { scopeEntry } from "../ui/scope-toggle.js";
import { h, mount } from "../dom.js";
import { date, datetime, money } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, askChoice, modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const CONCLUSIONS = ["DA_KHAC_PHUC", "CHAP_NHAN_VUOT", "CAP_NHAT_NGAN_SACH"];

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("ncr.title"), t("ncr.titleEm"), t("ncr.lead")));
  if (await scopeEntry("ncr", root)) return root;   // chế độ "Tất cả dự án" (spec 021)
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b4.pickProject"), iconName: "folder" }));
    return root;
  }
  const base = `/projects/${state.projectId}`;
  const box = h("div");
  root.append(box);

  async function load() {
    mount(box, loadingState());
    try {
      mount(box, view(await api.get(`${base}/ncrs`)));
    } catch (error) {
      mount(box, error.status === 403 ? emptyState({ title: t("b4.noAccess"), hint: t("b4.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  async function act(fn, ok) { try { await fn(); toast(ok, { type: "ok" }); await load(); } catch (error) { reportError(error); } }

  async function explain(n) {
    const cause = h("textarea", { name: "cause", rows: 3 });
    const action = h("textarea", { name: "action", rows: 3 });
    const done = await modal({ title: t("ncr.explainTitle", { n: n.number }), okText: t("ncr.explain"),
      body: h("div", { class: "stack" }, field(t("ncr.cause"), cause, t("ncr.min20")), field(t("ncr.action"), action, t("ncr.min20"))),
      onSubmit: () => api.post(`${base}/ncrs/${n.id}/explain`, { cause: cause.value, action: action.value }) });
    if (done) { toast(t("ncr.explained"), { type: "ok" }); await load(); }
  }

  async function closeNcr(n) {
    const c = await askChoice({ title: t("ncr.closeTitle", { n: n.number }), okText: t("ncr.close"), value: "DA_KHAC_PHUC", options: CONCLUSIONS.map((k) => ({ value: k, label: t(`ncr.c_${k}`) })) });
    if (c) await act(() => api.post(`${base}/ncrs/${n.id}/close`, { conclusion: c }), t("ncr.closed"));
  }

  async function giveBack(n) {
    const reason = await ask({ title: t("ncr.returnTitle", { n: n.number }), label: t("ncr.reasonLabel"), multiline: true, okText: t("ncr.return") });
    if (reason) await act(() => api.post(`${base}/ncrs/${n.id}/return`, { reason }), t("ncr.returned"));
  }

  async function detail(n) {
    try {
      const d = await api.get(`${base}/ncrs/${n.id}`);
      await modal({ title: d.number, okText: t("common.close"), hideCancel: true,
        body: h("div", { class: "stack" }, h("p", {}, `${t("ncr.code")}: ${d.code} – ${d.code_name} · ${t("b3.period")} ${d.period}`),
          h("p", {}, `${t("b4.bac")}: ${money(d.bac)} · ${t("b4.ac")}: ${money(d.ac)} · ${t("b4.fc")}: ${money(d.fc)} · ${t("b4.ov")}: ${d.ov}`),
          d.cause ? h("p", {}, h("strong", {}, `${t("ncr.cause")}: `), d.cause) : null, d.action ? h("p", {}, h("strong", {}, `${t("ncr.action")}: `), d.action) : null,
          d.conclusion_name ? h("p", {}, h("strong", {}, `${t("ncr.conclusion")}: `), d.conclusion_name) : null,
          h("h4", {}, t("ncr.history")), h("ul", {}, ...d.events.map((e) => h("li", {}, `${datetime(e.at)} ${e.by ? `· ${e.by}` : ""}: ${e.text}`)))) });
    } catch (error) { reportError(error); }
  }

  function view(d) {
    return panel(dataTable({ caption: t("ncr.title"), rows: d.items, empty: { title: t("ncr.empty"), hint: t("ncr.emptyHint"), iconName: "inbox" }, columns: [
      { key: "number", label: t("ncr.number"), render: (n) => h("button", { type: "button", class: "cb-btn sm", onclick: () => detail(n) }, n.number) },
      { key: "code", label: t("ncr.code"), render: (n) => `${n.code} – ${n.code_name}` }, { key: "period", label: t("b3.period") },
      { key: "ov", label: t("b4.ov"), align: "right" }, { key: "due", label: t("ncr.due"), render: (n) => date(n.due_date) },
      { key: "status", label: t("b3.colStatus"), render: (n) => h("span", {}, n.status === "DONG" ? badge("ok", n.status_name) : n.status === "DA_GIAI_TRINH" ? badge("info", n.status_name) : badge("warn", n.status_name),
        n.overdue_days ? badge("bad", t("b4.overdue", { n: n.overdue_days })) : null) },
      { key: "act", label: "", render: (n) => h("div", { class: "row" },
        d.can_explain && n.status === "MO" ? h("button", { type: "button", class: "cb-btn sm primary", onclick: () => explain(n) }, t("ncr.explain")) : null,
        d.can_close && n.status === "DA_GIAI_TRINH" ? h("button", { type: "button", class: "cb-btn sm primary", onclick: () => closeNcr(n) }, t("ncr.close")) : null,
        d.can_close && n.status === "DA_GIAI_TRINH" ? h("button", { type: "button", class: "cb-btn sm", onclick: () => giveBack(n) }, t("ncr.return")) : null) },
    ] }));
  }

  await load();
  return root;
}
