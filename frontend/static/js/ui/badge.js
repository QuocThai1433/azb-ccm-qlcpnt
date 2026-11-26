// Nhãn trạng thái. Luôn có chữ và biểu tượng, không chỉ dựa vào màu (người mù màu vẫn phân biệt được).
import { h, icon } from "../dom.js";

const ICON_BY_KIND = { ok: "check", warn: "alert", bad: "alert", info: "info", neutral: "info" };

/** kind: "ok" | "warn" | "bad" | "info" | "neutral" */
export function badge(kind, text) {
  return h("span", { class: `cb-badge ${kind}` }, icon(ICON_BY_KIND[kind] || "info", 13), text);
}
