// Cây nhóm bên trái của Danh mục đối tượng và Danh mục công việc (kiểu Bravo): bấm nhóm để lọc bảng bên phải.
// nodes: [{ code, name, parent, count }] (phẳng, theo thứ tự hiển thị). Nhóm cấp sâu mặc định gập; bấm mũi tên để mở.
import { h } from "../dom.js";

export function groupTree({ nodes, rootLabel, rootCount, onSelect, extra = [], openDepth = 1, label, selected: initial = "" }) {
  const kids = new Map();
  for (const n of nodes) {
    const key = n.parent && nodes.some((x) => x.code === n.parent) ? n.parent : "";
    if (!kids.has(key)) kids.set(key, []);
    kids.get(key).push(n);
  }
  const open = new Set();
  // Mở sẵn đường đi tới nhóm đang chọn.
  for (let c = nodes.find((n) => n.code === initial)?.parent; c; c = nodes.find((n) => n.code === c)?.parent) open.add(c);
  const markOpen = (parent, depth) => { for (const n of kids.get(parent) || []) { if (depth < openDepth) open.add(n.code); markOpen(n.code, depth + 1); } };
  markOpen("", 0);
  let selected = initial;
  const box = h("div", { class: "tree", role: "tree", "aria-label": label });

  function row(code, name, count, depth, hasKids) {
    const isOpen = open.has(code);
    const caret = h("span", { class: "tree-caret", "aria-hidden": "true" }, hasKids ? (isOpen ? "▾" : "▸") : "");
    const el = h("div", {
      class: `tree-row lv${Math.min(depth + 1, 5)}${selected === code ? " is-selected" : ""}`, role: "treeitem", tabindex: "0",
      "aria-selected": String(selected === code), ...(hasKids ? { "aria-expanded": String(isOpen) } : {}),
    },
    caret, h("span", { class: "tree-main" }, h("span", { class: "tree-name" }, name), h("span", { class: "cell-sub" }, `(${count})`)));
    const pick = () => { selected = code; paint(); onSelect(code); };
    el.addEventListener("click", (e) => {
      if (hasKids && e.target === caret) { isOpen ? open.delete(code) : open.add(code); paint(); return; }
      if (hasKids && !isOpen) open.add(code);
      pick();
    });
    el.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); }
      else if (hasKids && e.key === "ArrowRight") { open.add(code); paint(); }
      else if (hasKids && e.key === "ArrowLeft") { open.delete(code); paint(); }
    });
    return el;
  }

  function walk(parent, depth, out) {
    for (const n of kids.get(parent) || []) {
      const hasKids = (kids.get(n.code) || []).length > 0;
      out.push(row(n.code, n.name, n.count, depth, hasKids));
      if (hasKids && open.has(n.code)) walk(n.code, depth + 1, out);
    }
  }

  function paint() {
    const rows = [row("", rootLabel, rootCount, 0, false)];
    walk("", 0, rows);
    for (const e of extra) rows.push(row(e.code, e.name, e.count, 0, false));
    box.replaceChildren(...rows);
  }
  paint();
  return box;
}
