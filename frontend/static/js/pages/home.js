// Trang chủ dạng bảng điều khiển: dải số liệu nhanh trong khối đầu trang, thẻ từng dự án (sức khoẻ, NCR, báo cáo mới nhất).
// Số liệu tổng hợp lấy từ /dashboard/overview; người không có quyền xem vẫn thấy thẻ dự án (không có số liệu).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { link, navigate } from "../router.js";
import { setProject, state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { countUp, spotlight, stagger } from "../ui/motion.js";
import { pageHead } from "../ui/page.js";
import { portfolioTable } from "../ui/portfolio.js";
import { progressPanel, totalRow } from "../ui/portfolio-progress.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";

async function loadOverview() {
  try {
    const { projects } = await api.get("/dashboard/overview");
    return new Map(projects.map((p) => [p.project_id, p]));
  } catch (error) {
    return new Map();      // thiếu quyền hoặc lỗi tạm: trang chủ vẫn dùng được
  }
}

/** Khối bảng tổng: tự tải, lỗi thì chỉ khối này báo lỗi (có nút thử lại), phần còn lại của trang chủ vẫn dùng được. */
function portfolioSection() {
  const box = h("div");
  const openProject = (row) => { setProject(row.project_id); navigate(link("/du-an/thong-tin")); };
  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/dashboard/portfolio");
      mount(box, portfolioTable(data, { onOpen: openProject, currentId: state.projectId }), progressPanel({ ...data, projects: totalRow(data.projects) ? [totalRow(data.projects)] : [] }, { lead: t("home.pf.totalLead"), gantt: false }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }
  load();
  return h("section", { class: "stack pf-section", "aria-labelledby": "pf-title" },
    h("div", { class: "section-title" }, h("h2", { id: "pf-title" }, t("home.pf.title")), h("p", { class: "muted small" }, t("home.pf.lead"))),
    box);
}

function statTile({ iconName, label, value, tone = "", href = null }) {
  const num = h("span", { class: "tile-num" }, "0");
  countUp(num, value);
  const body = [h("span", { class: "tile-ic" }, icon(iconName, 18)), num, h("span", { class: "tile-label" }, label)];
  return href
    ? h("a", { class: `tile ${tone}`, href }, ...body)
    : h("div", { class: `tile ${tone}` }, ...body);
}

/** Dải ba màu Ổn / Chú ý / Vượt theo tỷ lệ; kèm chữ để người mù màu vẫn đọc được. */
function healthBar(counts) {
  const total = counts.ON + counts.CHU_Y + counts.VUOT;
  if (!total) return h("p", { class: "proj-none small" }, t("home.noReport"));
  const seg = (kind, n) => {
    const el = h("span", { class: `seg ${kind}` });
    el.style.setProperty("--w", `${(n / total) * 100}%`);
    return el;
  };
  return h(
    "div", { class: "proj-health" },
    h("div", { class: "bar", role: "img", "aria-label": `${t("home.levels")}: ${counts.ON} / ${counts.CHU_Y} / ${counts.VUOT}` },
      seg("ok", counts.ON), seg("warn", counts.CHU_Y), seg("bad", counts.VUOT)),
    h("p", { class: "proj-legend small" },
      h("span", { class: "dot ok" }), `${counts.ON} `, h("span", { class: "dot warn" }), `${counts.CHU_Y} `, h("span", { class: "dot bad" }), `${counts.VUOT}`),
  );
}

function projectCard(p, info) {
  const current = p.id === state.projectId;
  return h(
    "button", {
      type: "button", class: `proj-card${current ? " is-current" : ""}`,
      "aria-label": `${t("home.open")}: ${p.code} ${p.name}`,
      // Chọn xong thì sang Thông tin dự án (giống thẻ dự án ở thanh bên); ở lại Trang chủ thì người dùng thấy gần như không đổi gì.
      onclick: () => { setProject(p.id); navigate(link("/du-an/thong-tin")); },
    },
    h("span", { class: "proj-top" }, h("span", { class: "proj-code mono" }, p.code), current ? badge("ok", t("home.current")) : null),
    h("span", { class: "proj-name" }, p.name),
    info ? healthBar(info.counts) : h("span", { class: "proj-none small" }, t("home.noOverview")),
    h("span", { class: "proj-foot small" },
      h("span", {}, info ? (info.last_period ? `${t("b3.period")} ${info.last_period}` : t("home.noReport")) : ""),
      info && info.open_ncr ? h("span", { class: info.overdue_ncr ? "proj-ncr late" : "proj-ncr" }, `${t("home.openNcr")}: ${info.open_ncr}`) : null),
  );
}

export async function render() {
  const overview = await loadOverview();
  const rows = [...overview.values()];
  const openNcr = rows.reduce((s, p) => s + p.open_ncr, 0);
  const overdue = rows.reduce((s, p) => s + p.overdue_ncr, 0);

  const head = pageHead(t("home.title"), t("home.titleEm"), t("home.hello", { name: state.user.full_name }));
  head.append(h(
    "div", { class: "tiles" },
    statTile({ iconName: "folder", label: t("home.statProjects"), value: state.projects.length }),
    statTile({ iconName: "inbox", label: t("home.statInbox"), value: state.inboxCount, tone: state.inboxCount ? "hot" : "", href: link("/viec-cho") }),
    overview.size ? statTile({ iconName: "info", label: t("home.openNcr"), value: openNcr }) : null,
    overview.size ? statTile({ iconName: "alert", label: t("home.statOverdue"), value: overdue, tone: overdue ? "late" : "" }) : null,
  ));

  const grid = h("div", { class: "proj-grid" }, state.projects.map((p) => projectCard(p, overview.get(p.id))));
  stagger(grid, ".proj-card");
  spotlight(grid, ".proj-card");

  return h(
    "section", { class: "stack" },
    head,
    state.projects.length ? portfolioSection() : null,
    h("div", { class: "section-title" }, h("h2", {}, t("home.projectsTitle")), h("p", { class: "muted small", hidden: !state.projects.length }, t("home.leadProjects"))),
    state.projects.length ? grid : emptyState({ title: t("home.noProjects"), hint: t("home.noProjectsHint"), iconName: "folder" }),
  );
}
