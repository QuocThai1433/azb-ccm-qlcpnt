// Danh sách dự án người dùng được thấy; quản trị viên tạo dự án mới (tự sao mọi nhánh đang dùng của danh mục mã chuẩn).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { navigate } from "../router.js";
import { setProject, state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { coverField } from "../ui/cover-field.js";
import { modal, showFieldErrors, toast } from "../ui/dialogs.js";
import { dateField, field, isMonday, pmPicker } from "../ui/forms.js";
import { debounce, pageHead } from "../ui/page.js";
import { errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const STATUS_KIND = { BAN_GIAO: "info", LAP_NGAN_SACH: "info", LAP_KE_HOACH: "info", THUC_HIEN: "ok", DONG: "warn" };

/** Hộp thoại tạo dự án (chỉ quản trị viên). Trả về dự án vừa tạo hoặc null. */
async function createProject() {
  const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "20" });
  const name = h("input", { type: "text", name: "name", autocomplete: "off" });
  const location = h("input", { type: "text", name: "location", autocomplete: "off" });
  const investor = h("input", { type: "text", name: "investor", autocomplete: "off" });
  const start = dateField(t("fields.start"), "start_date");
  const end = dateField(t("fields.end"), "end_date");
  const pm = pmPicker();
  const period1 = dateField(t("fields.period1"), "period1_start", "", t("fields.period1Hint"));
  const period1Warn = h("div", { class: "hint warn-text", hidden: true, role: "status" }, t("fields.period1NotMonday"));
  period1.input.addEventListener("input", () => { const d = period1.read(); period1Warn.hidden = !(d.iso && !isMonday(d.iso)); });
  const ncr = h("input", { type: "text", name: "ncr_explain_days", inputmode: "numeric", autocomplete: "off", value: "7" });
  const cover = coverField({ deferred: true });

  const body = h("div", { class: "stack" },
    h("section", { class: "stack" }, h("h3", {}, t("projects.sectionInfo")),
      field(t("fields.code"), code, t("fields.codeHint")), field(t("fields.name"), name),
      h("div", { class: "cb-cols" }, field(t("fields.location"), location), field(t("fields.investor"), investor)),
      h("div", { class: "cb-cols" }, start.element, end.element),
      cover.element),
    h("section", { class: "stack" }, h("h3", {}, t("projects.sectionPm")),
      pm.element, period1.element, period1Warn,
      field(t("fields.ncrDays"), ncr, t("fields.ncrHint"))));

  return modal({
    title: t("projects.createTitle"), okText: t("projects.createOk"), wide: true, body,
    onSubmit: async (dialog) => {
      const dates = { start_date: start.read(), end_date: end.read(), period1_start: period1.read() };
      const bad = Object.entries(dates).filter(([, d]) => !d.valid);
      if (bad.length) {
        showFieldErrors(dialog, Object.fromEntries(bad.map(([k]) => [k, t("fields.invalidDate")])));
        return false;
      }
      const created = (await api.post("/projects", {
        code: code.value, name: name.value, location: location.value, investor: investor.value,
        start_date: dates.start_date.iso, end_date: dates.end_date.iso, period1_start: dates.period1_start.iso,
        pm_user_id: pm.value(),
        ncr_explain_days: Number(ncr.value) || ncr.value,
      })).project;
      // Ảnh đại diện tải lên sau khi dự án đã tạo; ảnh lỗi thì dự án vẫn được giữ, báo để tải lại ở Thông tin dự án.
      if (cover.file) {
        try {
          const form = new FormData();
          form.append("file", cover.file);
          await api.upload(`/projects/${created.id}/cover`, form);
        } catch (error) {
          toast(t("cover.afterCreateFail", { why: error?.display || "" }), { type: "warn", ms: 8000 });
        }
      }
      return created;
    },
  });
}

export async function render() {
  let q = "";
  let page = 1;
  const box = h("div");
  const search = h("input", { type: "search", placeholder: t("projects.searchPlaceholder"), "aria-label": t("projects.searchPlaceholder") });
  const root = h(
    "section", { class: "stack" },
    pageHead(t("projects.title"), t("projects.titleEm"), t("projects.lead")),
    h("div", { class: "toolbar" },
      h("label", { class: "cb-field grow" }, h("span", {}, t("common.search")), search),
      state.isAdmin ? h("button", { type: "button", class: "cb-btn primary", onclick: add }, icon("plus", 14), t("projects.add")) : null),
    box,
  );

  async function add() {
    const created = await createProject();
    if (!created) return;
    toast(t("projects.created", { code: created.code }), { type: "ok" });
    window.dispatchEvent(new CustomEvent("ccm:projects-changed"));
    setProject(created.id);
    navigate("/du-an/thong-tin");
  }

  function open(project) {
    setProject(project.id);
    navigate("/du-an/thong-tin");
  }

  async function load() {
    mount(box, loadingState());
    try {
      const data = await api.get("/projects", { q, page, page_size: 20 });
      mount(box, dataTable({
        caption: t("nav.projects"),
        stickyFirst: true,
        columns: [
          { key: "code", label: t("projects.colCode"), sortable: true, render: (p) => h("span", { class: "cell-title" }, p.code) },
          { key: "name", label: t("projects.colName"), sortable: true, render: (p) => h("div", {}, h("div", {}, p.name), p.location ? h("div", { class: "cell-sub" }, p.location) : null) },
          { key: "pm_name", label: t("projects.colPm"), render: (p) => (p.pm_name ? p.pm_name : badge("warn", t("projects.noPm"))) },
          { key: "status", label: t("projects.colStatus"), render: (p) => badge(STATUS_KIND[p.status] || "neutral", p.status_name) },
          { key: "open", label: "", render: (p) => (p.id === state.projectId
            ? h("span", { class: "muted small" }, t("projects.current"))
            : h("button", { type: "button", class: "cb-btn sm", onclick: () => open(p) }, t("projects.open"))) },
        ],
        rows: data.items,
        empty: q
          ? { title: t("common.noResults"), hint: t("common.noResultsHint"), iconName: "search" }
          : { title: t("projects.empty"), hint: state.isAdmin ? t("projects.emptyHintAdmin") : t("projects.emptyHint"), iconName: "folder" },
        pager: { page, pageSize: data.page_size, total: data.total, onPage: (p) => { page = p; load(); } },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  search.addEventListener("input", debounce(() => { q = search.value.trim(); page = 1; load(); }));
  await load();
  return root;
}
