// Kế hoạch doanh thu chi phí (BCTC), danh sách của dự án đang chọn và đối chiếu với Rev (spec 015).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, money } from "../fmt.js";
import { link, navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { toast } from "../ui/dialogs.js";
import { openPlanDialog } from "../ui/profit-plan-form.js";
import { STATUS_KIND } from "./khkk.js";
import { pageHead } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";

export const detailLink = (projectId, id) => link("/hop-dong/doanh-thu-chi-phi/chi-tiet", { id, project: projectId });
export const margin = (p) => (p.margin_bp == null ? t("qltc.bc.marginNone") : `${(p.margin_bp / 100).toLocaleString("vi-VN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`);

export async function render() {
  const projectId = state.projectId;
  const head = pageHead(t("qltc.bc.title"), t("qltc.bc.titleEm"), t("qltc.bc.lead"));
  if (projectId == null) {
    return h("section", { class: "stack" }, head, emptyState({ title: t("qltc.bc.pickProject"), hint: t("qltc.bc.pickProjectHint"), iconName: "folder" }));
  }
  const box = h("div");
  const sumBox = h("div");
  const toolbar = h("div", { class: "toolbar" });
  const root = h("section", { class: "stack" }, head, toolbar, sumBox, box);

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get(`/projects/${projectId}/profit-plans`);
      mount(toolbar, data.can_edit ? h("button", { type: "button", class: "cb-btn primary", onclick: create }, icon("plus", 14), t("qltc.bc.add")) : null);
      await paintSummary();
      mount(box, dataTable({
        caption: t("nav.profitPlans"),
        stickyFirst: true,
        columns: [
          { key: "number", label: t("qltc.bc.colNo"), sortable: true, render: (p) => h("a", { class: "cell-title", href: detailLink(projectId, p.id) }, p.number) },
          { key: "revision", label: t("qltc.bc.colRev"), align: "right", render: (p) => `${p.revision}${p.is_latest ? "" : ` · ${t("qltc.bc.notLatest")}`}` },
          { key: "date", label: t("qltc.bc.colDate"), sortable: true, render: (p) => date(p.date) },
          { key: "package_name", label: t("qltc.bc.colPackage") },
          { key: "item", label: t("qltc.bc.colItem") },
          { key: "revenue", label: t("qltc.bc.colSign"), align: "right", sortable: true, render: (p) => money(p.revenue) },
          { key: "cost", label: t("qltc.bc.colPay"), align: "right", sortable: true, render: (p) => money(p.cost) },
          { key: "profit", label: t("qltc.bc.colProfit"), align: "right", sortable: true, render: (p) => money(p.profit) },
          { key: "margin_bp", label: t("qltc.bc.colMargin"), align: "right", render: (p) => margin(p) },
          { key: "status", label: t("qltc.bc.colStatus"), render: (p) => badge(STATUS_KIND[p.status], p.status_name) },
          { key: "created_by_name", label: t("qltc.bc.colBy") },
          { key: "act", label: "", className: "sticky-last", render: (p) => h("a", { class: "cb-btn sm", href: detailLink(projectId, p.id) }, t("qltc.bc.open")) },
        ],
        rows: data.items,
        empty: { title: data.can_edit ? t("qltc.bc.empty") : t("qltc.bc.emptyView"), hint: data.can_edit ? t("qltc.bc.emptyHint") : "", iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function paintSummary() {
    try {
      const s = await api.get(`/projects/${projectId}/profit-plans/summary`);
      const kv = (label, value) => h("div", {}, h("dt", {}, label), h("dd", {}, value));
      const cmp = (n) => (n === 0 ? t("qltc.bc.sumEqual") : `${money(Math.abs(n))} (${n > 0 ? t("qltc.bc.sumOver") : t("qltc.bc.sumUnder")})`);
      const rev = s.rev;
      mount(sumBox, h("div", { class: "panel stack" }, h("h3", { class: "sub-title" }, t("qltc.bc.summaryTitle")), h("p", { class: "hint" }, t("qltc.bc.summaryHint")),
        s.plans.length ? h("dl", { class: "kv" },
          kv(t("qltc.bc.sumPlans"), String(s.plans.length)), kv(t("qltc.bc.sumRevenue"), money(s.total.revenue)), kv(t("qltc.bc.sumCost"), money(s.total.cost)),
          kv(t("qltc.bc.sumProfit"), `${money(s.total.profit)} · ${margin(s.total)}`),
          ...(rev ? [kv(t("qltc.bc.sumContract"), rev.contract_value == null ? "" : money(rev.contract_value)), kv(t("qltc.bc.sumRevTotal"), money(rev.total)),
            kv(t("qltc.bc.sumRevProfit"), rev.profit == null ? "" : money(rev.profit)), kv(t("qltc.bc.sumCostDiff"), cmp(rev.cost_diff)),
            kv(t("qltc.bc.sumRevenueDiff"), rev.revenue_diff == null ? "" : cmp(rev.revenue_diff))] : []))
          : h("p", { class: "hint" }, t("qltc.bc.sumNone")),
        s.plans.length && !rev ? h("p", { class: "hint" }, t("qltc.bc.sumNoRev")) : null));
    } catch { mount(sumBox, ""); }
  }

  async function create() {
    const done = await openPlanDialog(projectId);
    if (done) { toast(t("qltc.bc.created"), { type: "ok" }); navigate(detailLink(projectId, done.plan.id)); }
  }

  await load();
  return root;
}
