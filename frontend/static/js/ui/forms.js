// Các mảnh form dùng chung của trang dự án và mã chi phí (theo skill ui-controls: label.cb-field > span + control).
import { api } from "../api.js";
import { h } from "../dom.js";
import { t } from "../texts.js";
import { debounce } from "./page.js";
import { readDate } from "./datepicker.js";

export function field(label, control, hint = "") {
  return h("label", { class: "cb-field" }, h("span", {}, label), control, hint ? h("div", { class: "hint" }, hint) : null);
}

/** Nhóm hộp tích chọn phòng. `selected()` trả về mảng id phòng đang tích. */
export function departmentChecks(departments, selectedIds = [], legend = t("codes.departments"), hint = t("codes.deptHint")) {
  const boxes = departments.filter((d) => d.is_active || selectedIds.includes(d.id)).map((d) => h(
    "label", { class: "cb-check" },
    h("input", { type: "checkbox", value: String(d.id), checked: selectedIds.includes(d.id) }),
    d.name,
  ));
  return {
    element: h("fieldset", { class: "cb-field cb-fieldset" }, h("legend", { class: "label" }, legend), h("div", { class: "cb-check-list" }, ...boxes), hint ? h("div", { class: "hint" }, hint) : null),
    selected: () => boxes.map((l) => l.querySelector("input")).filter((i) => i.checked).map((i) => Number(i.value)),
  };
}

/** Chọn người làm PM/SM: ô tìm + danh sách kết quả (người đang hoạt động). `value()` trả về id hoặc null. */
export function pmPicker(initial = null) {
  const search = h("input", { type: "search", autocomplete: "off", "aria-label": t("fields.pmSearch"), placeholder: t("fields.pmSearch") });
  const select = h("select", { name: "pm_user_id", "aria-label": t("fields.pm") }, h("option", { value: "" }, t("fields.pmNone")));
  let current = initial;
  async function load() {
    const q = search.value.trim();
    let items = [];
    try { items = (await api.get("/user-lookup", { q })).items; } catch { items = []; }
    const keep = select.value || (current ? String(current) : "");
    select.replaceChildren(h("option", { value: "" }, t("fields.pmNone")),
      ...items.map((u) => h("option", { value: String(u.id) }, `${u.full_name} – ${u.email}`)));
    select.value = items.some((u) => String(u.id) === keep) ? keep : "";
  }
  search.addEventListener("input", debounce(load, 300));
  select.addEventListener("change", () => { current = select.value ? Number(select.value) : null; });
  load();
  return {
    element: h("div", { class: "cb-field" }, h("span", { class: "label" }, t("fields.pm")), search, select, h("div", { class: "hint" }, t("fields.pmHint"))),
    value: () => (select.value ? Number(select.value) : null),
  };
}

/** Ô ngày tuỳ biến (initDates tự nâng cấp ô có data-date). Trả về { element, iso(), input }. */
export function dateField(label, name, value = "", hint = "") {
  const input = h("input", { name, "data-date": "", value, autocomplete: "off" });
  return { element: field(label, input, hint), input, read: () => readDate(input) };
}

/** Số phần trăm nhập kiểu "5" hoặc "5,25". Máy chủ kiểm lại khoảng và số chữ số thập phân. */
export function percentInput(name, value) {
  return h("input", { type: "text", name, inputmode: "decimal", autocomplete: "off", value: String(value).replace(".", ",") });
}

/** Chuẩn hoá chữ nhập vào của ô phần trăm: "5,25" → "5.25" để gửi cho máy chủ. */
export const percentValue = (input) => input.value.trim().replace(",", ".");

export function isMonday(iso) {
  if (!iso) return true;
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).getUTCDay() === 1;
}
