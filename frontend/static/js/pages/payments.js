// Thanh toán của dự án đang chọn (spec 017): danh sách, lọc theo loại, lập thanh toán mới.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, money } from "../fmt.js";
import { link, navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { toast } from "../ui/dialogs.js";
import { pageHead } from "../ui/page.js";
import { openPaymentDialog } from "../ui/payment-form.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";

export const payLink = (projectId, id) => link("/hop-dong/thanh-toan/chi-tiet", { id, project: projectId });

export async function render() {
  const projectId = state.projectId;
  const head = pageHead(t("qltc.pay.title"), t("qltc.pay.titleEm"), t("qltc.pay.lead"));
  if (projectId == null) {
    return h("section", { class: "stack" }, head, emptyState({ title: t("qltc.pay.pickProject"), hint: t("qltc.pay.pickProjectHint"), iconName: "folder" }));
  }
  const box = h("div");
  const toolbar = h("div", { class: "toolbar" });
  const filter = h("select", { "aria-label": t("qltc.pay.kindLabel") }, h("option", { value: "" }, t("qltc.pay.kindAll")),
    h("option", { value: "NTP" }, t("qltc.pay.kindNtp")), h("option", { value: "MH" }, t("qltc.pay.kindMh")), h("option", { value: "BCH" }, t("qltc.pay.kindBch")));
  const root = h("section", { class: "stack" }, head, toolbar, box);
  const kindName = { NTP: t("qltc.pay.kindNtp"), MH: t("qltc.pay.kindMh"), BCH: t("qltc.pay.kindBch") };
  let creatable = [];

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get(`/projects/${projectId}/payments`, { kind: filter.value });
      creatable = Object.entries(data.can_create).filter(([, ok]) => ok).map(([k]) => k);
      mount(toolbar, h("label", { class: "cb-field" }, h("span", { class: "visually-hidden" }, t("qltc.pay.kindLabel")), filter),
        creatable.length ? h("button", { type: "button", class: "cb-btn primary", onclick: create }, icon("plus", 14), t("qltc.pay.add")) : null);
      mount(box, dataTable({
        caption: t("nav.payments"),
        stickyFirst: true,
        columns: [
          { key: "number", label: t("qltc.pay.colNo"), sortable: true, render: (p) => h("a", { class: "cell-title", href: payLink(projectId, p.id) }, p.number) },
          { key: "kind_name", label: t("qltc.pay.colKind"), render: (p) => kindName[p.kind] },
          { key: "request_no", label: t("qltc.pay.colRequest"), align: "right", sortable: true },
          { key: "date", label: t("qltc.pay.colDate"), sortable: true, render: (p) => date(p.date) },
          { key: "object", label: t("qltc.pay.colObject"), render: (p) => (p.contract ? `${p.contract.number} · ${p.partner?.name || ""}` : (p.partner ? p.partner.name : (p.custodian ? p.custodian.full_name : ""))) },
          { key: "done", label: t("qltc.pay.colDone"), align: "right", render: (p) => money(p.values.done_incl ?? p.values.this ?? 0) },
          { key: "ask", label: t("qltc.pay.colAsk"), align: "right", render: (p) => money(p.values.request) },
          { key: "status", label: t("qltc.pay.colStatus"), render: (p) => badge(STATUS_KIND[p.status], p.status_name) },
          { key: "created_by_name", label: t("qltc.pay.colBy") },
          { key: "act", label: "", className: "sticky-last", render: (p) => h("a", { class: "cb-btn sm", href: payLink(projectId, p.id) }, t("qltc.pay.open")) },
        ],
        rows: data.items,
        empty: { title: creatable.length ? t("qltc.pay.empty") : t("qltc.pay.emptyView"), hint: creatable.length ? t("qltc.pay.emptyHint") : "", iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function create() {
    const done = await openPaymentDialog(projectId, { kinds: creatable });
    if (done) { toast(t("qltc.pay.created"), { type: "ok" }); navigate(payLink(projectId, done.item.id)); }
  }

  filter.addEventListener("change", load);
  await load();
  return root;
}
