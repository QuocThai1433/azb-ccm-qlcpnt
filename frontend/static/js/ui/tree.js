// Cây mã chi phí (WAI-ARIA tree) dùng bàn phím được: ↑ ↓ di chuyển, → mở nhánh hoặc xuống nút con, ← thu nhánh hoặc lên nút cha,
// Home / End về đầu và cuối, Enter hoặc Space chọn. Dựng bằng DOM qua h(), không ghép chuỗi HTML. Danh sách phẳng có aria-level.
//   const tree = createTree({ label: "Cây mã chi phí", onSelect: (node) => ... });
//   container.append(tree.element);  tree.setNodes(nodes);  tree.setQuery("xi mang");  tree.select(id);
import { h } from "../dom.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { buildIndex, indexOfRow, pathText, visibleRows } from "./tree-model.js";

export function createTree({ label, onSelect = null } = {}) {
  const element = h("div", { class: "tree", role: "tree", "aria-label": label });
  let nodes = [];
  let expanded = new Set();
  let selectedId = null;
  let focusedId = null;
  let query = "";
  let showInactive = true;
  let rows = [];

  function badges(node) {
    const items = [];
    if (node.context_only) items.push(h("span", { class: "tree-tag muted" }, t("codes.contextOnly")));
    else if (node.is_active === false) items.push(badge("neutral", t("codes.inactive")));
    else if (node.effective_active === false) items.push(badge("neutral", t("codes.inactiveBranch")));
    if (node.is_custom) items.push(badge("info", t("codes.custom")));
    return items;
  }

  function paint(keepFocus = false) {
    const index = buildIndex(nodes).byId;
    rows = visibleRows(nodes, { expanded, query, showInactive });
    if (focusedId == null || !rows.some((r) => r.node.id === focusedId)) focusedId = (rows.find((r) => r.node.id === selectedId) || rows[0])?.node.id ?? null;
    element.replaceChildren(...rows.map((row) => {
      const { node } = row;
      const isSelected = node.id === selectedId;
      const el = h(
        "div",
        {
          class: `tree-row lv${node.level}${isSelected ? " is-selected" : ""}${node.context_only ? " is-context" : ""}${node.effective_active === false && !node.context_only ? " is-inactive" : ""}`,
          role: "treeitem", id: `tree-${node.id}`, "aria-level": node.level, "aria-selected": String(isSelected),
          "aria-expanded": row.hasChildren ? String(row.expanded) : null, "aria-disabled": node.context_only ? "true" : null,
          tabindex: node.id === focusedId ? "0" : "-1", dataset: { id: String(node.id) },
          title: node.context_only ? t("codes.contextHint") : null,
        },
        h("span", { class: "tree-caret", "aria-hidden": "true", dataset: { toggle: "1" } }, row.hasChildren ? (row.expanded ? "▾" : "▸") : ""),
        h("span", { class: "tree-main" },
          h("span", { class: "tree-code" }, node.code),
          h("span", { class: "tree-name" }, node.name),
          h("span", { class: "tree-badges" }, ...badges(node)),
          node.level >= 3 ? h("span", { class: "tree-path" }, pathText(index, node.id)) : null),
      );
      return el;
    }));
    if (keepFocus) element.querySelector(`#tree-${CSS.escape(String(focusedId))}`)?.focus({ preventScroll: false });
  }

  function toggle(id, open) {
    const row = rows.find((r) => r.node.id === id);
    if (!row || !row.hasChildren) return;
    const next = open ?? !row.expanded;
    if (next) expanded.add(id); else expanded.delete(id);
    paint(true);
  }

  function choose(id) {
    const node = nodes.find((n) => n.id === id);
    if (!node) return;
    focusedId = id;
    if (node.context_only) { toggle(id); return; }        // nút chỉ làm đường dẫn: bấm chỉ để mở hoặc thu nhánh
    selectedId = id;
    paint(true);
    onSelect?.(node);
  }

  function move(delta) {
    const i = indexOfRow(rows, focusedId);
    const next = rows[Math.max(0, Math.min(rows.length - 1, i + delta))];
    if (next) { focusedId = next.node.id; paint(true); }
  }

  element.addEventListener("click", (e) => {
    const row = e.target.closest(".tree-row");
    if (!row) return;
    const id = Number(row.dataset.id);
    if (e.target.closest("[data-toggle]")) { focusedId = id; toggle(id); return; }
    choose(id);
  });

  element.addEventListener("keydown", (e) => {
    const row = rows.find((r) => r.node.id === focusedId);
    if (!row) return;
    switch (e.key) {
      case "ArrowDown": e.preventDefault(); move(1); break;
      case "ArrowUp": e.preventDefault(); move(-1); break;
      case "Home": e.preventDefault(); move(-rows.length); break;
      case "End": e.preventDefault(); move(rows.length); break;
      case "ArrowRight":
        e.preventDefault();
        if (row.hasChildren && !row.expanded) toggle(row.node.id, true); else if (row.hasChildren) move(1);
        break;
      case "ArrowLeft":
        e.preventDefault();
        if (row.hasChildren && row.expanded) { toggle(row.node.id, false); break; }
        if (row.node.parent_id != null && rows.some((r) => r.node.id === row.node.parent_id)) { focusedId = row.node.parent_id; paint(true); }
        break;
      case "Enter": case " ": e.preventDefault(); choose(row.node.id); break;
      default: break;
    }
  });

  return {
    element,
    /** Nạp danh sách nút mới. Giữ nguyên nhánh đang mở và nút đang chọn nếu còn tồn tại. */
    setNodes(next) {
      nodes = next;
      if (selectedId != null && !nodes.some((n) => n.id === selectedId && !n.context_only)) selectedId = null;
      paint();
    },
    setQuery(value) { query = value || ""; paint(); },
    setShowInactive(value) { showInactive = !!value; paint(); },
    select(id) {
      const index = buildIndex(nodes).byId;
      let cur = index.get(id)?.parent_id;
      while (cur != null && index.has(cur)) { expanded.add(cur); cur = index.get(cur).parent_id; }   // mở các nhánh cha để thấy nút
      selectedId = id;
      focusedId = id;
      paint();
    },
    get selectedId() { return selectedId; },
    expandLevel1() { for (const n of nodes) if (n.level === 1) expanded.add(n.id); paint(); },
  };
}
