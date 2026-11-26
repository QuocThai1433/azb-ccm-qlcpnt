// Khung giao diện chính: thanh trên, menu, thanh dự án + bước B0–B7, chân trang, định tuyến các trang.
import { api } from "./api.js";
import { h, icon, mount } from "./dom.js";
import { link, navigate, startRouter } from "./router.js";
import { restoreProject, setProject, state, subscribe } from "./state.js";
import { t } from "./texts.js";
import { modal } from "./ui/dialogs.js";
import { initDates } from "./ui/datepicker.js";
import { initSelects } from "./ui/select.js";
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

const ROUTES = [
  { path: "/trang-chu", load: () => import("./pages/home.js") },
  { path: "/viec-cho", load: () => import("./pages/inbox.js") },
  { path: "/thung-rac", load: () => import("./pages/trash.js") },
  { path: "/quan-tri/nguoi-dung", load: adminOnly(() => import("./pages/users.js")) },
  { path: "/quan-tri/yeu-cau-dang-ky", load: adminOnly(() => import("./pages/registrations.js")) },
  { path: "/quan-tri/phong-ban", load: adminOnly(() => import("./pages/departments.js")) },
  { path: "/quan-tri/nhat-ky", load: auditAccess(() => import("./pages/audit.js")) },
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

function renderTopbar() {
  const menu = h("div", { class: "account-menu", hidden: true },
    h("div", { class: "who" }, h("strong", {}, state.user.full_name), h("span", { class: "small muted" }, state.user.email)),
    h("a", { href: "/change-password.html" }, t("account.changePassword")),
    h("button", { type: "button", onclick: logout }, t("account.logout")));
  const button = h("button", { type: "button", class: "account-btn", "aria-expanded": "false", "aria-haspopup": "true" }, icon("lock", 15), state.user.full_name, icon("chevron", 14));
  button.addEventListener("click", () => { menu.hidden = !menu.hidden; button.setAttribute("aria-expanded", String(!menu.hidden)); if (!menu.hidden) menu.querySelector("a")?.focus(); });
  closeOnOutside(button, menu);
  mount($("topbar"), h("div", { class: "topbar" }, h("div", { class: "topbar-inner" },
    h("span", { class: "topbar-brand" }, t("app.company")),
    h("div", { class: "account" }, button, menu))));
}

function navLinks() {
  const items = [
    { path: "/trang-chu", label: t("nav.home") },
    { path: "/viec-cho", label: t("nav.inbox"), count: true },
    { path: "/thung-rac", label: t("nav.trash") },
  ];
  const admin = [
    state.isAdmin ? { path: "/quan-tri/nguoi-dung", label: t("nav.users") } : null,
    state.isAdmin ? { path: "/quan-tri/yeu-cau-dang-ky", label: t("nav.registrations") } : null,
    state.isAdmin ? { path: "/quan-tri/phong-ban", label: t("nav.departments") } : null,
    state.canViewAudit ? { path: "/quan-tri/nhat-ky", label: t("nav.audit") } : null,
  ].filter(Boolean);
  return { items, admin };
}

function renderNavbar() {
  const { items, admin } = navLinks();
  const countBadge = h("span", { class: "nav-count", hidden: true });
  const links = items.map((i) => h("a", { class: "nav-link", href: link(i.path), dataset: { path: i.path } }, i.label, i.count ? countBadge : null));

  let group = null;
  if (admin.length) {
    const sub = h("div", { class: "nav-sub", hidden: true }, ...admin.map((i) => h("a", { href: link(i.path), dataset: { path: i.path } }, i.label)));
    const toggle = h("button", { type: "button", class: "nav-link", "aria-expanded": "false", "aria-haspopup": "true" }, t("nav.admin"), icon("chevron", 14));
    toggle.addEventListener("click", () => { sub.hidden = !sub.hidden; toggle.setAttribute("aria-expanded", String(!sub.hidden)); });
    sub.addEventListener("click", () => { sub.hidden = true; toggle.setAttribute("aria-expanded", "false"); $("nav").classList.remove("is-open"); });
    closeOnOutside(toggle, sub);
    group = h("div", { class: "nav-group" }, toggle, sub);
  }

  const nav = h("nav", { class: "nav", id: "nav", "aria-label": t("app.short") }, ...links, group);
  const toggleBtn = h("button", { type: "button", class: "menu-toggle", "aria-label": t("nav.menu"), "aria-controls": "nav", "aria-expanded": "false" }, "☰");
  toggleBtn.addEventListener("click", () => { const open = nav.classList.toggle("is-open"); toggleBtn.setAttribute("aria-expanded", String(open)); });
  nav.addEventListener("click", (e) => { if (e.target.closest("a")) nav.classList.remove("is-open"); });

  mount($("navbar"), h("div", { class: "navbar" }, h("div", { class: "navbar-inner" },
    h("a", { class: "logo-link", href: link("/trang-chu"), "aria-label": t("app.name") },
      h("img", { class: "logo", src: "/static/img/logo.png", alt: "AZB – Build Trust on Discipline" })),
    toggleBtn, nav)));

  const paintCount = () => {
    countBadge.hidden = !state.inboxCount;
    countBadge.textContent = String(state.inboxCount);
    countBadge.setAttribute("aria-label", `${state.inboxCount} ${t("nav.inbox")}`);
  };
  document.addEventListener("ccm:inbox-count", paintCount);
  paintCount();
}

function markActive(path) {
  document.querySelectorAll("#nav a[data-path], .nav-sub a[data-path]").forEach((a) => {
    if (a.dataset.path === path) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  const group = document.querySelector(".nav-group > .nav-link");
  group?.classList.toggle("is-active", !!document.querySelector(".nav-sub a[aria-current='page']"));
}

// ---------- thanh dự án + bước B0–B7 ----------

function renderProjectbar() {
  const select = h("select", { "aria-label": t("project.pick"), "data-search": state.projects.length > 8 ? "" : null },
    ...(state.projects.length ? state.projects.map((p) => h("option", { value: String(p.id) }, `${p.code} – ${p.name}`)) : [h("option", { value: "" }, t("project.none"))]));
  select.value = state.projectId == null ? "" : String(state.projectId);
  select.disabled = !state.projects.length;
  select.addEventListener("change", () => setProject(Number(select.value) || null));

  // Trạng thái từng bước do các tính năng sau cấp (spec 002 trở đi). Hiện chưa có dự án nào có tiến trình, nên các bước chưa mở đều xám.
  const steps = t("project.steps").map((s) => h(
    "li", { class: `step${s.soon ? " is-soon" : " is-locked"}`, "aria-label": `${s.code} ${s.name}: ${s.soon ? t("project.soon") : t("project.locked")}` },
    h("span", { class: "code" }, s.code),
    h("span", { class: "name" }, s.name),
    s.soon ? h("span", { class: "soon" }, t("project.soon")) : null,
  ));
  mount($("projectbar"), h("div", { class: "projectbar" }, h("div", { class: "projectbar-inner" },
    h("div", { class: "project-pick" }, h("span", { class: "label" }, `${t("project.label")}:`), select),
    // tabindex=0: vùng cuộn ngang phải focus được thì người dùng bàn phím mới cuộn tới các bước cuối (WCAG 2.1.1)
    h("ol", { class: "stepper", tabindex: "0", "aria-label": t("project.stepsLabel") }, ...steps))));
}

function renderFooter() {
  mount($("footer"), h("div", {}, h("div", { class: "footer-line" }),
    h("footer", { class: "footer" }, h("div", { class: "footer-inner" },
      h("span", {}, t("app.footer")), h("span", { class: "dim" }, t("app.name"))))));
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
  try { state.projects = (await api.get("/projects", { page_size: 200 })).items; } catch { state.projects = []; }
  restoreProject();
  try { state.inboxCount = (await api.get("/inbox/count")).count; } catch { state.inboxCount = 0; }

  renderTopbar();
  renderNavbar();
  renderProjectbar();
  renderFooter();

  let expiredShown = false;
  window.addEventListener("ccm:session-expired", async () => {
    if (expiredShown) return;
    expiredShown = true;
    await modal({ title: t("session.expiredTitle"), message: t("session.expiredMsg"), okText: t("session.relogin"), hideCancel: true });
    redirectToLogin();
  });

  let lastProject = state.projectId;
  const router = startRouter($("view"), ROUTES, { onRoute: ({ path }) => markActive(path) });
  subscribe(() => {
    if (state.projectId !== lastProject) { lastProject = state.projectId; router.reload(); }
  });
  if (window.location.pathname === "/") navigate("/trang-chu", { replace: true });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") $("nav")?.classList.remove("is-open"); });
}
