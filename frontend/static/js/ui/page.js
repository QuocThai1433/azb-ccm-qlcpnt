// Phần đầu trang theo azb.vn: tiêu đề in hoa đậm màu xanh, phần phụ chữ thường nghiêng nhạt ("NGƯỜI dùng").
import { h } from "../dom.js";
import { ApiError } from "../api.js";
import { t } from "../texts.js";
import { toast } from "./dialogs.js";

export function pageHead(title, titleEm = "", lead = "") {
  return h(
    "header", { class: "page-head" },
    h("h1", { class: "page-title" }, title, titleEm ? " " : "", titleEm ? h("em", {}, titleEm) : null),
    lead ? h("p", { class: "page-lead" }, lead) : null,
  );
}

export function panel(...children) {
  return h("div", { class: "panel panel-pad" }, ...children);
}

/** Báo lỗi từ API bằng thông báo nhanh: nói rõ sai gì và cách sửa. */
export function reportError(error) {
  const text = error instanceof ApiError ? error.display : t("common.unknownError");
  toast(text, { type: "error", ms: 7000 });
}

/** Gọi `fn` sau khi người dùng ngừng gõ `ms` mili giây (dùng cho ô tìm kiếm). */
export function debounce(fn, ms = 300) {
  let timer = null;
  return (...args) => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => fn(...args), ms);
  };
}
