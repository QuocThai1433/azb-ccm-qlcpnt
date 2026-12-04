// Định mức nội bộ AZB (spec 024, chỉ xem): cây bộ môn bên trái, danh sách mã định mức bên phải; bấm "Xem" ra công thức
// (vật tư, nhân công, máy thi công cho một đơn vị định mức). Dữ liệu nạp bằng lệnh `import-norms`, chưa có giá.
import { api } from "../api.js";
import { number } from "../fmt.js";
import { h, mount } from "../dom.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { modal } from "../ui/dialogs.js";
import { groupTree } from "../ui/group-tree.js";
import { debounce, pageHead } from "../ui/page.js";
import { errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const PAGE_SIZE = 50;

function select(label, options, onChange) {
  const el = h("select", { "aria-label": label }, h("option", { value: "" }, label), ...options.map((o) => h("option", { value: o.code }, o.name)));
  el.addEventListener("change", () => onChange(el.value));
  return h("label", { class: "cb-field" }, h("span", { class: "visually-hidden" }, label), el);
}

function linesSummary(n) {
  const parts = [["VT", t("norms.vt")], ["NC", t("norms.nc")], ["MTC", t("norms.mtc")]]
    .filter(([k]) => n.lines[k]).map(([k, name]) => `${n.lines[k]} ${name}`);
  return parts.join(" · ") || "—";
}

/** Hộp chi tiết một mã định mức; trang Dòng tiền (spec 023) dùng lại để mở từ dòng BOQ. */
export async function showDetail(code) {
  let d;
  try {
    d = await api.get(`/norms/${encodeURIComponent(code)}`);
  } catch (error) {
    await modal({ title: t("norms.detailTitle", { code }), body: errorState(error, null), hideOk: true, cancelText: t("common.close") });
    return;
  }
  const meta = [[t("norms.discipline"), d.discipline], [t("norms.workType"), d.work_type], [t("norms.wbs"), d.wbs], [t("norms.unit"), d.unit]]
    .filter(([, v]) => v).map(([k, v]) => `${k}: ${v}`);
  const table = dataTable({
    caption: t("norms.recipe"), stickyFirst: true,
    columns: [
      { key: "res", label: t("norms.colRes"), render: (l) => h("div", {}, h("span", { class: "cell-title" }, l.res_code), h("div", { class: "cell-sub" }, l.name)) },
      { key: "type", label: t("norms.colType"), render: (l) => l.type_name },
      { key: "qty", label: t("norms.colQty"), align: "right", render: (l) => number(l.qty, 4) },
      { key: "waste", label: t("norms.colWaste"), align: "right", render: (l) => `${number(l.waste * 100, 2)}%` },
      { key: "factor", label: t("norms.colFactor"), align: "right", render: (l) => number(l.factor, 4) },
      { key: "unit", label: t("norms.unit"), render: (l) => l.unit || "" },
    ],
    rows: d.lines,
    empty: { title: t("norms.noRecipe"), hint: t("norms.noRecipeHint"), iconName: "folder" },
  });
  await modal({
    title: t("norms.detailTitle", { code: d.code }), wide: true, hideOk: true, cancelText: t("common.close"),
    body: h("div", { class: "stack" }, h("p", {}, d.description, " ", badge(d.status === "OK" ? "ok" : "neutral", d.status_name)), h("p", { class: "hint" }, meta.join(" · ")), table),
  });
}

export async function render() {
  const tree = await api.get("/norms/tree");
  let discipline = "";
  let workType = "";
  let status = "";
  let page = 1;
  const box = h("div");
  const search = h("input", { type: "search", autocomplete: "off", placeholder: t("norms.search"), "aria-label": t("norms.search") });
  const treeEl = groupTree({
    nodes: tree.disciplines.map((d) => ({ code: d.code, name: d.name, parent: null, count: d.count })),
    rootLabel: t("norms.treeRoot"), rootCount: tree.totals.norms, label: t("norms.treeLabel"),
    onSelect: (code) => { discipline = code; page = 1; load(); },
  });
  const root = h("section", { class: "stack" },
    pageHead(t("norms.title"), t("norms.titleEm"), t("norms.lead", { norms: tree.totals.norms, resources: tree.totals.resources, recipes: tree.totals.recipes })),
    h("div", { class: "toolbar" },
      h("label", { class: "cb-field grow" }, h("span", { class: "visually-hidden" }, t("common.search")), search),
      select(t("norms.allWorkTypes"), tree.work_types, (v) => { workType = v; page = 1; load(); }),
      select(t("norms.allStatuses"), tree.statuses, (v) => { status = v; page = 1; load(); })),
    h("div", { class: "obj-split" }, h("div", { class: "panel code-tree-panel" }, treeEl), h("div", { class: "obj-main" }, box)));

  async function load() {
    mount(box, loadingState());
    try {
      const q = search.value.trim();
      const data = await api.get("/norms", { discipline, work_type: workType, status, q, page, page_size: PAGE_SIZE });
      mount(box, dataTable({
        caption: t("nav.norms"), stickyFirst: true,
        columns: [
          { key: "code", label: t("norms.colCode"), render: (n) => h("span", { class: "cell-title" }, n.code) },
          { key: "description", label: t("norms.colDesc") },
          { key: "unit", label: t("norms.unit"), render: (n) => n.unit || "" },
          { key: "lines", label: t("norms.colLines"), render: linesSummary },
          { key: "status", label: t("norms.colStatus"), render: (n) => badge(n.status === "OK" ? "ok" : "neutral", n.status_name) },
          { key: "act", label: "", className: "sticky-last", render: (n) => h("button", { type: "button", class: "cb-btn sm", onclick: () => showDetail(n.code) }, t("norms.view")) },
        ],
        rows: data.items,
        pager: { page: data.page, pageSize: data.page_size, total: data.total, onPage: (n) => { page = n; load(); } },
        empty: tree.totals.norms
          ? { title: t("norms.empty"), hint: t("common.noResultsHint"), iconName: "search" }
          : { title: t("norms.emptyAll"), hint: t("norms.emptyAllHint"), iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  search.addEventListener("input", debounce(() => { page = 1; load(); }, 300));
  await load();
  return root;
}
