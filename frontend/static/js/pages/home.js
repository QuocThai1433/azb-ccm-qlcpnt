// Trang chủ (gọn lại 02/12/2026): dải việc cần chú ý ở đầu trang → bảng các dự án (kèm tình hình báo cáo và NCR) → tiến độ gộp.
// Lưới thẻ dự án cũ đã bỏ vì trùng hệt bảng (cùng danh sách, cùng mở Thông tin dự án); sức khoẻ, kỳ, NCR của thẻ chuyển thành cột "Tình hình".
// Số liệu tổng hợp lấy từ /dashboard/overview; người không có quyền xem báo cáo vẫn thấy bảng (không có cột Tình hình).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { link, navigate } from "../router.js";
import { setProject, state } from "../state.js";
import { t } from "../texts.js";
import { countUp } from "../ui/motion.js";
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
function portfolioSection(overview) {
  const box = h("div", { class: "stack" });
  const openProject = (row) => { setProject(row.project_id); navigate(link("/du-an/thong-tin")); };
  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/dashboard/portfolio");
      const total = totalRow(data.projects);
      mount(box,
        portfolioTable(data, { onOpen: openProject, currentId: state.projectId, overview }),
        progressPanel({ ...data, projects: total ? [total] : [] }, { lead: t("home.pf.totalLead"), gantt: false, compact: true }));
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

export async function render() {
  const overview = await loadOverview();
  const rows = [...overview.values()];
  const openNcr = rows.reduce((s, p) => s + p.open_ncr, 0);
  const overdue = rows.reduce((s, p) => s + p.overdue_ncr, 0);

  // Chỉ còn hai ô là việc cần chú ý: việc chờ tôi và NCR (quá hạn gộp vào cùng ô, đỏ khi có). Số dự án đã thấy ngay ở bảng nên bỏ ô đếm.
  const head = pageHead(t("home.title"), t("home.titleEm"), t("home.hello", { name: state.user.full_name }));
  head.append(h(
    "div", { class: "tiles" },
    statTile({ iconName: "inbox", label: t("home.statInbox"), value: state.inboxCount, tone: state.inboxCount ? "hot" : "", href: link("/viec-cho") }),
    overview.size ? statTile({ iconName: overdue ? "alert" : "info", label: overdue ? t("home.statNcrLate", { n: overdue }) : t("home.openNcr"), value: openNcr, tone: overdue ? "late" : "" }) : null,
  ));

  return h(
    "section", { class: "stack" },
    head,
    state.projects.length
      ? portfolioSection(overview)
      : emptyState({ title: t("home.noProjects"), hint: t("home.noProjectsHint"), iconName: "folder" }),
  );
}
