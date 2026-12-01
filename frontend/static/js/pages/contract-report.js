// Báo cáo hợp đồng thầu phụ của dự án đang chọn (spec 019): giá trị, đã thanh toán, còn lại, quyết toán, bảo hành. Cần quyền profit.view.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, money } from "../fmt.js";
import { link } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { pageHead } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";

export async function render() {
  const projectId = state.projectId;
  const head = pageHead(t("qltc.rp.title"), t("qltc.rp.titleEm"), t("qltc.rp.lead"));
  if (projectId == null) {
    return h("section", { class: "stack" }, head, emptyState({ title: t("qltc.rp.pickProject"), hint: t("qltc.rp.pickProjectHint"), iconName: "folder" }));
  }
  const box = h("div");
  const toolbar = h("div", { class: "toolbar" });
  const root = h("section", { class: "stack" }, head, toolbar, box);

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get(`/projects/${projectId}/reports/contracts`);
      mount(toolbar, h("a", { class: "cb-btn", href: `/api/projects/${projectId}/reports/contracts/export`, download: "" }, icon("download", 14), t("qltc.rp.export")));
      const total = data.total;
      mount(box, dataTable({
        caption: t("nav.contractReport"), stickyFirst: true, rowClass: (i) => (i.total ? "row-group" : null),
        columns: [
          { key: "number", label: t("qltc.rp.colContract"), render: (i) => (i.total ? h("strong", {}, i.number) : h("a", { class: "cell-title", href: link("/hop-dong/hop-dong/chi-tiet", { id: i.id, project: projectId }) }, i.number)) },
          { key: "partner", label: t("qltc.rp.colPartner") },
          { key: "value_incl", label: t("qltc.rp.colValue"), align: "right", render: (i) => money(i.value_incl) },
          { key: "paid", label: t("qltc.rp.colPaid"), align: "right", render: (i) => money(i.paid) },
          { key: "remaining", label: t("qltc.rp.colRemain"), align: "right", render: (i) => money(i.remaining) },
          { key: "settled", label: t("qltc.rp.colSettled"), align: "right", render: (i) => (i.settlement ? money(i.settlement.settled_incl) : "") },
          { key: "status", label: t("qltc.rp.colStatus"), render: (i) => (i.total ? "" : (i.settlement ? badge(STATUS_KIND[i.settlement.status], i.settlement.status_name) : badge("neutral", t("qltc.rp.noSettlement")))) },
          { key: "retention", label: t("qltc.rp.colRetention"), align: "right", render: (i) => money(i.retention_final) },
          { key: "end", label: t("qltc.rp.colEnd"), render: (i) => (i.settlement?.warranty_end ? date(i.settlement.warranty_end) : "") },
        ],
        rows: data.items.length ? [...data.items, { total: true, id: 0, number: t("qltc.rp.total"), partner: "", value_incl: total.value_incl, paid: total.paid, remaining: total.remaining, settlement: null, retention_final: total.retention_final }] : [],
        empty: { title: t("qltc.rp.empty"), hint: t("qltc.rp.emptyHint"), iconName: "folder" },
      }));
    } catch (error) {
      mount(box, error?.status === 403 ? emptyState({ title: t("qltc.rp.forbidden"), iconName: "lock" }) : errorState(error, load));
    }
  }

  await load();
  return root;
}
