// Hộp thoại và thông báo nhanh. KHÔNG dùng hộp thoại gốc của trình duyệt (spec 000, TC-G1).
// Tất cả đều bất đồng bộ: nhớ `await`. Quên await thì kết quả là một Promise, mà Promise luôn "đúng" trong câu điều kiện!
//
//   if (await confirmBox("Xoá đoạn này?", "Đoạn sẽ bị xoá và không khôi phục được.", { okText: "Xoá", danger: true })) { ... }
//   const name = await ask({ title: "Đổi tên", label: "Tên mới", input: tenCu });
//   const kieu = await askChoice({ title: "Xuất file", options: [{ value: "xlsx", label: "Excel" }] });
//   await modal({ title, body: node, onSubmit: async (dialog) => { ...; return ketQua; } });
import { announce, trapFocus } from "../a11y.js";
import { ApiError } from "../api.js";
import { h } from "../dom.js";
import { t } from "../texts.js";

let toastBox = null;
let dialogSeq = 0;

/** Thông báo nhanh ở góc màn hình. type: "info" | "ok" | "warn" | "error". */
export function toast(message, { type = "info", ms = 4500 } = {}) {
  if (!toastBox) {
    toastBox = h("div", { class: "cb-toasts" });
    document.body.append(toastBox);
  }
  const el = h("div", { class: `cb-toast ${type}` }, h("span", {}, message));
  el.addEventListener("click", () => el.remove());
  toastBox.append(el);
  announce(message);
  window.setTimeout(() => el.remove(), ms);
}

/** Hiện lỗi từng ô (từ `fields` của API) ngay dưới ô nhập có thuộc tính name tương ứng. */
export function showFieldErrors(root, fields = {}) {
  root.querySelectorAll(".cb-field.has-error").forEach((f) => {
    f.classList.remove("has-error");
    f.querySelector(".err")?.remove();
    f.querySelectorAll("[aria-invalid]").forEach((c) => { c.removeAttribute("aria-invalid"); c.removeAttribute("aria-describedby"); });
  });
  let first = null;
  let shown = 0;
  for (const [name, message] of Object.entries(fields)) {
    const control = root.querySelector(`[name="${CSS.escape(name)}"]`);
    const field = control?.closest(".cb-field");
    if (!field) continue;
    const errorId = `err-${++dialogSeq}`;
    field.classList.add("has-error");
    field.append(h("div", { class: "err", role: "alert", id: errorId }, message));
    // Trình đọc màn hình biết ô này đang lỗi và đọc kèm câu lỗi (WCAG 3.3.1).
    control.setAttribute("aria-invalid", "true");
    control.setAttribute("aria-describedby", errorId);
    first ??= control.closest(".dd")?.querySelector(".dd-btn") || control;
    shown++;
    // Người dùng sửa ô thì lỗi cũ của ô đó tự biến mất.
    const clear = () => {
      field.classList.remove("has-error");
      field.querySelector(".err")?.remove();
      control.removeAttribute("aria-invalid");
      control.removeAttribute("aria-describedby");
    };
    control.addEventListener("input", clear, { once: true });
    control.addEventListener("change", clear, { once: true });
  }
  first?.focus?.();
  return shown;   // số lỗi đã gắn được vào ô; 0 nghĩa là không có ô nào khớp tên
}

/**
 * Hộp thoại chung. Trả về Promise: kết quả của `onSubmit` khi bấm nút chính, hoặc `null` khi huỷ (nút Huỷ, phím Esc).
 *  - onSubmit(dialog): chạy khi bấm nút chính; trả `false` để giữ hộp thoại mở (ví dụ thiếu dữ liệu); ném ApiError để hiện lỗi ngay trong hộp.
 *  - Bấm ra ngoài hộp KHÔNG đóng, tránh mất nội dung đang gõ.
 */
export function modal({
  title, message = "", body = null, okText = t("common.save"), cancelText = t("common.cancel"),
  danger = false, wide = false, hideCancel = false, hideOk = false, onSubmit = null, initialFocus = null,
}) {
  return new Promise((resolve) => {
    const opener = document.activeElement;
    const titleId = `dlg-title-${++dialogSeq}`;
    const errorBox = h("div", { class: "cb-form-error", role: "alert", hidden: true });
    const okBtn = hideOk ? null : h("button", { type: "submit", class: `cb-btn ${danger ? "danger" : "primary"}` }, okText);
    const cancelBtn = hideCancel ? null : h("button", { type: "button", class: "cb-btn" }, cancelText);
    const form = h(
      "form", { class: "cb-dlg-form", method: "dialog", novalidate: true },
      h("div", { class: "cb-dlg-head" }, h("h2", { class: "cb-dlg-title", id: titleId }, title), message ? h("p", { class: "cb-dlg-msg" }, message) : null),
      h("div", { class: "cb-dlg-body" }, body, errorBox),
      h("div", { class: "cb-dlg-foot" }, cancelBtn, okBtn),
    );
    const dialog = h("dialog", { class: `cb-dlg${danger ? " danger" : ""}${wide ? " wide" : ""}`, "aria-labelledby": titleId }, form);
    let busy = false;
    let finished = false;

    const releaseTrap = trapFocus(dialog);
    function finish(result) {
      if (finished) return;
      finished = true;
      releaseTrap();
      dialog.close();
      dialog.remove();
      opener?.focus?.({ preventScroll: true });   // trả tiêu điểm về chỗ đã mở hộp thoại
      resolve(result);
    }
    function setBusy(value) {
      busy = value;
      for (const btn of form.querySelectorAll(".cb-dlg-foot button")) btn.disabled = value;
      if (okBtn) okBtn.textContent = value ? t("common.saving") : okText;
    }
    function showError(text) {
      errorBox.hidden = !text;
      errorBox.textContent = text || "";
    }

    cancelBtn?.addEventListener("click", () => { if (!busy) finish(null); });
    dialog.addEventListener("cancel", (event) => { event.preventDefault(); if (!busy) finish(null); });   // phím Esc
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy) return;
      if (!onSubmit) { finish(true); return; }
      setBusy(true);
      showError("");
      showFieldErrors(dialog, {});
      try {
        const result = await onSubmit(dialog);
        if (result !== false) finish(result === undefined ? true : result);
      } catch (error) {
        if (error instanceof ApiError) {
          const shown = showFieldErrors(dialog, error.fields);
          // Lỗi gắn được vào ô thì hiện ngay ô đó, không lặp lại ở hộp đỏ nếu cùng một câu;
          // không có ô nào khớp thì hiện đủ lỗi kèm cách sửa ngay trong hộp.
          const duplicate = Object.values(error.fields).includes(error.message);
          showError(shown ? (duplicate ? "" : error.message) : error.display);
        } else {
          showError(t("common.unknownError"));
        }
      } finally {
        if (!finished) setBusy(false);
      }
    });

    document.body.append(dialog);
    dialog.showModal();
    const target = initialFocus?.(dialog)
      || (danger && cancelBtn ? cancelBtn : null)   // việc nguy hiểm: tiêu điểm mặc định ở nút an toàn
      || dialog.querySelector(".cb-dlg-body input:not([type=hidden]), .cb-dlg-body textarea, .cb-dlg-body .dd-btn")
      || okBtn || cancelBtn;
    target?.focus();
  });
}

/** Hỏi xác nhận. Trả về true/false. Tiêu đề là câu hỏi ngắn, mô tả nói hậu quả, nút chính ghi động từ cụ thể. */
export async function confirmBox(title, message = "", { okText = t("common.yes"), cancelText = t("common.cancel"), danger = false, typeToConfirm = null } = {}) {
  let input = null;
  let body = null;
  if (typeToConfirm) {
    input = h("input", { type: "text", autocomplete: "off", name: "confirm" });
    body = h("label", { class: "cb-field" }, h("span", {}, `Gõ lại “${typeToConfirm}” để xác nhận`), input);
  }
  const result = await modal({
    title, message, body, okText, cancelText, danger,
    onSubmit: () => {
      if (input && input.value.trim() !== typeToConfirm) {
        showFieldErrors(input.closest("dialog"), { confirm: `Gõ đúng “${typeToConfirm}” để xác nhận.` });
        return false;
      }
      return true;
    },
  });
  return result === true;
}

/** Nhập một dòng chữ (hoặc nhiều dòng). Trả về chuỗi đã bỏ khoảng trắng hai đầu, hoặc null nếu huỷ. */
export async function ask({ title, message = "", label = "", input = "", placeholder = "", okText = t("common.save"), multiline = false, required = true, validate = null }) {
  const control = multiline
    ? h("textarea", { name: "value", placeholder, rows: 3 }, input)
    : h("input", { type: "text", name: "value", placeholder, autocomplete: "off", value: input });
  const body = h("label", { class: "cb-field" }, label ? h("span", {}, label) : null, control);
  return modal({
    title, message, body, okText,
    onSubmit: (dialog) => {
      const value = control.value.trim();
      const problem = (required && !value) ? t("common.required") : (validate ? validate(value) : "");
      if (problem) { showFieldErrors(dialog, { value: problem }); return false; }
      return value;
    },
  });
}

/** Chọn một trong nhiều phương án. options: [{ value, label, description? }]. Trả về `value` đã chọn hoặc null nếu huỷ. */
export async function askChoice({ title, message = "", options, value = null, okText = t("common.save"), cancelText = t("common.cancel") }) {
  const name = `choice-${++dialogSeq}`;
  const radios = options.map((o) => h(
    "label", { class: "cb-check" },
    h("input", { type: "radio", name, value: o.value, checked: o.value === value }),
    h("span", {}, o.label, o.description ? h("span", { class: "cell-sub" }, ` – ${o.description}`) : null),
  ));
  const body = h("div", { class: "cb-field", role: "radiogroup", "aria-label": title }, ...radios);
  return modal({
    title, message, body, okText, cancelText,
    onSubmit: (dialog) => {
      const checked = dialog.querySelector(`input[name="${name}"]:checked`);
      if (!checked) { showFieldErrors(dialog, {}); return false; }
      return checked.value;
    },
  });
}
