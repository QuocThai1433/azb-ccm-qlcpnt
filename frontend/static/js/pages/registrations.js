// Yêu cầu đăng ký (chỉ quản trị): duyệt hoặc từ chối người tự đăng ký (spec 009).
// Duyệt chỉ tạo tài khoản, chưa gán vai trò: nhắc quản trị viên sang trang Người dùng để gán.
import { api, ApiError } from "../api.js";
import { h, mount } from "../dom.js";
import { datetime } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, confirmBox, toast } from "../ui/dialogs.js";
import { debounce, pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

const STATUSES = ["pending", "approved", "rejected"];

export async function render() {
  let status = "pending";
  let q = "";
  let page = 1;
  const box = h("div");
  const search = h("input", { type: "search", placeholder: t("registrations.searchPlaceholder") });
  const tabs = h("div", { class: "row", role: "group", "aria-label": t("registrations.filterStatus") });
  const root = h(
    "section", { class: "stack" },
    pageHead(t("registrations.title"), t("registrations.titleEm"), t("registrations.lead")),
    h("div", { class: "toolbar" }, h("label", { class: "cb-field grow" }, h("span", {}, t("common.search")), search)),
    tabs,
    box,
  );

  function paintTabs(pending) {
    tabs.replaceChildren(...STATUSES.map((s) => h(
      "button", { type: "button", class: `cb-btn sm${s === status ? " primary" : ""}`, "aria-pressed": String(s === status),
        onclick: () => { status = s; page = 1; load(); } },
      t(`registrations.status.${s}`), s === "pending" && pending ? ` (${pending})` : "")));
  }

  function statusBadge(row) {
    if (row.status === "pending") return badge("info", t("registrations.status.pending"));
    return row.status === "approved" ? badge("ok", t("registrations.status.approved")) : badge("neutral", t("registrations.status.rejected"));
  }

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/registrations", { status, q, page, page_size: 20 });
      paintTabs(data.pending_count);
      const columns = [
        { key: "full_name", label: t("registrations.colName"), render: (r) => h("div", {}, h("div", { class: "cell-title" }, r.full_name), h("div", { class: "cell-sub" }, r.email)) },
        { key: "department", label: t("registrations.colDepartment"), render: (r) => r.department?.name || "–" },
        { key: "created_at", label: t("registrations.colSent"), render: (r) => datetime(r.created_at) },
        { key: "status", label: t("registrations.colStatus"), render: (r) => h("div", { class: "stack" }, statusBadge(r), r.reject_reason ? h("span", { class: "cell-sub" }, r.reject_reason) : null) },
      ];
      if (status === "pending") {
        columns.push({ key: "act", label: "", render: (r) => h("div", { class: "row" },
          h("button", { type: "button", class: "cb-btn sm primary", onclick: () => approve(r) }, t("registrations.approve")),
          h("button", { type: "button", class: "cb-btn sm", onclick: () => reject(r) }, t("registrations.reject"))) });
      }
      mount(box, dataTable({
        caption: t("nav.registrations"), stickyFirst: true, columns, rows: data.items,
        empty: q
          ? { title: t("common.noResults"), hint: t("common.noResultsHint"), iconName: "search" }
          : { title: t("registrations.empty"), hint: t("registrations.emptyHint"), iconName: "inbox" },
        pager: { page, pageSize: data.page_size, total: data.total, onPage: (p) => { page = p; load(); } },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  // Yêu cầu đã được người khác xử lý (409): báo rồi tải lại danh sách cho đúng.
  async function afterError(error) {
    if (error instanceof ApiError && error.status === 409) toast(t("registrations.decided"), { type: "warn", ms: 7000 });
    else reportError(error);
    await load();
  }

  async function approve(row) {
    const ok = await confirmBox(t("registrations.approveTitle", { name: row.full_name }),
      t("registrations.approveMsg", { email: row.email }), { okText: t("registrations.approveOk") });
    if (!ok) return;
    try {
      await api.post(`/registrations/${row.id}/approve`, {});
      toast(t("registrations.approved"), { type: "ok", ms: 7000 });
      await load();
    } catch (error) { await afterError(error); }
  }

  async function reject(row) {
    const reason = await ask({
      title: t("registrations.rejectTitle", { name: row.full_name }), message: t("registrations.rejectMsg"),
      label: t("registrations.rejectLabel"), okText: t("registrations.rejectOk"), required: false,
      validate: (v) => (v.length > 300 ? t("registrations.reasonTooLong") : ""),
    });
    if (reason === null) return;   // bấm Huỷ
    try {
      await api.post(`/registrations/${row.id}/reject`, { reason: reason || null });
      toast(t("registrations.rejected"), { type: "ok" });
      await load();
    } catch (error) { await afterError(error); }
  }

  search.addEventListener("input", debounce(() => { q = search.value.trim(); page = 1; load(); }));
  await load().catch(reportError);
  return root;
}
