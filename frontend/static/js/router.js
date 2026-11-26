// Định tuyến bằng đường dẫn thật của địa chỉ (History API), ví dụ "/thung-rac?project=3", không dùng dấu #.
// Máy chủ trả cùng một index.html cho mọi đường dẫn giao diện (xem backend/app.py).
// Mỗi trang là một module riêng, chỉ nạp khi bấm vào, có `export async function render(ctx)` trả về phần tử để hiện.
import { mount } from "./dom.js";
import { errorState, loadingState } from "./ui/states.js";
import { t } from "./texts.js";

export function parseLocation(loc = window.location) {
  const path = (loc.pathname || "/").replace(/\/+$/, "") || "/";
  return { path: path === "/" ? "/trang-chu" : path, query: Object.fromEntries(new URLSearchParams(loc.search)) };
}

export function link(path, query) {
  const qs = query ? `?${new URLSearchParams(query)}` : "";
  return `${path}${qs}`;
}

// Chuyển trang mà không tải lại; phát sự kiện để bộ định tuyến vẽ lại.
export function navigate(to, { replace = false } = {}) {
  window.history[replace ? "replaceState" : "pushState"](null, "", to);
  window.dispatchEvent(new PopStateEvent("popstate"));
}

// Chỉ nhận đường dẫn nội bộ ("/abc"), không nhận "//host" hay địa chỉ ngoài: dùng cho tham số ?next=.
export function safeInternalPath(value) {
  return typeof value === "string" && /^\/(?![/\\])/.test(value) && !value.startsWith("/api/") ? value : null;
}

export function startRouter(outlet, routes, { onRoute } = {}) {
  let token = 0;

  async function resolve() {
    const current = ++token;
    const { path, query } = parseLocation();
    const route = routes.find((r) => r.path === path);
    onRoute?.({ path, query, route });
    mount(outlet, loadingState());
    try {
      if (!route) {
        const states = await import("./ui/states.js");
        if (current === token) mount(outlet, states.emptyState({ title: t("errors.notFound"), hint: t("errors.notFoundHint"), actionLabel: t("errors.home"), onAction: () => navigate("/trang-chu") }));
        return;
      }
      const module = await route.load();
      const view = await module.render({ query, path });
      if (current === token) {
        mount(outlet, view);
        // Đổi trang: cập nhật tiêu đề tab và đưa tiêu điểm vào tiêu đề trang mới để trình đọc màn hình đọc đúng chỗ.
        const heading = outlet.querySelector("h1");
        document.title = `${heading?.textContent?.trim() || t("app.short")} – ${t("app.short")}`;
        const focusTarget = heading || outlet;
        focusTarget.tabIndex = -1;
        focusTarget.focus({ preventScroll: true });
        window.scrollTo(0, 0);
      }
    } catch (error) {
      if (current === token) mount(outlet, errorState(error, resolve));
    }
  }

  window.addEventListener("popstate", resolve);
  // Bấm liên kết nội bộ thì chuyển trang không tải lại; giữ nguyên hành vi mặc định khi mở tab mới (Ctrl/giữa chuột).
  document.addEventListener("click", (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const a = e.target.closest?.("a[href]");
    if (!a || a.target || a.hasAttribute("download")) return;
    const url = new URL(a.href, window.location.href);
    if (url.origin !== window.location.origin) return;
    const to = url.pathname + url.search;
    if (!routes.some((r) => r.path === url.pathname.replace(/\/+$/, ""))) return;   // trang khác (login.html...) tải bình thường
    e.preventDefault();
    if (to !== window.location.pathname + window.location.search) navigate(to);
  });
  resolve();
  return { reload: resolve };
}
