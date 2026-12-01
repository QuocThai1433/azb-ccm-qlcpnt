// Kế hoạch ký kết hợp đồng, danh sách của dự án đang chọn (spec 014).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, money } from "../fmt.js";
import { link, navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { toast } from "../ui/dialogs.js";
import { openPlanDialog } from "../ui/khkk-form.js";
import { pageHead } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";

export const STATUS_KIND = { NHAP: "neutral", TRA_VE: "warn", CHO_DUYET: "info", DA_DUYET: "ok" };
export const detailLink = (projectId, id) => link("/hop-dong/ke-hoach-ky-ket/chi-tiet", { id, project: projectId });

export async function render() {
  const projectId = state.projectId;
  const head = pageHead(t("qltc.khkk.title"), t("qltc.khkk.titleEm"), t("qltc.khkk.lead"));
  if (projectId == null) {
    return h("section", { class: "stack" }, head, emptyState({ title: t("qltc.khkk.pickProject"), hint: t("qltc.khkk.pickProjectHint"), iconName: "folder" }));
  }
  const box = h("div");
  const toolbar = h("div", { class: "toolbar" });
  const root = h("section", { class: "stack" }, head, toolbar, box);

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get(`/projects/${projectId}/khkk`);
      mount(toolbar, data.can_edit ? h("button", { type: "button", class: "cb-btn primary", onclick: create }, icon("plus", 14), t("qltc.khkk.add")) : null);
      mount(box, dataTable({
        caption: t("nav.khkk"),
        stickyFirst: true,
        columns: [
          { key: "number", label: t("qltc.khkk.colNo"), sortable: true, render: (p) => h("a", { class: "cell-title", href: detailLink(projectId, p.id) }, p.number) },
          { key: "revision", label: t("qltc.khkk.colRev"), align: "right", render: (p) => `${p.revision}${p.is_latest ? "" : ` · ${t("qltc.khkk.notLatest")}`}` },
          { key: "date", label: t("qltc.khkk.colDate"), sortable: true, render: (p) => date(p.date) },
          { key: "package_name", label: t("qltc.khkk.colPackage") },
          { key: "sign_total", label: t("qltc.khkk.colSign"), align: "right", sortable: true, render: (p) => money(p.sign_total) },
          { key: "payment_total", label: t("qltc.khkk.colPay"), align: "right", sortable: true, render: (p) => money(p.payment_total) },
          { key: "status", label: t("qltc.khkk.colStatus"), render: (p) => badge(STATUS_KIND[p.status], p.status_name) },
          { key: "created_by_name", label: t("qltc.khkk.colBy") },
          { key: "act", label: "", className: "sticky-last", render: (p) => h("a", { class: "cb-btn sm", href: detailLink(projectId, p.id) }, t("qltc.khkk.open")) },
        ],
        rows: data.items,
        empty: { title: data.can_edit ? t("qltc.khkk.empty") : t("qltc.khkk.emptyView"), hint: data.can_edit ? t("qltc.khkk.emptyHint") : "", iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function create() {
    const done = await openPlanDialog(projectId);
    if (done) { toast(t("qltc.khkk.created"), { type: "ok" }); navigate(detailLink(projectId, done.plan.id)); }
  }

  await load();
  return root;
}
