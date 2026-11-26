// Ô chọn đồng nhất toàn app: tự thay <select> gốc của trình duyệt bằng menu tự vẽ (skill ui-controls).
// - Cứ viết <select> bình thường; initSelects() tự thay cho mọi <select> (kể cả tạo sau bằng code, trong hộp thoại).
// - <select> gốc vẫn nằm trong DOM (ẩn) nên FormData, sel.value, sự kiện "change" chạy như cũ.
// - Gán sel.value hoặc đổi <option> bằng code thì nhãn tự cập nhật.
// - Không muốn thay: thêm data-native. Muốn có ô tìm: data-search (tự bật khi hơn 8 mục).
// Viết lại cho CCM từ tài sản của skill ui-controls: bo 4px, token màu của dự án, chữ qua texts.js.
import { esc } from "../dom.js";
import { t } from "../texts.js";

const fold = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").toLowerCase();
const words = (s) => fold(s).split(/[^a-z0-9]+/).filter(Boolean);
const matchWords = (q, text) => { const have = words(text); return words(q).every((w) => have.some((x) => x.startsWith(w))); };
const valueDescriptor = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value");
const indexDescriptor = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "selectedIndex");
let closeOpenMenu = null;   // chỉ một menu mở một lúc

export function enhanceSelect(sel, opts = {}) {
  if (sel._dd) { if (opts.searchable != null) sel._dd.setSearchable(opts.searchable); return sel._dd; }
  if (sel.multiple || sel.size > 1 || sel.hasAttribute("data-native") || sel.closest(".dd")) return null;

  let searchable = opts.searchable ?? sel.hasAttribute("data-search");
  const wrap = document.createElement("div");
  wrap.className = "dd dd-block";
  sel.before(wrap);
  wrap.append(sel);
  sel.classList.add("dd-native");
  sel.tabIndex = -1;

  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "dd-btn";
  btn.setAttribute("aria-haspopup", "listbox");
  btn.setAttribute("aria-expanded", "false");
  const label = sel.getAttribute("aria-label") || sel.closest("label")?.querySelector("span")?.textContent;
  if (label) btn.setAttribute("aria-label", label);

  const menu = document.createElement("div");
  menu.className = "dd-menu";
  menu.setAttribute("role", "listbox");
  const search = document.createElement("input");
  search.className = "dd-search";
  search.placeholder = t("common.searchHint");
  search.autocomplete = "off";
  const list = document.createElement("div");
  list.className = "dd-list";
  menu.append(search, list);
  wrap.append(btn, menu);

  const visible = () => [...sel.options].filter((o) => !o.hidden);
  const paint = () => {
    const q = search.value.trim();
    const shown = visible().filter((o) => !q || matchWords(q, o.textContent));
    list.innerHTML = shown.length
      ? shown.map((o) => `<button type="button" role="option" class="dd-opt${o.value === sel.value ? " sel" : ""}" aria-selected="${o.value === sel.value}" data-v="${esc(o.value)}"${o.disabled ? " disabled" : ""}><span>${esc(o.textContent)}</span><svg class="dd-ck" viewBox="0 0 14 11" width="13" height="10" aria-hidden="true"><path d="M1 5.5l4 4 8-8.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>`).join("")
      : `<div class="dd-empty">${esc(t("common.noResults"))}</div>`;
  };
  const sync = () => {
    const current = sel.selectedOptions[0];
    btn.textContent = current ? current.textContent : "";
    // Tên của nút gồm cả nhãn lẫn giá trị đang chọn, để trình đọc màn hình đọc "Dự án: HN-01" chứ không chỉ "Dự án".
    if (label) btn.setAttribute("aria-label", `${label.trim()}: ${btn.textContent}`);
    btn.classList.toggle("active", !!sel.value);
    btn.classList.toggle("dd-placeholder", !sel.value);
    btn.disabled = sel.disabled;
    search.hidden = !(searchable || visible().length > 8);
    paint();
  };
  // Menu dùng position: fixed nên không bị hộp thoại hoặc bảng cuộn cắt; tự lật lên khi hết chỗ phía dưới.
  const place = () => {
    const rect = btn.getBoundingClientRect();
    const width = Math.max(rect.width, 200);
    const left = Math.max(8, Math.min(rect.left, window.innerWidth - width - 8));
    const below = window.innerHeight - rect.bottom - 12;
    const above = rect.top - 12;
    const height = Math.min(menu.scrollHeight, 340);
    const up = below < Math.min(height, 220) && above > below;
    menu.style.left = `${left}px`;
    menu.style.minWidth = `${width}px`;
    menu.style.maxHeight = `${Math.max(140, Math.min(340, up ? above : below))}px`;
    if (up) { menu.style.top = "auto"; menu.style.bottom = `${window.innerHeight - rect.top + 6}px`; }
    else { menu.style.bottom = "auto"; menu.style.top = `${rect.bottom + 6}px`; }
  };
  const onDocPointer = (e) => { if (!wrap.contains(e.target)) close(); };
  const onScroll = (e) => { if (!menu.contains(e.target)) close(); };
  function close() {
    wrap.classList.remove("open");
    btn.setAttribute("aria-expanded", "false");
    document.removeEventListener("pointerdown", onDocPointer, true);
    window.removeEventListener("resize", close);
    window.removeEventListener("scroll", onScroll, true);
    if (closeOpenMenu === close) closeOpenMenu = null;
  }
  function open() {
    if (btn.disabled) return;
    closeOpenMenu?.();
    search.value = "";
    sync();
    wrap.classList.add("open");
    btn.setAttribute("aria-expanded", "true");
    place();
    document.addEventListener("pointerdown", onDocPointer, true);
    window.addEventListener("resize", close);
    window.addEventListener("scroll", onScroll, true);
    closeOpenMenu = close;
    if (!search.hidden) search.focus({ preventScroll: true });
    else (list.querySelector(".sel") || list.querySelector(".dd-opt"))?.focus({ preventScroll: true });
    list.querySelector(".sel")?.scrollIntoView({ block: "nearest" });
  }
  const choose = (v) => {
    const changed = sel.value !== v;
    valueDescriptor.set.call(sel, v);
    close();
    sync();
    btn.focus({ preventScroll: true });
    if (changed) {
      sel.dispatchEvent(new Event("input", { bubbles: true }));
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    }
  };

  btn.onclick = () => (wrap.classList.contains("open") ? close() : open());
  btn.onkeydown = (e) => { if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); open(); } };
  search.oninput = () => { paint(); place(); };
  list.onclick = (e) => { const o = e.target.closest(".dd-opt"); if (o && !o.disabled) choose(o.dataset.v); };
  wrap.onkeydown = (e) => {
    if (!wrap.classList.contains("open")) return;
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); btn.focus(); return; }   // chỉ đóng menu, không đóng luôn hộp thoại
    if (e.key === "Tab") { close(); return; }
    const items = [...list.querySelectorAll(".dd-opt:not([disabled])")];
    if (e.key === "Enter" && e.target === search) { e.preventDefault(); items[0]?.click(); return; }
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const i = items.indexOf(document.activeElement);
    const next = e.key === "ArrowDown" ? i + 1 : i - 1;
    (items[(next + items.length) % items.length] || items[0])?.focus();
  };

  // Mã gán sel.value / selectedIndex, đổi <option> hoặc disabled thì nhãn tự theo.
  Object.defineProperty(sel, "value", { configurable: true, get() { return valueDescriptor.get.call(this); }, set(v) { valueDescriptor.set.call(this, v); sync(); } });
  Object.defineProperty(sel, "selectedIndex", { configurable: true, get() { return indexDescriptor.get.call(this); }, set(v) { indexDescriptor.set.call(this, v); sync(); } });
  sel.addEventListener("change", sync);
  new MutationObserver(sync).observe(sel, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["disabled", "selected", "hidden"] });
  sel.form?.addEventListener("reset", () => setTimeout(sync));
  sync();
  sel._dd = { sync, setSearchable(v) { searchable = !!v; sync(); } };
  return sel._dd;
}

function scan(root) {
  if (!root || root.nodeType !== 1) return;
  if (root.matches?.("select")) enhanceSelect(root);
  root.querySelectorAll?.("select").forEach((s) => enhanceSelect(s));
}

/** Bật cho mọi <select> hiện có và mọi <select> được thêm vào trang sau này. Gọi một lần khi khởi động trang. */
export function initSelects() {
  scan(document.body);
  new MutationObserver((records) => records.forEach((r) => r.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true });
}
