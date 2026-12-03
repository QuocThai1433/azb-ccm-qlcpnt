// Ô "Ảnh đại diện dự án" (03/12/2026): xem trước, chọn ảnh, bỏ ảnh. Dùng ở hộp tạo dự án (chọn trước, tải lên sau khi dự án được tạo)
// và trang Thông tin dự án (tải lên ngay khi chọn). Kiểm ở trình duyệt chỉ để báo sớm; máy chủ luôn kiểm lại loại ảnh theo nội dung, dung lượng và kích thước.
// Không dùng ô chọn tệp gốc: nút `.cb-btn` mở ô ẩn. Mọi chữ qua hàm `h` (textContent).
import { h, icon } from "../dom.js";
import { t } from "../texts.js";

const MAX_BYTES = 5 * 1024 * 1024;

function readAsDataUrl(f) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(f);
  });
}
const EXT = [".png", ".jpg", ".jpeg"];

/**
 * `url`: ảnh hiện có (hoặc null). `readOnly`: chỉ xem. `deferred`: chỉ nhớ tệp đã chọn (đọc ở `field.file`), không tải lên.
 * Không `deferred` thì `onUpload(file)` phải trả đường dẫn ảnh mới và `onRemove()` trả null; báo lỗi bằng cách ném lỗi (ô hiện câu lỗi).
 * Trả { element, get file() }.
 */
export function coverField({ url = null, readOnly = false, deferred = false, onUpload = null, onRemove = null } = {}) {
  let file = null;
  let current = url;
  let preview = null;   // địa chỉ data: của ảnh vừa chọn (CSP chỉ cho ảnh 'self' và data:, không cho blob:)
  const input = h("input", { type: "file", hidden: true, accept: EXT.join(",") });
  const frame = h("div", { class: "cv-frame" });
  const error = h("div", { class: "cb-form-error", role: "alert", hidden: true });
  const pick = h("button", { type: "button", class: "cb-btn sm", onclick: () => input.click() });
  const drop = h("button", { type: "button", class: "cb-btn sm danger", onclick: () => clear() }, t("cover.remove"));

  function paint() {
    const src = preview || current;
    frame.replaceChildren(src
      ? h("img", { class: "cv-img", src, alt: t("cover.alt") })
      : h("div", { class: "cv-empty" }, icon("folder", 22), h("span", {}, t("cover.none"))));
    pick.textContent = src ? t("cover.change") : t("cover.choose");
    drop.hidden = !src || readOnly;
  }

  function problem(f) {
    const ext = `.${f.name.split(".").pop().toLowerCase()}`;
    if (!EXT.includes(ext)) return t("cover.badType");
    if (f.size > MAX_BYTES) return t("cover.tooBig", { mb: Math.round(MAX_BYTES / 1048576) });
    return "";
  }

  function fail(message) { error.hidden = !message; error.textContent = message || ""; }

  async function take(f) {
    const bad = problem(f);
    fail(bad);
    if (bad) return;
    if (deferred) {
      try { preview = await readAsDataUrl(f); } catch (e) { fail(t("cover.unreadable")); return; }
      file = f;
      paint();
      return;
    }
    pick.disabled = true;
    try { current = await onUpload(f); paint(); } catch (e) { fail(e?.display || e?.message || t("common.unknownError")); } finally { pick.disabled = false; }
  }

  async function clear() {
    fail("");
    if (deferred) {
      preview = null; file = null; input.value = ""; paint();
      return;
    }
    try { current = await onRemove(); paint(); } catch (e) { fail(e?.display || e?.message || t("common.unknownError")); }
  }

  input.addEventListener("change", () => { if (input.files[0]) take(input.files[0]); input.value = ""; });
  paint();
  const element = h("div", { class: "cv-field" }, h("span", { class: "label" }, t("cover.label")), frame,
    readOnly ? null : h("div", { class: "row" }, pick, drop),
    h("div", { class: "hint cell-sub" }, t("cover.hint")), error, input);
  return { element, get file() { return file; } };
}
