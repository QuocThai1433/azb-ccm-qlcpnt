// Công tắc "Dự án này | Tất cả dự án" ở đầu mỗi trang bước B0 đến B7 và NCR (spec 021 việc A).
// Lựa chọn nhớ theo từng bước ở trình duyệt (`ccm.xscope.<bước>`). Chế độ "Tất cả dự án" không cần dự án đang chọn.
import { h } from "../dom.js";
import { navigate } from "../router.js";
import { t } from "../texts.js";

const KEY = (step) => `ccm.xscope.${step}`;

export function scopeMode(step) {
  try { return localStorage.getItem(KEY(step)) === "all" ? "all" : "self"; } catch (error) { return "self"; }
}

export function setScopeMode(step, mode) {
  try { localStorage.setItem(KEY(step), mode === "all" ? "all" : "self"); } catch (error) { /* trình duyệt chặn lưu: vẫn chạy, chỉ không nhớ */ }
}

/** Thanh chọn kiểu hai nút (cùng kiểu nút đổi cách xem ở khối tiến độ). Đổi chế độ thì vẽ lại trang bằng bộ định tuyến. */
export function scopeToggle(step) {
  const mode = scopeMode(step);
  const pick = (m) => () => {
    if (m === mode) return;
    setScopeMode(step, m);
    navigate(window.location.pathname + window.location.search, { replace: true });
  };
  const btn = (m, label) => h("button", { type: "button", class: `cb-btn sm${m === mode ? " primary" : ""}`, "aria-pressed": String(m === mode), onclick: pick(m) }, label);
  return h("div", { class: "xv-scope row", role: "group", "aria-label": t("cross.scopeLabel") }, btn("self", t("cross.scopeOne")), btn("all", t("cross.scopeAll")));
}

/** Dùng ở đầu `render()` của trang bước: thêm công tắc vào `root`; trả true nếu đang ở chế độ "Tất cả dự án"
 *  (khi đó danh sách gộp đã được gắn vào `root` và trang gọi chỉ việc `return root`). Mã danh sách chỉ nạp khi cần. */
export async function scopeEntry(step, root) {
  root.append(scopeToggle(step));
  if (scopeMode(step) !== "all") return false;
  const { crossPage } = await import("./cross-view.js");
  root.append(crossPage(step));
  return true;
}
