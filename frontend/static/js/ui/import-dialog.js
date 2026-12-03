// Hộp thoại nhập từ Excel: chọn tệp → xem trước (chưa ghi gì) → nhập. Dùng cho cây mã, danh mục chuẩn và ánh xạ.
// Bước nhập gửi lại ĐÚNG tệp đã xem trước kèm mã băm của nó; máy chủ kiểm lại từ đầu rồi ghi tất cả hoặc không ghi gì.
import { api, ApiError } from "../api.js";
import { h } from "../dom.js";
import { money, moneyWords } from "../fmt.js";
import { t } from "../texts.js";
import { modal } from "./dialogs.js";
import { createFilePicker } from "./filepicker.js";

const MAX_ERRORS_SHOWN = 100;

function errorTable(errors, withProject = false) {
  const shown = errors.slice(0, MAX_ERRORS_SHOWN);
  const table = h("table", { class: "cb-table" },
    h("caption", { class: "visually-hidden" }, t("imp.errMessage")),
    h("thead", {}, h("tr", {}, h("th", { scope: "col" }, t("imp.errRow")), withProject ? h("th", { scope: "col" }, t("imp.errProject")) : null,
      h("th", { scope: "col" }, t("imp.errColumn")), h("th", { scope: "col" }, t("imp.errMessage")))),
    h("tbody", {}, ...shown.map((e) => h("tr", {}, h("td", { class: "num" }, String(e.row)), withProject ? h("td", {}, e.project || t("imp.noProject")) : null,
      h("td", {}, e.column), h("td", {}, e.message)))));
  return h("div", {},
    h("div", { class: "cb-table-wrap import-errors", tabindex: "0", role: "region", "aria-label": t("imp.errMessage") }, table),
    errors.length > shown.length ? h("p", { class: "hint cell-sub" }, t("imp.moreErrors", { count: errors.length - shown.length })) : null);
}

/** Bảng tóm tắt từng dự án khi nhập nhiều dự án một tệp (groups): dòng, tổng, lỗi, trạng thái. */
function groupTable(groups) {
  return h("div", { class: "cb-table-wrap import-groups", tabindex: "0", role: "region", "aria-label": t("imp.groupsTitle") },
    h("table", { class: "cb-table" },
      h("caption", { class: "visually-hidden" }, t("imp.groupsTitle")),
      h("thead", {}, h("tr", {}, ...["imp.errProject", "imp.gRows", "imp.gTotal", "imp.gState"].map((k) => h("th", { scope: "col", class: k === "imp.gRows" || k === "imp.gTotal" ? "num" : null }, t(k))))),
      h("tbody", {}, ...groups.map((g) => h("tr", { class: g.skipped ? "is-skipped" : g.error_count ? "has-error" : "" },
        h("td", {}, h("strong", {}, g.code), " ", g.name), h("td", { class: "num" }, String(g.rows)),
        h("td", { class: "num", title: g.total == null ? "" : money(g.total) }, g.total == null ? t("cross.dash") : moneyWords(g.total)),
        h("td", {}, g.skipped ? t("imp.gSkipped") : g.error_count ? t("imp.gErrors", { n: g.error_count }) : t("imp.gOk")))))));
}

/**
 * @param {object} o
 * @param {string} o.title       tiêu đề hộp thoại
 * @param {string} o.url         đường dẫn API nhập (không gồm /api), ví dụ "/projects/3/cost-codes/import"
 * @param {string} o.columns     các cột cần có, hiện làm gợi ý
 * @param {string} o.templateKind  loại tệp mẫu: "catalog_tree" | "project_tree" | "mappings"
 * @returns {Promise<object|null>} kết quả nhập (có `imported`) hoặc null nếu đóng mà chưa nhập
 */
export function openImport({ title, url, columns, templateKind, templateUrl = null, extra = {}, groups = false }) {
  let file = null;
  let skipped = new Set();   // dự án bị bỏ khỏi lần nhập này (chế độ groups)
  let preview = null;
  let okButton = null;
  const status = h("div", { class: "import-status", "aria-live": "polite" });
  const detail = h("div");

  const picker = createFilePicker({
    accept: [".xlsx", ".xlsm"], maxBytes: 25 * 1024 * 1024, hint: t("imp.fileHint"),
    onChange: (files) => { file = files[0] || null; skipped = new Set(); run(); },
  });

  function form(mode, sha) {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("mode", mode);
    for (const [k, v] of Object.entries(extra)) if (v != null && v !== "") fd.append(k, v);
    if (sha) fd.append("expected_sha256", sha);
    if (groups && skipped.size) fd.append("skip_projects", [...skipped].join(","));
    return fd;
  }

  /** Nút "Bỏ các dự án có lỗi" (chỉ khi mọi lỗi gắn được dự án và còn ít nhất một dự án sạch) và "Khôi phục". */
  function skipBar() {
    const bad = preview.groups.filter((g) => g.error_count && !g.skipped);
    const everyAttached = preview.errors.every((e) => e.project);
    const clean = preview.groups.filter((g) => !g.error_count && !g.skipped);
    const out = [];
    if (bad.length && everyAttached && clean.length) {
      out.push(h("button", { type: "button", class: "cb-btn sm", onclick: () => { for (const g of bad) skipped.add(g.project_id); run(); } }, t("imp.skipBad", { n: bad.length })));
    }
    if (skipped.size) out.push(h("button", { type: "button", class: "cb-btn sm", onclick: () => { skipped = new Set(); run(); } }, t("imp.unskip")));
    return h("div", { class: "row import-skip" }, ...out);
  }

  function setOk(enabled, label) {
    if (!okButton) return;
    okButton.disabled = !enabled;
    if (label) okButton.textContent = label;
  }

  function showError(error) {
    preview = null;
    setOk(false);
    detail.replaceChildren();
    status.replaceChildren(h("p", { class: "cb-form-error", role: "alert" }, error instanceof ApiError ? error.display : t("common.unknownError")));
  }

  async function run() {
    preview = null;
    setOk(false);
    detail.replaceChildren();
    if (!file) { status.replaceChildren(h("p", { class: "muted" }, t("imp.pick"))); return; }
    status.replaceChildren(h("p", { class: "muted" }, t("imp.previewing")));
    try {
      preview = await api.upload(url, form("preview"));
    } catch (error) {
      showError(error);
      return;
    }
    if (!preview.rows_read) {
      status.replaceChildren(h("p", { class: "cb-form-error", role: "alert" }, t("imp.noRows")));
    } else if (preview.errors.length) {
      status.replaceChildren(h("p", { class: "cb-form-error", role: "alert" }, t("imp.summaryErrors", { rows: preview.rows_read, errors: preview.errors.length })),
        h("p", { class: "hint cell-sub" }, t(groups ? "imp.fixHintGroups" : "imp.fixHint")), groups ? skipBar() : null);
      detail.replaceChildren(...[groups ? groupTable(preview.groups) : null, errorTable(preview.errors, groups)].filter(Boolean));
    } else if (groups && !preview.can_commit) {
      status.replaceChildren(h("p", { class: "cb-form-error", role: "alert" }, t("imp.nothingLeft")), skipBar());
      detail.replaceChildren(groupTable(preview.groups));
    } else {
      const live = groups ? preview.groups.filter((g) => !g.skipped) : [];
      status.replaceChildren(h("p", { class: "import-ok", role: "status" }, groups
        ? t("imp.summaryOkGroups", { rows: live.reduce((a, g) => a + g.rows, 0), n: live.length }) : t("imp.summaryOk", { rows: preview.rows_read })),
      groups && skipped.size ? skipBar() : null);
      if (groups) detail.replaceChildren(groupTable(preview.groups));
    }
    const nProjects = groups ? preview.groups.filter((g) => !g.skipped).length : 0;
    setOk(preview.can_commit, preview.can_commit ? (groups ? t("imp.commitGroups", { n: nProjects }) : t("imp.commit", { rows: preview.rows_read })) : t("imp.commitGeneric"));   // còn lỗi thì không ghi số dòng, tránh hiểu nhầm sẽ nhập được
  }

  const template = h("a", { class: "cb-btn sm", href: templateUrl || `/api/cost-codes/import-template?kind=${encodeURIComponent(templateKind)}`, download: "" }, t("codes.downloadTemplate"));
  const body = h("div", { class: "stack" },
    h("div", { class: "row between" }, h("p", { class: "hint cell-sub grow" }, `${t("imp.columns")}: ${columns}`), template),
    picker.element, status, detail);
  status.append(h("p", { class: "muted" }, t("imp.pick")));

  return modal({
    title, body, wide: true, okText: t("imp.commitGeneric"), cancelText: t("imp.close"),
    initialFocus: (dialog) => { okButton = dialog.querySelector(".cb-dlg-foot .cb-btn.primary"); setOk(false); return dialog.querySelector(".cb-file-drop .cb-btn"); },
    onSubmit: async () => {
      if (!file || !preview?.can_commit) return false;
      try {
        return await api.upload(url, form("commit", preview.sha256));
      } catch (error) {
        showError(error);
        return false;
      }
    },
  });
}
