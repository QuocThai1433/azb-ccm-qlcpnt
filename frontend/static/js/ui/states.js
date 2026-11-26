// Trạng thái rỗng, đang tải, lỗi. Chữ viết theo skill design:ux-copy: nói đây là gì, vì sao trống, bắt đầu thế nào.
import { h, icon } from "../dom.js";
import { t } from "../texts.js";

export function loadingState(message = t("common.loading")) {
  return h("div", { class: "cb-state", role: "status" }, h("div", { class: "cb-spinner", "aria-hidden": "true" }), h("p", {}, message));
}

export function emptyState({ title, hint = "", actionLabel = "", onAction = null, iconName = "inbox" }) {
  return h(
    "div", { class: "cb-state" },
    icon(iconName, 40),
    h("p", { class: "title" }, title),
    hint ? h("p", { class: "hint" }, hint) : null,
    actionLabel && onAction ? h("button", { type: "button", class: "cb-btn primary", onclick: onAction }, actionLabel) : null,
  );
}

/** Lỗi tải trang: câu rõ ràng theo mã lỗi, kèm nút thử lại. */
export function errorState(error, onRetry = null) {
  let title = t("common.loadError");
  let hint = "";
  if (error?.status === 403) { title = t("errors.forbidden"); hint = t("errors.forbiddenHint"); }
  else if (error?.status === 404) { title = t("errors.notFound"); hint = t("errors.notFoundHint"); }
  else if (error?.message) { title = error.message; hint = error.howToFix || ""; }
  const retry = error?.status === 403 || error?.status === 404 ? null : onRetry;
  return h(
    "div", { class: "cb-state error", role: "alert" },
    icon("alert", 40),
    h("p", { class: "title" }, title),
    hint ? h("p", { class: "hint" }, hint) : null,
    retry ? h("button", { type: "button", class: "cb-btn", onclick: retry }, t("common.retry")) : null,
  );
}
