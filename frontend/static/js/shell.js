// Khung giao diện chính: thanh trên, menu, thanh dự án + bước B0–B7, chân trang, định tuyến các trang.
import { api } from "./api.js";
import { h, icon, mount } from "./dom.js";
import { link, navigate, startRouter } from "./router.js";
import { notify, restoreProject, setProject, state, subscribe } from "./state.js";
import { t } from "./texts.js";
import { modal } from "./ui/dialogs.js";
import { initDates } from "./ui/datepicker.js";
import { initSelects } from "./ui/select.js";
import { initMotion, initMotionExtras } from "./ui/motion.js";
import { ApiError } from "./api.js";

// Quyền hiển thị menu chỉ để gọn giao diện; máy chủ vẫn kiểm quyền thật ở mọi yêu cầu (R14).
const adminOnly = (loader) => async () => {
  if (!state.isAdmin) throw new ApiError(403, {});
  return loader();
};
const auditAccess = (loader) => async () => {
  if (!state.canViewAudit) throw new ApiError(403, {});
  return loader();
};

const libraryAccess = (loader) => async () => {
  if (!state.canViewLibrary) throw new ApiError(403, {});
  return loader();
};

const qltcAccess = (loader) => async () => {
  if (!state.canViewQltc) throw new ApiError(403, {});
  return loader();
};

const cashflowAccess = (loader) => async () => {
  if (!state.canViewCashflow) throw new ApiError(403, {});
  return loader();
};

const ROUTES = [
  { path: "/trang-chu", load: () => import("./pages/home.js") },
  { path: "/viec-cho", load: () => import("./pages/inbox.js") },
  { path: "/thung-rac", load: () => import("./pages/trash.js") },
  { path: "/thu-vien-mau", load: libraryAccess(() => import("./pages/library.js")) },
  { path: "/hop-dong/ho-so-can-xu-ly", load: () => import("./pages/approvals.js") },
  { path: "/hop-dong/ke-hoach-ky-ket", load: qltcAccess(() => import("./pages/khkk.js")) },
  { path: "/hop-dong/doanh-thu-chi-phi", load: qltcAccess(() => import("./pages/profit-plans.js")) },
  { path: "/hop-dong/doanh-thu-chi-phi/chi-tiet", load: qltcAccess(() => import("./pages/profit-plan-detail.js")) },
  { path: "/hop-dong/ke-hoach-ky-ket/chi-tiet", load: qltcAccess(() => import("./pages/khkk-detail.js")) },
  { path: "/hop-dong/hop-dong", load: qltcAccess(() => import("./pages/subcontracts.js")) },
  { path: "/hop-dong/hop-dong/chi-tiet", load: qltcAccess(() => import("./pages/subcontract-detail.js")) },
  { path: "/hop-dong/thanh-toan", load: qltcAccess(() => import("./pages/payments.js")) },
  { path: "/hop-dong/thanh-toan/chi-tiet", load: qltcAccess(() => import("./pages/payment-detail.js")) },
  { path: "/hop-dong/bao-cao", load: qltcAccess(() => import("./pages/contract-report.js")) },
  { path: "/hop-dong/quyet-toan", load: qltcAccess(() => import("./pages/settlements.js")) },
  { path: "/hop-dong/quyet-toan/chi-tiet", load: qltcAccess(() => import("./pages/settlement-detail.js")) },
  { path: "/hop-dong/doi-tac", load: qltcAccess(() => import("./pages/qltc-partners.js")) },
  { path: "/hop-dong/danh-muc-cong-viec", load: qltcAccess(() => import("./pages/work-catalog.js")) },
  { path: "/hop-dong/dinh-muc", load: qltcAccess(() => import("./pages/norms.js")) },
  { path: "/hop-dong/danh-muc", load: qltcAccess(() => import("./pages/qltc-catalog.js")) },
  { path: "/hop-dong/quy-trinh-duyet", load: qltcAccess(() => import("./pages/approval-processes.js")) },
  { path: "/quan-tri/nguoi-dung", load: adminOnly(() => import("./pages/users.js")) },
  { path: "/quan-tri/yeu-cau-dang-ky", load: adminOnly(() => import("./pages/registrations.js")) },
  { path: "/quan-tri/phong-ban", load: adminOnly(() => import("./pages/departments.js")) },
  { path: "/quan-tri/nhat-ky", load: auditAccess(() => import("./pages/audit.js")) },
  { path: "/du-an", load: () => import("./pages/projects.js") },
  { path: "/du-an/thong-tin", load: () => import("./pages/project-info.js") },
  { path: "/du-an/ma-chi-phi", load: () => import("./pages/cost-codes.js") },
  { path: "/du-an/anh-xa-ma", load: () => import("./pages/code-mappings.js") },
  { path: "/du-an/dong-tien", load: cashflowAccess(() => import("./pages/cashflow.js")) },
  { path: "/du-an/b0", load: () => import("./pages/b0.js") },
  { path: "/du-an/b1", load: () => import("./pages/b1.js") },
  { path: "/du-an/b2", load: () => import("./pages/b2.js") },
  { path: "/du-an/b3", load: () => import("./pages/b3.js") },
  { path: "/du-an/b4", load: () => import("./pages/b4.js") },
  { path: "/du-an/b5", load: () => import("./pages/b5.js") },
  { path: "/du-an/b6", load: () => import("./pages/b6.js") },
  { path: "/du-an/b7", load: () => import("./pages/b7.js") },
  { path: "/du-an/ncr", load: () => import("./pages/ncr.js") },
];

const $ = (id) => document.getElementById(id);

function redirectToLogin() {
  const here = window.location.pathname + window.location.search;
  const next = here !== "/" ? `?next=${encodeURIComponent(here)}` : "";
  window.location.replace(`/login.html${next}`);
}

async function logout() {
  try { await api.post("/auth/logout"); } catch { /* phiên đã hết thì cũng coi như xong */ }
  window.location.replace("/login.html");
}

// ---------- thanh trên + menu ----------

function closeOnOutside(button, panel) {
  const handler = (e) => {
    if (panel.hidden) return;
    if (!panel.contains(e.target) && !button.contains(e.target)) { panel.hidden = true; button.setAttribute("aria-expanded", "false"); }
  };
  document.addEventListener("pointerdown", handler, true);
  panel.addEventListener("keydown", (e) => { if (e.key === "Escape") { panel.hidden = true; button.setAttribute("aria-expanded", "false"); button.focus(); } });
}

function setNavOpen(open) {
  document.body.classList.toggle("nav-open", open);
  document.getElementById("menu-toggle")?.setAttribute("aria-expanded", String(open));
}

/** Thanh trên gọn: nút mở menu (điện thoại), ô chọn dự án, nút đổi giao diện, tài khoản. */
function renderTopbar() {
  const menu = h("div", { class: "account-menu", hidden: true },
    h("div", { class: "who" }, h("strong", {}, state.user.full_name), h("span", { class: "small muted" }, state.user.email)),
    h("a", { href: "/change-password.html" }, t("account.changePassword")),
    h("button", { type: "button", onclick: logout }, t("account.logout")));
  const button = h("button", { type: "button", class: "account-btn", "aria-expanded": "false", "aria-haspopup": "true" }, icon("lock", 15), h("span", { class: "account-name" }, state.user.full_name), icon("chevron", 14));
  button.addEventListener("click", () => { menu.hidden = !menu.hidden; button.setAttribute("aria-expanded", String(!menu.hidden)); if (!menu.hidden) menu.querySelector("a")?.focus(); });
  closeOnOutside(button, menu);
  const toggleBtn = h("button", { type: "button", class: "menu-toggle", id: "menu-toggle", "aria-label": t("nav.menu"), "aria-controls": "nav", "aria-expanded": "false" }, icon("menu", 20));
  toggleBtn.addEventListener("click", () => setNavOpen(!document.body.classList.contains("nav-open")));
  // Đổ bóng thanh trên khi trang đã cuộn xuống
  window.addEventListener("scroll", () => document.querySelector(".topbar")?.classList.toggle("is-scrolled", window.scrollY > 4), { passive: true });
  mount($("topbar"), h("div", { class: "topbar" }, h("div", { class: "topbar-inner" },
    toggleBtn,
    h("div", { class: "project-pick", id: "projectbar" }),
    h("div", { class: "topbar-right" }, window.ccmTheme ? window.ccmTheme.makeButton() : null, h("div", { class: "account" }, button, menu)))));
}

function navLinks() {
  const items = [
    { path: "/trang-chu", label: t("nav.home"), ic: "home" },
    { path: "/du-an", label: t("nav.projects"), ic: "folder" },
    { path: "/viec-cho", label: t("nav.inbox"), ic: "inbox", count: true },
    state.canViewLibrary ? { path: "/thu-vien-mau", label: t("nav.library"), ic: "library" } : null,
  ].filter(Boolean);
  const trash = { path: "/thung-rac", label: t("nav.trash"), ic: "trash" };   // ghim ở chân thanh bên (28/11/2026 gọn lại)
  // Các bước nghiệp vụ B0–B7 nằm thành một đường ray riêng ở thanh bên (27/11/2026); B6 dùng chung dữ liệu với B2.
  const flow = { B0: "/du-an/b0", B1: "/du-an/b1", B2: "/du-an/b2", B3: "/du-an/b3", B4: "/du-an/b4", B5: "/du-an/b5", B6: "/du-an/b6", B7: "/du-an/b7" };
  // Tách quy trình khỏi chức năng (27/11/2026): nhóm "Dự án" (thẻ dự án + thông tin), nhóm "Thiết lập" (dữ liệu nền
  // làm trước B1: mã chi phí, ánh xạ mã). NCR thuộc B4 nên là mục con của B4 trong đường ray, không đứng ở nhóm nào khác.
  // Thông tin dự án: bấm vào thẻ dự án ở đầu đường ray (không còn là mục riêng).
  const setup = [
    { path: "/du-an/ma-chi-phi", label: t("nav.costCodes") },
    { path: "/du-an/anh-xa-ma", label: t("nav.codeMappings") },
  ];
  const contracts = [
    { path: "/hop-dong/ho-so-can-xu-ly", label: t("nav.approvals") },
    state.canViewQltc ? { path: "/hop-dong/ke-hoach-ky-ket", label: t("nav.khkk") } : null,
    state.canViewQltc ? { path: "/hop-dong/doanh-thu-chi-phi", label: t("nav.profitPlans") } : null,
    state.canViewQltc ? { path: "/hop-dong/hop-dong", label: t("nav.subcontracts") } : null,
    state.canViewQltc ? { path: "/hop-dong/thanh-toan", label: t("nav.payments") } : null,
    state.canViewQltc ? { path: "/hop-dong/quyet-toan", label: t("nav.settlements") } : null,
    state.canViewQltc && state.canViewReport ? { path: "/hop-dong/bao-cao", label: t("nav.contractReport") } : null,
  ].filter(Boolean);
  // Danh mục dùng chung của mô-đun hợp đồng: ít dùng hơn nên nằm dưới nhãn phụ trong cùng nhóm.
  const contractSetup = [
    state.canViewQltc ? { path: "/hop-dong/doi-tac", label: t("nav.partners") } : null,
    state.canViewQltc ? { path: "/hop-dong/danh-muc-cong-viec", label: t("nav.workCatalog") } : null,
    state.canViewQltc ? { path: "/hop-dong/dinh-muc", label: t("nav.norms") } : null,
    state.canViewQltc ? { path: "/hop-dong/danh-muc", label: t("nav.qltcCatalog") } : null,
    state.canViewQltc ? { path: "/hop-dong/quy-trinh-duyet", label: t("nav.approvalProcesses") } : null,
  ].filter(Boolean);
  const subs = { B4: { path: "/du-an/ncr", label: t("nav.ncr") } };
  const admin = [
    state.isAdmin ? { path: "/quan-tri/nguoi-dung", label: t("nav.users"), ic: "users" } : null,
    state.isAdmin ? { path: "/quan-tri/yeu-cau-dang-ky", label: t("nav.registrations"), ic: "inbox" } : null,
    state.isAdmin ? { path: "/quan-tri/phong-ban", label: t("nav.departments"), ic: "folder" } : null,
    state.canViewAudit ? { path: "/quan-tri/nhat-ky", label: t("nav.audit"), ic: "clock" } : null,
  ].filter(Boolean);
  return { items, trash, flow, setup, contracts, contractSetup, subs, admin };
}

// ---------- nhóm gập được ở thanh bên (28/11/2026) ----------
// Trục chính (việc chung, dự án + đường ray B0–B7) luôn mở; nhóm phụ gập lại, nhớ lựa chọn của người dùng,
// và tự bung ra khi trang đang mở nằm trong nhóm.
const GROUPS_KEY = "ccm.navgroups";
function readGroups() { try { return JSON.parse(localStorage.getItem(GROUPS_KEY)) || {}; } catch { return {}; } }
function saveGroup(id, open) {
  try { localStorage.setItem(GROUPS_KEY, JSON.stringify({ ...readGroups(), [id]: open })); } catch { /* trình duyệt chặn lưu thì thôi */ }
}

function sideGroup(id, title, ...children) {
  const summary = h("summary", { class: "side-summary" }, h("span", { class: "side-label" }, title), icon("chevron", 14));
  // Lưu sau khi trình duyệt đã đổi trạng thái; chỉ lưu khi người dùng bấm, không lưu lần tự bung theo trang đang mở.
  summary.addEventListener("click", () => setTimeout(() => saveGroup(id, summary.parentElement.open), 0));
  const group = h("details", { class: "side-group", dataset: { group: id } }, summary, h("div", { class: "side-group-body" }, ...children));
  group.open = readGroups()[id] === true;
  return group;
}

/** Một mục ở thanh bên: biểu tượng (nếu có), nhãn, số đếm (nếu có). */
function sideLink(i, countBadge) {
  return h("a", { class: "side-link", href: link(i.path), dataset: { path: i.path } },
    i.ic ? icon(i.ic, 18) : null, h("span", { class: "side-label" }, i.label), i.count ? countBadge : null);
}

function sideSection(title, ...children) {
  return h("section", { class: "side-sec" }, h("h2", { class: "side-title" }, title), ...children);
}

/**
 * Các bước B0–B7 của đường ray (27/11/2026). Ai cũng thấy đủ; bước mà vai trò của người này ở dự án đang chọn
 * chỉ được xem thì mờ nhẹ, kèm chữ "Chỉ xem" nhưng vẫn bấm vào được. Quyền lấy từ `step_access` của dự án (backend).
 * Chưa chọn dự án hoặc dự án không có dữ liệu quyền thì mọi bước hiện như nhau.
 */
function flowSteps(flow, subs = {}) {
  const access = state.projects.find((p) => p.id === state.projectId)?.step_access || {};
  return t("project.steps").map((s) => {
    const path = flow[s.code];
    const viewOnly = !!path && access[s.code] === "view";
    const body = [h("span", { class: "flow-code" }, s.code), h("span", { class: "side-label" }, s.name),
      s.soon ? h("span", { class: "soon" }, t("project.soon")) : null,
      viewOnly ? h("span", { class: "flow-note" }, t("project.viewOnly")) : null];
    const sub = subs[s.code];   // mục con của bước (NCR dưới B4)
    return path
      ? h("li", { class: `flow-item${viewOnly ? " is-view" : ""}` }, h("a", { class: "side-link", href: link(path), dataset: { path } }, ...body),
          sub ? h("a", { class: "side-link flow-sub", href: link(sub.path), dataset: { path: sub.path } }, h("span", { class: "side-label" }, sub.label)) : null)
      : h("li", { class: `flow-item is-off${s.soon ? " is-soon" : ""}`, "aria-label": `${s.code} ${s.name}: ${s.soon ? t("project.soon") : t("project.locked")}` }, h("span", { class: "side-link" }, ...body));
  });
}

/** Vẽ lại đường ray khi đổi dự án hoặc danh sách dự án (quyền khác nhau theo dự án), giữ dấu "đang mở". */
function paintFlow() {
  const ol = $("flow");
  if (!ol) return;
  const { flow, subs } = navLinks();
  mount(ol, flowSteps(flow, subs));
  markActive(window.location.pathname);
}

/** Thanh bên: logo, mục chung, đường ray quy trình B0–B7, mục của dự án đang chọn, quản trị. */
function renderNavbar() {
  const { items, trash, flow, setup, contracts, contractSetup, subs, admin } = navLinks();
  const countBadge = h("span", { class: "nav-count", hidden: true });

  const nav = h("nav", { class: "side-nav", id: "nav", "aria-label": t("app.short") },
    h("div", { class: "side-sec" }, ...items.map((i) => sideLink(i, countBadge))),
    sideSection(t("nav.currentProject"),
      h("a", { id: "side-project", class: "side-project", href: link("/du-an/thong-tin"), dataset: { path: "/du-an/thong-tin" }, title: t("nav.projectInfo") }),
      h("ol", { class: "flow", id: "flow" }, ...flowSteps(flow, subs)),
      state.canViewCashflow ? sideLink({ path: "/du-an/dong-tien", label: t("nav.cashflow"), ic: "grid" }) : null),   // ngoài đường ray: không phải bước của vòng lặp (spec 023)
    h("div", { class: "side-groups" },
      sideGroup("setup", t("nav.setup"), ...setup.map((i) => sideLink(i))),
      sideGroup("contracts", t("nav.contracts"),
        ...contracts.map((i) => sideLink(i)),
        contractSetup.length ? h("p", { class: "side-sub" }, t("nav.contractSetup")) : null,
        ...contractSetup.map((i) => sideLink(i))),
      admin.length ? sideGroup("admin", t("nav.admin"), ...admin.map((i) => sideLink(i))) : null));
  nav.addEventListener("click", (e) => { if (e.target.closest("a")) setNavOpen(false); });

  const scrim = h("div", { class: "scrim", onclick: () => setNavOpen(false) });
  mount($("navbar"), h("div", { class: "sidebar" },
    h("a", { class: "logo-link", href: link("/trang-chu"), "aria-label": t("app.name") },
      h("img", { class: "logo", src: "/static/img/logo-white.png", alt: "AZB – Build Trust on Discipline" }),
      h("span", { class: "app-name" }, h("strong", {}, t("app.short")), h("span", {}, t("app.tagline")))),
    nav,
    h("div", { class: "side-foot" }, sideLink(trash))), scrim);

  const paintCount = () => {
    countBadge.hidden = !state.inboxCount;
    countBadge.textContent = String(state.inboxCount);
    countBadge.setAttribute("aria-label", `${state.inboxCount} ${t("nav.inbox")}`);
  };
  document.addEventListener("ccm:inbox-count", paintCount);
  paintCount();
}

function markActive(path) {
  document.querySelectorAll("#navbar a[data-path]").forEach((a) => {
    if (a.dataset.path === path) {
      a.setAttribute("aria-current", "page");
      const group = a.closest("details.side-group");
      if (group) { group.open = true; a.scrollIntoView({ block: "nearest" }); }   // trang đang mở nằm trong nhóm gập thì bung nhóm ra và cuộn tới
    } else a.removeAttribute("aria-current");
  });
}

// ---------- ô chọn dự án (thanh trên) và thẻ dự án (thanh bên) ----------

function renderProjectbar() {
  const select = h("select", { "aria-label": t("project.pick"), "data-search": "" },
    ...(state.projects.length ? state.projects.map((p) => h("option", { value: String(p.id) }, `${p.code} – ${p.name}`)) : [h("option", { value: "" }, t("project.none"))]));
  select.value = state.projectId == null ? "" : String(state.projectId);
  select.disabled = !state.projects.length;
  select.addEventListener("change", () => {
    const id = Number(select.value) || null;
    if (id) navigate("/du-an/thong-tin");   // chọn dự án là mở luôn Thông tin dự án (lão đại dặn 01/12/2026)
    setProject(id);
  });
  mount($("projectbar"), h("span", { class: "label" }, `${t("project.label")}:`), select);

  // Thẻ dự án đang chọn trên đầu đường ray quy trình.
  const current = state.projects.find((p) => p.id === state.projectId);
  const card = $("side-project");
  if (card) mount(card, current
    ? [h("strong", { class: "proj-code-line" }, current.code), h("span", { class: "proj-name-line" }, current.name)]
    : h("span", { class: "proj-name-line" }, t("project.none")));
  card?.setAttribute("aria-label", current ? `${t("nav.projectInfo")}: ${current.code} ${current.name}` : t("nav.projectInfo"));
  paintFlow();
}

function renderFooter() {
  mount($("footer"), h("footer", { class: "footer" }, h("div", { class: "footer-inner" },
    h("span", {}, t("app.footer")), h("span", { class: "dim" }, t("app.name")))));
}

// ---------- khởi động ----------

export async function boot() {
  initSelects();
  initDates();
  // Liên kết "bỏ qua, đến nội dung chính" cho người dùng bàn phím (chỉ hiện khi được Tab tới).
  document.body.prepend(h("a", { class: "skip", href: "#", onclick: (e) => { e.preventDefault(); $("view").focus(); } }, t("common.skipToContent")));
  let me;
  try {
    me = await api.get("/auth/me", {}, { expect401: true });
  } catch (error) {
    if (error.status === 401) { redirectToLogin(); return; }
    mount($("view"), h("div", { class: "cb-state error", role: "alert" }, h("p", { class: "title" }, error.message), h("button", { class: "cb-btn", onclick: () => window.location.reload() }, t("common.retry"))));
    return;
  }
  if (me.user.must_change_password) { window.location.replace("/change-password.html"); return; }
  state.user = me.user;
  state.csrf = me.csrf_token;
  state.isAdmin = me.is_admin;
  state.canViewAudit = me.can_view_audit;
  state.canEditCatalog = !!me.can_edit_catalog;
  state.canViewLibrary = !!me.can_view_library;
  state.canEditLibrary = !!me.can_edit_library;
  state.canViewQltc = !!me.can_view_qltc;
  state.canViewReport = !!me.can_view_report;
  state.canViewCashflow = !!me.can_view_cashflow;
  state.canEditQltc = !!me.can_edit_qltc;
  state.canConfigApproval = !!me.can_config_approval;
  try { state.projects = (await api.get("/projects", { page_size: 200 })).items; } catch { state.projects = []; }
  restoreProject();
  // Địa chỉ có ?project=ID (ví dụ bấm từ việc chờ tôi) thì mở thẳng dự án đó nếu người này thấy được.
  const wantedProject = Number(new URLSearchParams(window.location.search).get("project")) || null;
  if (wantedProject && state.projects.some((p) => p.id === wantedProject)) setProject(wantedProject);
  try { state.inboxCount = (await api.get("/inbox/count")).count; } catch { state.inboxCount = 0; }

  renderTopbar();
  renderNavbar();
  renderProjectbar();   // sau thanh trên và thanh bên vì ghi vào cả hai
  renderFooter();

  let expiredShown = false;
  window.addEventListener("ccm:session-expired", async () => {
    if (expiredShown) return;
    expiredShown = true;
    await modal({ title: t("session.expiredTitle"), message: t("session.expiredMsg"), okText: t("session.relogin"), hideCancel: true });
    redirectToLogin();
  });

  initMotion($("view"));
  initMotionExtras($("navbar"), $("view"));   // hiệu ứng kiểu cuongmeai.com: vệt sáng thẻ số liệu, khối hiện dần khi cuộn
  let lastProject = state.projectId;
  const router = startRouter($("view"), ROUTES, {
    onRoute: ({ path, query }) => {
      markActive(path);
      // Địa chỉ có ?project=ID (ví dụ từ việc chờ tôi) thì chuyển sang dự án đó nếu người này thấy được.
      const wanted = Number(query?.project) || null;
      if (wanted && wanted !== state.projectId && state.projects.some((p) => p.id === wanted)) setProject(wanted);
    },
  });
  // Trang tạo hoặc sửa dự án báo "danh sách dự án đã đổi": đọc lại và vẽ lại thanh dự án.
  window.addEventListener("ccm:projects-changed", async () => {
    try { state.projects = (await api.get("/projects", { page_size: 200 })).items; } catch { return; }
    if (!state.projects.some((p) => p.id === state.projectId)) restoreProject();
    renderProjectbar();
    notify();
  });
  subscribe(() => {
    if (state.projectId !== lastProject) { lastProject = state.projectId; renderProjectbar(); router.reload(); }   // vẽ lại để ô chọn dự án khớp dự án mới (đổi từ danh sách hay từ ?project=)
  });
  if (window.location.pathname === "/") navigate("/trang-chu", { replace: true });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") setNavOpen(false); });
}
