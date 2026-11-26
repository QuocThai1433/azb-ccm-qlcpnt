// Trang chủ: lời chào và danh sách dự án người dùng được thấy. Bảng tổng hợp cảnh báo sẽ bổ sung ở spec 007.
import { api } from "../api.js";
import { h } from "../dom.js";
import { setProject, state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { pageHead } from "../ui/page.js";
import { dataTable } from "../ui/table.js";

async function overviewPanel() {
  try {
    const { projects } = await api.get("/dashboard/overview");
    if (!projects.length) return null;
    return h("div", { class: "stack" }, h("h2", {}, t("home.overviewTitle")), dataTable({
      caption: t("home.overviewTitle"), stickyFirst: true, rows: projects,
      empty: { title: t("home.noProjects"), iconName: "folder" },
      columns: [
        { key: "code", label: t("home.colCode"), render: (p) => h("span", { class: "cell-title" }, p.code) },
        { key: "name", label: t("home.colName") },
        { key: "last", label: t("home.lastPeriod"), render: (p) => (p.last_period ? `${t("b3.period")} ${p.last_period}` : t("home.noReport")) },
        { key: "lv", label: t("home.levels"), render: (p) => h("span", {}, badge("ok", `${p.counts.ON}`), " ", badge("warn", `${p.counts.CHU_Y}`), " ", badge("bad", `${p.counts.VUOT}`)) },
        { key: "ncr", label: t("home.openNcr"), render: (p) => h("span", {}, String(p.open_ncr), p.overdue_ncr ? badge("bad", t("b4.overdue", { n: p.overdue_ncr })) : null) },
        { key: "pick", label: "", render: (p) => h("button", { type: "button", class: "cb-btn sm", onclick: () => setProject(p.project_id) }, t("home.open")) },
      ],
    }));
  } catch (error) {
    return null;       // thiếu quyền hoặc lỗi tạm: trang chủ vẫn dùng được
  }
}

export async function render() {
  const name = state.user.full_name;
  const overview = await overviewPanel();
  return h(
    "section", { class: "stack" },
    pageHead(t("home.title"), t("home.titleEm"), t("home.hello", { name })),
    overview,
    h("h2", {}, t("home.projectsTitle")),
    h("p", { class: "muted", hidden: !state.projects.length }, t("home.leadProjects")),
    dataTable({
      caption: t("home.projectsTitle"),
      stickyFirst: true,
      columns: [
        { key: "code", label: t("home.colCode"), sortable: true, render: (p) => h("span", { class: "cell-title" }, p.code) },
        { key: "name", label: t("home.colName"), sortable: true },
        {
          key: "pick", label: "",
          render: (p) => (p.id === state.projectId
            ? badge("ok", t("home.current"))
            : h("button", { type: "button", class: "cb-btn sm", onclick: () => setProject(p.id) }, t("home.open"))),
        },
      ],
      rows: state.projects,
      empty: { title: t("home.noProjects"), hint: t("home.noProjectsHint"), iconName: "folder" },
    }),
  );
}
