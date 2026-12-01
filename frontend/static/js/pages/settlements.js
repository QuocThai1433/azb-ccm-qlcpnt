// Quyết toán hợp đồng của dự án đang chọn (spec 018): danh sách và lập quyết toán mới.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, money } from "../fmt.js";
import { link, navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { toast } from "../ui/dialogs.js";
import { pageHead } from "../ui/page.js";
import { openSettlementDialog } from "../ui/settlement-form.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";

export const qtLink = (projectId, id) => link("/hop-dong/quyet-toan/chi-tiet", { id, project: projectId });

export async function render() {
  const projectId = state.projectId;
  const head = pageHead(t("qltc.qt.title"), t("qltc.qt.titleEm"), t("qltc.qt.lead"));
  if (projectId == null) {
    return h("section", { class: "stack" }, head, emptyState({ title: t("qltc.qt.pickProject"), hint: t("qltc.qt.pickProjectHint"), iconName: "folder" }));
  }
  const box = h("div");
  const toolbar = h("div", { class: "toolbar" });
  const root = h("section", { class: "stack" }, head, toolbar, box);
  let canCreate = false;

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get(`/projects/${projectId}/settlements`);
      canCreate = data.can_create;
      mount(toolbar, canCreate ? h("button", { type: "button", class: "cb-btn primary", onclick: create }, icon("plus", 14), t("qltc.qt.add")) : null);
      mount(box, dataTable({
        caption: t("nav.settlements"),
        stickyFirst: true,
        columns: [
          { key: "number", label: t("qltc.qt.colNo"), sortable: true, render: (q) => h("a", { class: "cell-title", href: qtLink(projectId, q.id) }, q.number) },
          { key: "date", label: t("qltc.qt.colDate"), sortable: true, render: (q) => date(q.date) },
          { key: "contract", label: t("qltc.qt.colContract"), render: (q) => `${q.contract.number} · ${q.partner?.name || ""}` },
          { key: "settled", label: t("qltc.qt.colSettled"), align: "right", render: (q) => money(q.values.settled_incl) },
          { key: "pay_now", label: t("qltc.qt.colPayNow"), align: "right", render: (q) => money(q.values.pay_now) },
          { key: "status", label: t("qltc.qt.colStatus"), render: (q) => badge(STATUS_KIND[q.status], q.status_name) },
          { key: "created_by_name", label: t("qltc.qt.colBy") },
          { key: "act", label: "", className: "sticky-last", render: (q) => h("a", { class: "cb-btn sm", href: qtLink(projectId, q.id) }, t("qltc.qt.open")) },
        ],
        rows: data.items,
        empty: { title: canCreate ? t("qltc.qt.empty") : t("qltc.qt.emptyView"), hint: canCreate ? t("qltc.qt.emptyHint") : "", iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function create() {
    const done = await openSettlementDialog(projectId, {});
    if (done) { toast(t("qltc.qt.created"), { type: "ok" }); navigate(qtLink(projectId, done.item.id)); }
  }

  await load();
  return root;
}
