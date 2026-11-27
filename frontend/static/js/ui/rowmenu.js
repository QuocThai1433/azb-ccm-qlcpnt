// Nút "⋯" mở menu thao tác phụ của một dòng bảng (dùng lại kiểu .dd-menu/.dd-opt của ô chọn).
// Menu gắn vào <body> với position: fixed nên không bị bảng cuộn ngang cắt.
import { h, icon } from "../dom.js";
import { t } from "../texts.js";

let closeOpen = null;   // chỉ một menu mở một lúc

/** items: [{ label, onClick, danger? }] → trả về nút "⋯". */
export function rowMenu(items) {
  const btn = h("button", { type: "button", class: "cb-btn sm icon-only", "aria-haspopup": "menu", "aria-expanded": "false", "aria-label": t("common.moreActions"), title: t("common.moreActions") }, icon("more", 16));
  const menu = h("div", { class: "dd-menu row-menu", role: "menu" },
    ...items.map((it) => h("button", { type: "button", role: "menuitem", class: "dd-opt", onclick: () => { close(); it.onClick(); } }, h("span", {}, it.label))));
  const onDoc = (e) => { if (!menu.contains(e.target) && !btn.contains(e.target)) close(); };
  const onScroll = (e) => { if (!menu.contains(e.target)) close(); };
  function close() {
    menu.classList.remove("open");
    btn.setAttribute("aria-expanded", "false");
    document.removeEventListener("pointerdown", onDoc, true);
    window.removeEventListener("resize", close);
    window.removeEventListener("scroll", onScroll, true);
    menu.remove();
    if (closeOpen === close) closeOpen = null;
  }
  function open() {
    closeOpen?.();
    document.body.append(menu);
    const r = btn.getBoundingClientRect();
    const width = Math.max(menu.scrollWidth, 180);
    menu.style.minWidth = `${width}px`;
    menu.style.left = `${Math.max(8, Math.min(r.right - width, window.innerWidth - width - 8))}px`;
    const up = window.innerHeight - r.bottom < menu.scrollHeight + 16 && r.top > menu.scrollHeight + 16;
    if (up) { menu.style.top = "auto"; menu.style.bottom = `${window.innerHeight - r.top + 6}px`; }
    else { menu.style.bottom = "auto"; menu.style.top = `${r.bottom + 6}px`; }
    menu.classList.add("open");
    btn.setAttribute("aria-expanded", "true");
    document.addEventListener("pointerdown", onDoc, true);
    window.addEventListener("resize", close);
    window.addEventListener("scroll", onScroll, true);
    closeOpen = close;
    menu.querySelector(".dd-opt")?.focus({ preventScroll: true });
  }
  btn.onclick = () => (menu.classList.contains("open") ? close() : open());
  btn.onkeydown = (e) => { if (e.key === "ArrowDown") { e.preventDefault(); open(); } };
  menu.onkeydown = (e) => {
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); btn.focus(); return; }
    if (e.key === "Tab") { close(); return; }
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const opts = [...menu.querySelectorAll(".dd-opt")];
    const i = opts.indexOf(document.activeElement);
    opts[(i + (e.key === "ArrowDown" ? 1 : -1) + opts.length) % opts.length].focus();
  };
  return btn;
}
