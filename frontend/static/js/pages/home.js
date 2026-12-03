// Trang chủ (thiết kế lại 03/12/2026 cho Tổng Giám đốc và phòng CCM): đầu trang → hero "Thước tiến độ" + "Cần chú ý" → bảng các dự án.
// Hero trả lời một câu: chi phí đã đi nhanh hơn kế hoạch chưa (ui/home-hero.js). Bảng dự án giữ nguyên (cột Tình hình gộp sức khoẻ, kỳ, NCR từ 02/12/2026).
// Số liệu lấy từ /dashboard/portfolio và /dashboard/overview; người không có quyền xem báo cáo vẫn thấy bảng (không có cột Tình hình, không có hàng NCR).
import { api } from "../api.js";
import { h, mount } from "../dom.js";
import { link, navigate } from "../router.js";
import { setProject, state } from "../state.js";
import { t } from "../texts.js";
import { attentionPanel, contextText, heroPanel, ncrTotals, tallyLevels } from "../ui/home-hero.js";
import { pageHead } from "../ui/page.js";
import { isFinished, portfolioTable } from "../ui/portfolio.js";
import { totalRow } from "../ui/portfolio-progress.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";

async function loadOverview() {
  try {
    const { projects } = await api.get("/dashboard/overview");
    return new Map(projects.map((p) => [p.project_id, p]));
  } catch (error) {
    return new Map();      // thiếu quyền hoặc lỗi tạm: trang chủ vẫn dùng được
  }
}

/** Chọn dự án rồi mở Thông tin dự án (bảng và slide ở hero dùng chung). */
const openProject = (row) => { setProject(row.project_id); navigate(link("/du-an/thong-tin")); };

/** Bảng dự án có bộ lọc Tất cả / Đang hoạt động / Đã kết thúc (chỉ lọc bảng; hero và biểu đồ vẫn tính mọi dự án). */
function tableSection(data, overview) {
  const FILTERS = [
    ["all", t("home.pf.filterAll"), () => true],
    ["active", t("home.pf.filterActive"), (r) => !isFinished(r)],
    ["done", t("home.pf.filterDone"), isFinished],
  ];
  const body = h("div", {});
  const buttons = {};
  let current = "all";
  function paint() {
    for (const [k, b] of Object.entries(buttons)) { b.setAttribute("aria-pressed", String(k === current)); b.classList.toggle("primary", k === current); }
    const test = FILTERS.find(([k]) => k === current)[2];
    const rows = data.projects.filter(test);
    body.replaceChildren(rows.length || !data.projects.length
      ? portfolioTable({ ...data, projects: rows }, { onOpen: openProject, currentId: state.projectId, overview })
      : emptyState({ title: t("home.pf.filterEmpty"), hint: t("home.pf.filterEmptyHint"), iconName: "folder" }));
  }
  const bar = h("div", { class: "pc-toggle", role: "group", "aria-label": t("home.pf.filterLabel") },
    ...FILTERS.map(([key, text, test]) => {
      const n = data.projects.filter(test).length;
      buttons[key] = h("button", { type: "button", class: "cb-btn sm", "aria-pressed": "false", onclick: () => { current = key; paint(); } }, `${text} (${n})`);
      return buttons[key];
    }));
  paint();
  return h("section", { class: "stack pf-section", "aria-labelledby": "pf-title" },
    h("div", { class: "section-title" }, h("h2", { id: "pf-title" }, t("home.pf.title")), h("p", { class: "muted small" }, t("home.pf.lead"))),
    bar, body);
}

/** Phần dưới đầu trang: tự tải, lỗi thì chỉ phần này báo lỗi (có nút thử lại). `context` là dòng ngữ cảnh ở đầu trang, điền khi có số liệu. */
function body(overview, context) {
  const box = h("div", { class: "stack" });
  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/dashboard/portfolio");
      const total = totalRow(data.projects);
      const rightsHidden = data.projects.length > 0 && data.projects.every((p) => p.cost_note === "NO_RIGHT");
      context.textContent = contextText(data.projects);
      context.hidden = !context.textContent;
      mount(box,
        total ? h("div", { class: "hm" },
          heroPanel(total, { today: data.today, rightsHidden, projects: data.projects, levelNames: data.level_names, onOpen: openProject }),
          attentionPanel({
            inbox: state.inboxCount, inboxHref: link("/viec-cho"),
            ncr: overview.size ? ncrTotals([...overview.values()]) : null,
            tally: tallyLevels(data.projects), levelNames: data.level_names,
          })) : null,
        tableSection(data, overview));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }
  load();
  return box;
}

export async function render() {
  const overview = await loadOverview();
  const head = pageHead(t("home.title"), t("home.titleEm"), t("home.hello", { name: state.user.full_name }));
  const context = h("p", { class: "page-lead hm-context", hidden: true });
  head.append(context);

  return h(
    "section", { class: "stack" },
    head,
    state.projects.length
      ? body(overview, context)
      : emptyState({ title: t("home.noProjects"), hint: t("home.noProjectsHint"), iconName: "folder" }),
  );
}
