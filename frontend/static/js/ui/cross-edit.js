// Sửa/ghi trực tiếp ngay trên dòng của danh sách nhiều dự án (spec 022 việc A).
// Mỗi hộp gọi đúng API của màn một dự án (khoá bản đã duyệt, kỳ chốt, quyền... do máy chủ giữ), nên không có luật riêng ở đây.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { modal, showFieldErrors, toast } from "./dialogs.js";
import { dateField, field, moneyInput, moneyValue } from "./forms.js";

/** Nhãn nút sửa trên dòng theo loại việc. */
export function editLabel(edit) {
  if (edit.kind === "settlement") return t(edit.create ? "cross.edit.settleCreate" : "cross.edit.settle");
  return t("cross.edit.amount");
}

/** Sửa số tiền của MỘT mã: Rev nháp (B1, `amount`) hoặc phiếu đổi ngân sách nháp (B5, `delta`, cho phép số âm). */
export async function editAmount({ group, row, kind }) {
  const pid = group.project_id;
  const isRev = kind === "rev_amount";
  const items = (await api.get(`/projects/${pid}/cost-codes/pickable`)).items;
  const code = h("select", { name: "code", "aria-label": t("cross.edit.code"), "data-search": "" },
    h("option", { value: "" }, t("b3.pickCode")), ...items.map((n) => h("option", { value: String(n.id) }, `${n.code} – ${n.name}`)));
  const amount = moneyInput("amount", "", { negative: !isRev });
  const note = h("input", { type: "text", name: "note", maxlength: "500", autocomplete: "off" });
  const body = h("div", { class: "stack" }, field(t("cross.edit.code"), code), field(t(isRev ? "cross.edit.amountRev" : "cross.edit.amountDelta"), amount),
    field(t("cross.edit.note"), note));
  const done = await modal({
    title: t(isRev ? "cross.edit.revTitle" : "cross.edit.changeTitle", { code: group.code }), message: t(isRev ? "cross.edit.revHint" : "cross.edit.changeHint"),
    body, okText: t("common.save"),
    onSubmit: async (dialog) => {
      if (!code.value) { showFieldErrors(dialog, { code: t("common.required") }); return false; }
      const v = moneyValue(amount);
      if (v === "" || v == null) { showFieldErrors(dialog, { amount: t("common.required") }); return false; }
      const payload = isRev ? { project_code_id: Number(code.value), amount: v, note: note.value.trim() || null }
        : { project_code_id: Number(code.value), delta: v, note: note.value.trim() || null };
      const path = isRev ? `/projects/${pid}/revs/${row.obj}/lines` : `/projects/${pid}/change-requests/${row.obj}/lines`;
      await api.put(path, payload);
      return true;
    },
  });
  if (done) toast(t("cross.edit.saved", { code: group.code }), { type: "ok" });
  return Boolean(done);
}

/** Điền hồ sơ quyết toán nháp (B7): chưa có hồ sơ thì tạo rồi điền. */
export async function editSettlement({ group, edit }) {
  const pid = group.project_id;
  const cur = edit.create ? {} : (await api.get(`/projects/${pid}/settlement`)).settlement || {};
  const value = moneyInput("settle_value", cur.settle_value ?? "");
  const day = dateField(t("cross.edit.settleDate"), "settle_date", cur.settle_date ? date(cur.settle_date) : "");
  const lessons = h("textarea", { name: "lessons", rows: 3, maxlength: "4000" }, cur.lessons || "");
  const note = h("input", { type: "text", name: "note", maxlength: "1000", autocomplete: "off", value: cur.note || "" });
  const body = h("div", { class: "stack" }, field(t("cross.edit.settleValue"), value), day.element, field(t("cross.edit.lessons"), lessons), field(t("cross.edit.note"), note));
  const done = await modal({
    title: t("cross.edit.settleTitle", { code: group.code }), message: t("cross.edit.settleHint"), body, okText: t("common.save"),
    onSubmit: async (dialog) => {
      const d = day.read();
      if (!d.valid) { showFieldErrors(dialog, { settle_date: t("cross.entry.badDate") }); return false; }
      const payload = { settle_value: moneyValue(value) || 0, settle_date: d.iso || null, lessons: lessons.value.trim() || null, note: note.value.trim() || null };
      if (edit.create) await api.post(`/projects/${pid}/settlement`, payload); else await api.patch(`/projects/${pid}/settlement`, payload);
      return true;
    },
  });
  if (done) toast(t("cross.edit.saved", { code: group.code }), { type: "ok" });
  return Boolean(done);
}

/** Dự án chọn được để tạo phiếu đổi ngân sách: đang Thực hiện và người này lập được phiếu ở B5. */
export function changeProjects(projects) {
  return projects.filter((p) => p.status === "THUC_HIEN" && p.step_access?.B5 === "edit");
}

/** Tạo phiếu đổi ngân sách nháp cho một dự án chọn từ danh sách (B5). */
export async function createChange() {
  const projects = changeProjects(state.projects);
  if (!projects.length) { toast(t("cross.edit.noChangeProject"), { type: "error" }); return false; }
  const project = h("select", { name: "project", "aria-label": t("cross.entry.project"), "data-search": "" }, h("option", { value: "" }, t("cross.entry.pickProject")),
    ...projects.map((p) => h("option", { value: String(p.id) }, `${p.code} – ${p.name}`)));
  const kind = h("select", { name: "kind", "aria-label": t("b5.kind") }, h("option", { value: "VUOT" }, t("b5.kind_VUOT")), h("option", { value: "VO" }, t("b5.kind_VO")));
  const title = h("input", { type: "text", name: "title", maxlength: "300", autocomplete: "off" });
  const reason = h("textarea", { name: "reason", rows: 3, maxlength: "4000" });
  const delta = moneyInput("contract_delta", "", { negative: true });
  const body = h("div", { class: "stack" }, field(t("cross.entry.project"), project), field(t("b5.kind"), kind), field(t("cross.edit.changeName"), title),
    field(t("cross.edit.changeReason"), reason), field(t("cross.edit.contractDelta"), delta, t("cross.edit.contractDeltaHint")));
  const done = await modal({
    title: t("cross.edit.createChangeTitle"), message: t("cross.edit.createChangeHint"), body, okText: t("cross.edit.createChangeOk"),
    onSubmit: async (dialog) => {
      if (!project.value) { showFieldErrors(dialog, { project: t("common.required") }); return false; }
      return api.post(`/projects/${project.value}/change-requests`, {
        kind: kind.value, title: title.value.trim(), reason: reason.value.trim(), contract_delta: kind.value === "VO" ? (moneyValue(delta) || 0) : 0,
      });
    },
  });
  if (done) toast(t("cross.edit.changeCreated"), { type: "ok" });
  return Boolean(done);
}
