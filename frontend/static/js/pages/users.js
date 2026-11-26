// Quản lý người dùng (chỉ quản trị): tạo tài khoản, gán phòng ban và vai trò, đặt lại mật khẩu, vô hiệu hoá.
// Mật khẩu tạm do máy chủ sinh ngẫu nhiên, chỉ hiện đúng một lần ở hộp thoại cuối.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { datetime } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, showFieldErrors, toast } from "../ui/dialogs.js";
import { debounce, pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

let roleCatalog = null;

function field(label, control, hint = "") {
  return h("label", { class: "cb-field" }, h("span", {}, label), control, hint ? h("div", { class: "hint" }, hint) : null);
}

function departmentChecks(departments, selectedIds = []) {
  const labels = departments.filter((d) => d.is_active || selectedIds.includes(d.id)).map((d) => h(
    "label", { class: "cb-check" },
    h("input", { type: "checkbox", value: String(d.id), checked: selectedIds.includes(d.id) }),
    d.name,
  ));
  return {
    element: h("div", { class: "cb-field" }, h("span", { class: "label" }, t("users.fieldDepartments")), h("div", { class: "cb-check-list" }, ...labels)),
    selected: () => labels.map((l) => l.querySelector("input")).filter((i) => i.checked).map((i) => Number(i.value)),
  };
}

/** Hộp thoại hiện mật khẩu tạm đúng một lần, có nút sao chép. */
async function showTempPassword(name, temp) {
  const copyBtn = h("button", { type: "button", class: "cb-btn sm", onclick: async () => {
    try { await navigator.clipboard.writeText(temp); toast(t("common.copied"), { type: "ok" }); }
    catch { toast(t("users.copyFailed"), { type: "warn" }); }
  } }, icon("copy", 14), t("common.copy"));
  await modal({
    title: t("users.tempTitle", { name }), message: t("users.tempWarn"),
    body: h("div", { class: "cb-secret" }, h("span", {}, temp), copyBtn),
    okText: t("users.tempDone"), hideCancel: true,
  });
}

export async function render() {
  const [deptData, catalog] = await Promise.all([api.get("/departments"), roleCatalog ? Promise.resolve({ items: roleCatalog }) : api.get("/roles")]);
  roleCatalog = catalog.items;
  const departments = deptData.items;

  let q = "";
  let page = 1;
  const box = h("div");
  const search = h("input", { type: "search", placeholder: t("users.searchPlaceholder") });
  const root = h(
    "section", { class: "stack" },
    pageHead(t("users.title"), t("users.titleEm"), t("users.lead")),
    h("div", { class: "toolbar" },
      h("label", { class: "cb-field grow" }, h("span", {}, t("common.search")), search),
      h("button", { type: "button", class: "cb-btn primary", onclick: createUser }, icon("plus", 14), t("users.add"))),
    box,
  );

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/users", { q, page, page_size: 20 });
      mount(box, dataTable({
        caption: t("nav.users"),
        stickyFirst: true,
        columns: [
          { key: "full_name", label: t("users.colName"), sortable: true, render: (u) => h("div", {}, h("div", { class: "cell-title" }, u.full_name), h("div", { class: "cell-sub" }, u.email)) },
          { key: "departments", label: t("users.colDepartments"), render: (u) => (u.departments.length ? h("div", { class: "row" }, ...u.departments.map((d) => badge("neutral", d.code))) : h("span", { class: "muted" }, t("users.noDepartment"))) },
          { key: "roles", label: t("users.colRoles"), render: (u) => (u.roles.length ? h("div", {}, ...u.roles.map((r) => h("div", {}, r.role_name, r.project_code ? h("span", { class: "cell-sub" }, ` · ${r.project_code}`) : null))) : h("span", { class: "muted" }, t("users.noRole"))) },
          { key: "is_active", label: t("users.colStatus"), render: (u) => h("div", { class: "stack" }, u.is_active ? badge("ok", t("common.active")) : badge("neutral", t("common.inactive")), u.must_change_password && u.is_active ? badge("info", t("users.mustChange")) : null) },
          { key: "last_login_at", label: t("users.colLastLogin"), render: (u) => (u.last_login_at ? datetime(u.last_login_at) : h("span", { class: "muted" }, t("users.neverLoggedIn"))) },
          { key: "manage", label: "", render: (u) => h("button", { type: "button", class: "cb-btn sm", onclick: () => manage(u) }, t("users.manage")) },
        ],
        rows: data.items,
        empty: q
          ? { title: t("common.noResults"), hint: t("common.noResultsHint"), iconName: "search" }
          : { title: t("users.empty"), hint: t("users.emptyHint"), iconName: "inbox" },
        pager: { page, pageSize: data.page_size, total: data.total, onPage: (p) => { page = p; load(); } },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function createUser() {
    const email = h("input", { type: "text", name: "email", inputmode: "email", autocomplete: "off", placeholder: t("login.emailPlaceholder") });
    const fullName = h("input", { type: "text", name: "full_name", autocomplete: "off" });
    const depts = departmentChecks(departments);
    const created = await modal({
      title: t("users.createTitle"), okText: t("users.createOk"),
      body: h("div", { class: "stack" }, field(t("users.fieldEmail"), email), field(t("users.fieldName"), fullName), depts.element, h("p", { class: "hint cell-sub" }, t("users.noDepartmentsHint"))),
      onSubmit: () => api.post("/users", { email: email.value, full_name: fullName.value, department_ids: depts.selected() }),
    });
    if (!created) return;
    await load();
    await showTempPassword(created.user.full_name, created.temp_password);
  }

  async function manage(listedUser) {
    let user = listedUser;
    const projects = (await api.get("/projects", { page_size: 200 })).items;
    const view = h("div", { class: "stack" });

    async function refresh() {
      // Sau lỗi xung đột (người khác vừa sửa) hoặc cần số liệu mới: đọc lại người dùng này từ danh sách.
      const data = await api.get("/users", { q: user.email, page_size: 20 });
      user = data.items.find((u) => u.id === user.id) || user;
      draw();
    }
    async function run(action, successText) {
      try {
        const result = await action();
        if (result?.user) user = result.user;
        if (successText) toast(successText, { type: "ok" });
        draw();
        return result;
      } catch (error) {
        reportError(error);
        if (error.status === 409) await refresh();
        return null;
      }
    }

    function profileSection() {
      const name = h("input", { type: "text", name: "full_name", value: user.full_name });
      const depts = departmentChecks(departments, user.departments.map((d) => d.id));
      return h(
        "section", { class: "stack" },
        h("h3", {}, t("users.sectionProfile")),
        field(t("users.fieldName"), name),
        h("div", { class: "cb-field" }, h("span", { class: "label" }, t("users.colEmail")), h("div", {}, user.email)),
        depts.element,
        h("div", {}, h("button", { type: "button", class: "cb-btn primary", onclick: () => run(
          () => api.patch(`/users/${user.id}`, { full_name: name.value, department_ids: depts.selected(), version: user.version }), t("users.saved")) }, t("users.saveProfile"))),
      );
    }

    function rolesSection() {
      // Ô vai trò bắt đầu trống để bấm nhầm không cấp quyền: vai trò đầu danh sách là quản trị hệ thống.
      const roleSelect = h("select", { name: "role", "aria-label": t("users.fieldRole") },
        h("option", { value: "" }, t("users.rolePlaceholder")),
        ...roleCatalog.map((r) => h("option", { value: r.code }, r.name)));
      const projectSelect = h("select", { name: "project_id", "aria-label": t("users.fieldProject") },
        ...projects.map((p) => h("option", { value: String(p.id) }, `${p.code} – ${p.name}`)));
      const projectField = h("label", { class: "cb-field" }, h("span", {}, t("users.fieldProject")), projectSelect,
        projects.length ? null : h("div", { class: "hint" }, t("users.noProjectsForRole")));
      const sync = () => { projectField.hidden = !!roleCatalog.find((r) => r.code === roleSelect.value)?.system; };
      roleSelect.addEventListener("change", sync);
      sync();
      return h(
        "section", { class: "stack" },
        h("h3", {}, t("users.sectionRoles")),
        user.roles.length
          ? h("div", { class: "stack" }, ...user.roles.map((r) => h(
            "div", { class: "row between" },
            h("span", {}, h("strong", {}, r.role_name), " ", h("span", { class: "muted" }, r.project_code ? `· ${r.project_code} – ${r.project_name}` : `· ${t("users.systemWide")}`)),
            h("button", { type: "button", class: "cb-btn sm", onclick: async () => {
              if (!(await confirmBox(t("users.revokeTitle", { role: r.role_name }), t("users.revokeMsg", { name: user.full_name }), { okText: t("users.revokeOk"), danger: true }))) return;
              run(() => api.post(`/users/${user.id}/roles/${r.id}/revoke`), t("users.revoked"));
            } }, t("users.revoke")))))
          : h("p", { class: "muted" }, t("users.noRole")),
        h("div", { class: "cb-cols" }, field(t("users.fieldRole"), roleSelect), projectField),
        h("div", {}, h("button", { type: "button", class: "cb-btn", onclick: async () => {
          const chosen = roleCatalog.find((r) => r.code === roleSelect.value);
          if (!chosen) { toast(t("users.pickRole"), { type: "warn" }); return; }
          if (!chosen.system && !projectSelect.value) { toast(t("users.pickProjectFirst"), { type: "warn" }); return; }
          if (chosen.system && !(await confirmBox(t("users.grantAdminTitle", { name: user.full_name }), t("users.grantAdminMsg"), { okText: t("users.grantAdminOk"), danger: true }))) return;
          run(() => api.post(`/users/${user.id}/roles`, { role: chosen.code, project_id: chosen.system ? null : Number(projectSelect.value) }), t("users.granted"));
        } }, t("users.addRole"))),
      );
    }

    function accountSection() {
      return h(
        "section", { class: "stack" },
        h("h3", {}, t("users.sectionAccount")),
        h("div", { class: "row" },
          h("button", { type: "button", class: "cb-btn", onclick: async () => {
            if (!(await confirmBox(t("users.resetTitle", { name: user.full_name }), t("users.resetMsg"), { okText: t("users.resetOk"), danger: true }))) return;
            const result = await run(() => api.post(`/users/${user.id}/reset-password`));
            if (result) await showTempPassword(user.full_name, result.temp_password);
          } }, t("users.resetPassword")),
          user.is_active
            ? h("button", { type: "button", class: "cb-btn danger", onclick: async () => {
              if (!(await confirmBox(t("users.deactivateTitle", { name: user.full_name }), t("users.deactivateMsg"), { okText: t("users.deactivateOk"), danger: true }))) return;
              run(() => api.post(`/users/${user.id}/deactivate`), t("users.deactivated"));
            } }, t("users.deactivate"))
            : h("button", { type: "button", class: "cb-btn primary", onclick: () => run(() => api.post(`/users/${user.id}/activate`), t("users.activated")) }, t("users.activate"))),
      );
    }

    function draw() { mount(view, profileSection(), rolesSection(), accountSection()); }
    draw();
    await modal({ title: t("users.manageTitle", { name: user.full_name }), body: view, wide: true, hideOk: true, cancelText: t("common.close") });
    load();   // đóng hộp thoại thì làm mới danh sách
  }

  search.addEventListener("input", debounce(() => { q = search.value.trim(); page = 1; load(); }));
  await load();
  return root;
}
