// Trang chủ: lời chào và danh sách dự án người dùng được thấy. Bảng tổng hợp cảnh báo sẽ bổ sung ở spec 007.
import { h } from "../dom.js";
import { setProject, state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { pageHead } from "../ui/page.js";
import { dataTable } from "../ui/table.js";

export async function render() {
  const name = state.user.full_name;
  return h(
    "section", { class: "stack" },
    pageHead(t("home.title"), t("home.titleEm"), t("home.hello", { name })),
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
