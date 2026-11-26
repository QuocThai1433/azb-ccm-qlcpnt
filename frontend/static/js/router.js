// Định tuyến bằng phần sau dấu # của địa chỉ, ví dụ "#/thung-rac?project=3".
// Mỗi trang là một module riêng, chỉ nạp khi bấm vào, có `export async function render(ctx)` trả về phần tử để hiện.
import { mount } from "./dom.js";
import { errorState, loadingState } from "./ui/states.js";
import { t } from "./texts.js";

export function parseHash(hash = window.location.hash) {
  const raw = (hash || "").replace(/^#/, "") || "/trang-chu";
  const [path, queryString = ""] = raw.split("?");
  return { path: path || "/trang-chu", query: Object.fromEntries(new URLSearchParams(queryString)) };
}

export function link(path, query) {
  const qs = query ? `?${new URLSearchParams(query)}` : "";
  return `#${path}${qs}`;
}

export function startRouter(outlet, routes, { onRoute } = {}) {
  let token = 0;

  async function resolve() {
    const current = ++token;
    const { path, query } = parseHash();
    const route = routes.find((r) => r.path === path);
    onRoute?.({ path, query, route });
    mount(outlet, loadingState());
    try {
      if (!route) {
        const states = await import("./ui/states.js");
        if (current === token) mount(outlet, states.emptyState({ title: t("errors.notFound"), hint: t("errors.notFoundHint"), actionLabel: t("errors.home"), onAction: () => { window.location.hash = "#/trang-chu"; } }));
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

  window.addEventListener("hashchange", resolve);
  resolve();
  return { reload: resolve };
}
