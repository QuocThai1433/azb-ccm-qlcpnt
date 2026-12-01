// Hợp đồng và phụ lục hợp đồng thầu phụ, danh sách của dự án đang chọn (spec 016).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, money } from "../fmt.js";
import { link, navigate } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { toast } from "../ui/dialogs.js";
import { pageHead } from "../ui/page.js";
import { openScDialog } from "../ui/subcontract-form.js";
import { dataTable } from "../ui/table.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { STATUS_KIND } from "./khkk.js";

export const scLink = (projectId, id) => link("/hop-dong/hop-dong/chi-tiet", { id, project: projectId });

export async function render() {
  const projectId = state.projectId;
  const head = pageHead(t("qltc.sc.title"), t("qltc.sc.titleEm"), t("qltc.sc.lead"));
  if (projectId == null) {
    return h("section", { class: "stack" }, head, emptyState({ title: t("qltc.sc.pickProject"), hint: t("qltc.sc.pickProjectHint"), iconName: "folder" }));
  }
  const box = h("div");
  const toolbar = h("div", { class: "toolbar" });
  const filter = h("select", { "aria-label": t("qltc.sc.kind") }, h("option", { value: "" }, t("qltc.sc.filterAll")),
    h("option", { value: "HD" }, t("qltc.sc.filterHd")), h("option", { value: "PL" }, t("qltc.sc.filterPl")));
  const root = h("section", { class: "stack" }, head, toolbar, box);
  let canEdit = false;

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get(`/projects/${projectId}/subcontracts`, { kind: filter.value });
      canEdit = data.can_edit;
      mount(toolbar, h("label", { class: "cb-field" }, h("span", { class: "visually-hidden" }, t("qltc.sc.kind")), filter),
        canEdit ? h("button", { type: "button", class: "cb-btn primary", onclick: create }, icon("plus", 14), t("qltc.sc.add")) : null);
      mount(box, dataTable({
        caption: t("nav.subcontracts"),
        stickyFirst: true,
        columns: [
          { key: "number", label: t("qltc.sc.colNo"), sortable: true, render: (s) => h("a", { class: "cell-title", href: scLink(projectId, s.id) }, s.number) },
          { key: "kind_name", label: t("qltc.sc.colKind"), render: (s) => badge(s.kind === "HD" ? "info" : "neutral", s.kind_name) },
          { key: "date", label: t("qltc.sc.colDate"), sortable: true, render: (s) => date(s.date) },
          { key: "partner", label: t("qltc.sc.colPartner"), render: (s) => (s.partner ? `${s.partner.code} – ${s.partner.name}` : "") },
          { key: "content", label: t("qltc.sc.colContent") },
          { key: "value", label: t("qltc.sc.colValue"), align: "right", render: (s) => money(s.values.value_incl) },
          { key: "status", label: t("qltc.sc.colStatus"), render: (s) => badge(STATUS_KIND[s.status], s.status_name) },
          { key: "created_by_name", label: t("qltc.sc.colBy") },
          { key: "act", label: "", className: "sticky-last", render: (s) => h("a", { class: "cb-btn sm", href: scLink(projectId, s.id) }, t("qltc.sc.open")) },
        ],
        rows: data.items,
        empty: { title: canEdit ? t("qltc.sc.empty") : t("qltc.sc.emptyView"), hint: canEdit ? t("qltc.sc.emptyHint") : "", iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function create() {
    const done = await openScDialog(projectId, { kind: "HD" });
    if (done) { toast(t("qltc.sc.created"), { type: "ok" }); navigate(scLink(projectId, done.item.id)); }
  }

  filter.addEventListener("change", load);
  await load();
  return root;
}
