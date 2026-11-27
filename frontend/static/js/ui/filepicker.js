// Nút chọn tệp tuỳ biến, có kéo-thả. Không dùng ô chọn tệp gốc xám của trình duyệt.
//   const picker = createFilePicker({ accept: [".xlsx"], maxBytes: 10 * 1024 * 1024, onChange: (files) => ... });
//   container.append(picker.element);   picker.files -> mảng File đã hợp lệ
// Kiểm ở trình duyệt chỉ để báo sớm; máy chủ luôn kiểm lại loại tệp theo nội dung và dung lượng (R10).
import { h } from "../dom.js";
import { t } from "../texts.js";

export function createFilePicker({ accept = [], multiple = false, maxBytes = 50 * 1024 * 1024, label = t("files.choose"), hint = "", onChange = null } = {}) {
  let files = [];
  const input = h("input", { type: "file", hidden: true, multiple, accept: accept.join(",") });
  const names = h("span", { class: "cb-file-names", "aria-live": "polite" }, t("files.none"));
  const error = h("div", { class: "cb-form-error", role: "alert", hidden: true });
  const button = h("button", { type: "button", class: "cb-btn", onclick: () => input.click() }, label);
  const drop = h("div", { class: "cb-file-drop" }, button, h("span", { class: "muted small" }, t("files.dropHint")), names);
  const element = h("div", { class: "cb-file" }, drop, hint ? h("div", { class: "hint cell-sub" }, hint) : null, error, input);

  function problemWith(file) {
    const ext = `.${file.name.split(".").pop().toLowerCase()}`;
    if (accept.length && !accept.includes(ext)) return t("files.badType", { name: file.name, types: accept.join(", ") });
    if (file.size > maxBytes) return t("files.tooBig", { name: file.name, mb: Math.round(maxBytes / 1048576) });
    return "";
  }

  function take(list) {
    const picked = [...list];
    const bad = picked.map(problemWith).find(Boolean);
    error.hidden = !bad;
    error.textContent = bad || "";
    if (bad) return;
    files = multiple ? picked : picked.slice(0, 1);
    names.textContent = files.length ? files.map((f) => f.name).join(", ") : t("files.none");
    onChange?.(files);
  }

  input.addEventListener("change", () => take(input.files));
  drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("is-over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("is-over"));
  drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("is-over"); take(e.dataTransfer.files); });

  return {
    element,
    get files() { return files; },
    /** Đặt sẵn danh sách tệp (ví dụ khi người dùng kéo thả vào khối bên ngoài). */
    setFiles(list) { take(list); },
    clear() { files = []; input.value = ""; names.textContent = t("files.none"); error.hidden = true; },
  };
}
