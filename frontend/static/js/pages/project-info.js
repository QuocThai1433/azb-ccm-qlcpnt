// Thông tin dự án đang chọn: xem, và sửa nếu là quản trị viên hoặc PM/SM của dự án. Quản trị viên đặt PM/SM.
// Mã dự án và bước hiện tại không sửa tay được (bước do hệ thống chuyển theo quy trình).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { coverField } from "../ui/cover-field.js";
import { ask, modal, showFieldErrors, toast } from "../ui/dialogs.js";
import { dateField, field, isMonday, percentInput, percentValue, pmPicker } from "../ui/forms.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { progressPanel } from "../ui/portfolio-progress.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("info.title"), t("info.titleEm"), t("info.lead")));
  if (state.projectId == null) {
    root.append(emptyState({ title: t("info.pickProject"), hint: t("info.pickProjectHint"), iconName: "folder" }));
    return root;
  }
  const box = h("div");
  root.append(box);

  async function load(notice = "") {
    mount(box, loadingState());
    try {
      const { project } = await api.get(`/projects/${state.projectId}`);
      mount(box, view(project, notice));
    } catch (error) {
      mount(box, errorState(error, () => load()));
    }
  }

  function view(project, notice) {
    const can = project.permissions;
    const readOnly = !can.edit;
    const name = h("input", { type: "text", name: "name", value: project.name, readonly: readOnly, autocomplete: "off" });
    const location = h("input", { type: "text", name: "location", value: project.location || "", readonly: readOnly, autocomplete: "off" });
    const investor = h("input", { type: "text", name: "investor", value: project.investor || "", readonly: readOnly, autocomplete: "off" });
    const start = dateField(t("fields.start"), "start_date", isoToView(project.start_date));
    const end = dateField(t("fields.end"), "end_date", isoToView(project.end_date));
    const period1 = dateField(t("fields.period1"), "period1_start", isoToView(project.period1_start), t("fields.period1Hint"));
    const period1Warn = h("div", { class: "hint warn-text", hidden: true, role: "status" }, t("fields.period1NotMonday"));
    period1.input.addEventListener("input", () => { const d = period1.read(); period1Warn.hidden = !(d.iso && !isMonday(d.iso)); });
    const th5 = percentInput("threshold5", project.threshold5);
    const th6 = percentInput("threshold6", project.threshold6);
    const ncr = h("input", { type: "text", name: "ncr_explain_days", inputmode: "numeric", value: String(project.ncr_explain_days), autocomplete: "off" });
    if (readOnly) for (const el of [start.input, end.input, period1.input, th5, th6, ncr]) el.readOnly = true;

    const pmLine = project.pm_name
      ? h("span", {}, project.pm_name)
      : badge("warn", t("info.pmWarn"));

    const save = async () => {
      const dates = { start_date: start.read(), end_date: end.read(), period1_start: period1.read() };
      const bad = Object.entries(dates).filter(([, d]) => !d.valid);
      if (bad.length) { showFieldErrors(box, Object.fromEntries(bad.map(([k]) => [k, t("fields.invalidDate")]))); return; }
      let delayReason;
      if (project.end_date && dates.end_date.iso && dates.end_date.iso > project.end_date) {
        // Dời ngày hoàn thành sang muộn hơn = dự án trễ: hỏi lý do, máy chủ tự ghi ngày giờ dời.
        delayReason = await ask({
          title: t("info.delayTitle"), message: t("info.delayMsg", { from: isoToView(project.end_date), to: isoToView(dates.end_date.iso) }),
          label: t("info.delayLabel"), multiline: true, okText: t("info.delayOk"),
          validate: (v) => (v.length < 10 ? t("info.delayShort") : ""),
        });
        if (delayReason == null) return;
      }
      try {
        await api.patch(`/projects/${project.id}`, {
          name: name.value, location: location.value, investor: investor.value,
          start_date: dates.start_date.iso, end_date: dates.end_date.iso, period1_start: dates.period1_start.iso,
          threshold5: percentValue(th5), threshold6: percentValue(th6), ncr_explain_days: Number(ncr.value) || ncr.value,
          ...(delayReason ? { end_delay_reason: delayReason } : {}),
          version: project.version,
        });
        toast(t("info.saved"), { type: "ok" });
        window.dispatchEvent(new CustomEvent("ccm:projects-changed"));
        load();
      } catch (error) {
        if (showFieldErrors(box, error.fields || {}) === 0) reportError(error);
        if (error.status === 409 && error.code === "conflict") load(t("info.conflict"));   // người khác vừa sửa: tải lại bản mới
      }
    };

    const setPm = async () => {
      const picker = pmPicker(project.pm_user_id);
      const done = await modal({
        title: t("info.pmTitle", { code: project.code }), okText: t("info.pmOk"),
        body: h("div", { class: "stack" }, picker.element, h("p", { class: "hint cell-sub" }, t("info.pmNote"))),
        onSubmit: async () => {
          const id = picker.value();
          if (!id) { toast(t("fields.pmNone"), { type: "warn" }); return false; }
          return api.post(`/projects/${project.id}/pm`, { user_id: id, version: project.version });
        },
      });
      if (done) { toast(t("info.pmSaved"), { type: "ok" }); window.dispatchEvent(new CustomEvent("ccm:projects-changed")); load(); }
    };

    // Ảnh đại diện (03/12/2026): tải lên hoặc bỏ ngay, không cần bấm Lưu; máy chủ trả dự án mới nên cập nhật `version` để lần Lưu sau không bị báo xung đột.
    const coverBox = coverField({
      url: project.cover_url, readOnly,
      onUpload: async (file) => {
        const form = new FormData();
        form.append("file", file);
        const { project: next } = await api.upload(`/projects/${project.id}/cover`, form);
        project.version = next.version;
        toast(t("cover.saved"), { type: "ok" });
        return next.cover_url;
      },
      onRemove: async () => {
        const { project: next } = await api.post(`/projects/${project.id}/cover/remove`);
        project.version = next.version;
        toast(t("cover.removed"), { type: "ok" });
        return null;
      },
    });

    return h("div", { class: "stack" },
      progressBox,
      notice ? h("p", { class: "cb-form-error", role: "alert" }, notice) : null,
      readOnly ? h("p", { class: "hint cell-sub" }, icon("lock", 13), " ", t("info.readOnly")) : null,
      !project.pm_user_id ? h("div", { class: "warn-box", role: "status" }, icon("alert", 18), h("div", {}, h("p", { class: "title" }, t("info.pmWarn")), h("p", { class: "hint" }, t("info.pmWarnHint")))) : null,
      panel(h("div", { class: "stack" },
        h("h2", { class: "h3" }, t("info.sectionGeneral")),
        h("div", { class: "cb-cols" },
          h("div", { class: "cb-field" }, h("span", { class: "label" }, t("fields.code")), h("div", { class: "cell-title" }, project.code), h("div", { class: "hint" }, t("fields.codeFixed"))),
          h("div", { class: "cb-field" }, h("span", { class: "label" }, t("info.status")), h("div", {}, badge("info", project.status_name)))),
        field(t("fields.name"), name),
        h("div", { class: "cb-cols" }, field(t("fields.location"), location), field(t("fields.investor"), investor)),
        h("div", { class: "cb-cols" }, start.element, end.element),
        h("div", { class: "cb-field" }, h("span", { class: "label" }, t("fields.pm")),
          h("div", { class: "row" }, pmLine, can.set_pm ? h("button", { type: "button", class: "cb-btn sm", onclick: setPm }, project.pm_user_id ? t("info.changePm") : t("info.setPm")) : null)))),
      panel(h("div", { class: "stack" }, h("h2", { class: "h3" }, t("info.sectionCover")), coverBox.element)),
      panel(h("div", { class: "stack" },
        h("h2", { class: "h3" }, t("info.sectionPeriods")),
        period1.element, period1Warn,
        h("div", { class: "cb-cols" }, field(t("fields.threshold5"), th5, t("fields.thresholdHint")), field(t("fields.threshold6"), th6, t("fields.thresholdHint"))),
        field(t("fields.ncrDays"), ncr, t("fields.ncrHint")))),
      can.edit ? h("div", {}, h("button", { type: "button", class: "cb-btn primary", onclick: save }, t("info.save"))) : null);
  }

  // Tiến độ riêng của dự án này (biểu đồ cột + Gantt, cùng dữ liệu bảng tổng ở Trang chủ); lỗi hay thiếu quyền thì khối này ẩn, trang vẫn dùng được.
  const progressBox = h("div");
  async function loadProgress() {
    try {
      const data = await api.get("/dashboard/portfolio");
      const row = data.projects.find((r) => r.project_id === state.projectId);
      if (row) mount(progressBox, progressPanel({ ...data, projects: [row] }, { title: t("home.pf.infoTitle"), lead: t("home.pf.infoLead") }));
    } catch (error) { /* không có số liệu thì thôi */ }
  }

  await load();
  loadProgress();
  return root;
}

/** "2026-12-07" → "07/12/2026" để điền vào ô ngày. */
function isoToView(iso) {
  if (!iso) return "";
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
}
