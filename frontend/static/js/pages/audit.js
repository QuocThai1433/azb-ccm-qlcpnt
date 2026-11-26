// Nhật ký hoạt động: ai làm gì, lúc nào. Chỉ đọc. QT xem toàn hệ thống, PM/SM xem dự án mình.
import { api } from "../api.js";
import { h, mount } from "../dom.js";
import { datetime, endOfDayIso, startOfDayIso } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { modal } from "../ui/dialogs.js";
import { readDate } from "../ui/datepicker.js";
import { debounce, pageHead } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

const BOOLEAN_TEXT = { true: t("common.yes"), false: t("common.no") };

function valueText(value) {
  if (value === null || value === undefined) return "–";
  if (typeof value === "boolean") return BOOLEAN_TEXT[String(value)];
  return typeof value === "object" ? JSON.stringify(value) : String(value);
}

/** Bảng so sánh giá trị trước và sau của một thay đổi; dòng nào đổi thì tô nền. */
function changeTable(before, after) {
  const keys = [...new Set([...Object.keys(before || {}), ...Object.keys(after || {})])].sort();
  return h(
    "div", { class: "cb-table-wrap" },
    h("table", { class: "cb-table" },
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, ""), h("th", { scope: "col" }, t("audit.before")), h("th", { scope: "col" }, t("audit.after")))),
      h("tbody", {}, ...keys.map((key) => {
        const a = before?.[key];
        const b = after?.[key];
        return h("tr", { class: valueText(a) !== valueText(b) ? "changed" : null }, h("th", { scope: "row" }, key), h("td", {}, valueText(a)), h("td", {}, valueText(b)));
      }))),
  );
}

export async function render() {
  const box = h("div");
  const text = h("input", { type: "search", placeholder: t("audit.filterText") });
  const action = h("select", { "aria-label": t("audit.filterAction") },
    h("option", { value: "" }, t("common.all")),
    ...Object.entries(t("audit.groups")).map(([value, label]) => h("option", { value }, label)));
  const project = h("select", { "aria-label": t("audit.filterProject") },
    h("option", { value: "" }, t("common.all")),
    ...state.projects.map((p) => h("option", { value: String(p.id) }, `${p.code} – ${p.name}`)));
  const from = h("input", { "data-date": "", name: "from" });
  const to = h("input", { "data-date": "", name: "to" });
  let page = 1;

  const root = h(
    "section", { class: "stack" },
    pageHead(t("audit.title"), t("audit.titleEm"), t("audit.lead")),
    h("div", { class: "toolbar" },
      h("label", { class: "cb-field grow" }, h("span", {}, t("audit.filterText")), text),
      h("label", { class: "cb-field" }, h("span", {}, t("audit.filterAction")), action),
      h("label", { class: "cb-field" }, h("span", {}, t("audit.filterProject")), project),
      h("label", { class: "cb-field" }, h("span", {}, t("audit.filterFrom")), from),
      h("label", { class: "cb-field" }, h("span", {}, t("audit.filterTo")), to)),
    box,
  );

  const projectCode = (id) => state.projects.find((p) => p.id === id)?.code || (id ? `#${id}` : "–");

  async function load() {
    mount(box, loadingState());
    const f = readDate(from);
    const g = readDate(to);
    try {
      const data = await api.get("/audit-log", {
        q: text.value.trim(), action: action.value, project_id: project.value,
        date_from: f.iso ? startOfDayIso(f.iso) : "", date_to: g.iso ? endOfDayIso(g.iso) : "", page, page_size: 25,
      });
      mount(box, dataTable({
        caption: t("nav.audit"),
        stickyFirst: true,
        columns: [
          { key: "at", label: t("audit.colTime"), className: "nowrap", render: (e) => datetime(e.at) },
          { key: "user_name", label: t("audit.colUser"), render: (e) => h("div", {}, h("div", { class: "cell-title" }, e.user_name || t("audit.unknownUser")), h("div", { class: "cell-sub" }, e.email || "")) },
          { key: "action", label: t("audit.colAction"), render: (e) => t("audit.actions")[e.action] || e.action },
          { key: "summary", label: t("audit.colSummary"), render: (e) => e.summary || "" },
          { key: "project_id", label: t("audit.colProject"), render: (e) => projectCode(e.project_id) },
          { key: "change", label: "", render: (e) => ((e.before || e.after)
            ? h("button", { type: "button", class: "cb-btn sm", onclick: () => modal({ title: t("audit.changeTitle", { summary: e.summary || e.action }), body: changeTable(e.before, e.after), wide: true, hideOk: true, cancelText: t("common.close") }) }, t("audit.viewChange"))
            : "") },
        ],
        rows: data.items,
        empty: { title: t("audit.empty"), hint: t("audit.emptyHint"), iconName: "search" },
        pager: { page, pageSize: data.page_size, total: data.total, onPage: (p) => { page = p; load(); } },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  const reload = () => { page = 1; load(); };
  text.addEventListener("input", debounce(reload));
  for (const el of [action, project]) el.addEventListener("change", reload);
  for (const el of [from, to]) el.addEventListener("change", reload);
  await load();
  return root;
}
