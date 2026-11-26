// Phần tính toán thuần của cây mã chi phí (không đụng DOM, nên chạy được bằng `node --test`).
// Dữ liệu vào: danh sách phẳng nút từ API `{ id, code, name, level, parent_id, effective_active, context_only, ... }`.

/** Bỏ dấu tiếng Việt, đổi chữ thường: "Vật tư" khớp "vat tu". */
export const fold = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "d").toLowerCase();

export function buildIndex(nodes) {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const children = new Map();
  for (const n of nodes) {
    const key = byId.has(n.parent_id) ? n.parent_id : null;   // cha không có trong danh sách (ví dụ bị ẩn) thì coi như gốc
    if (!children.has(key)) children.set(key, []);
    children.get(key).push(n);
  }
  return { byId, children };
}

/** Các tổ tiên từ nút cha lên gốc. */
export function ancestorIds(byId, id) {
  const out = [];
  let cur = byId.get(id)?.parent_id;
  const guard = new Set([id]);
  while (cur != null && byId.has(cur) && !guard.has(cur)) {
    out.push(cur);
    guard.add(cur);
    cur = byId.get(cur).parent_id;
  }
  return out;
}

/** Đường dẫn dạng "30 › 30.01 › 30.01.01" (chỉ gồm mã) để hiện ở khổ hẹp. */
export function pathText(byId, id) {
  const chain = [...ancestorIds(byId, id)].reverse().map((a) => byId.get(a).code);
  chain.push(byId.get(id).code);
  return chain.join(" › ");
}

/** Nút khớp từ khoá (mọi từ đều có trong mã hoặc tên, không phân biệt dấu và hoa thường). */
export function matches(node, query) {
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (!words.length) return true;
  const hay = fold(`${node.code} ${node.name}`);
  return words.every((w) => hay.includes(w));
}

/**
 * Các dòng đang hiện, theo thứ tự cha trước con.
 *  - expanded: Set id các nút đang mở.
 *  - query: khi có từ khoá, chỉ hiện nút khớp và tổ tiên của chúng; các tổ tiên đó tự mở.
 *  - showInactive: false thì ẩn nút không còn "đang dùng thật" (ngừng dùng cả nhánh).
 */
export function visibleRows(nodes, { expanded = new Set(), query = "", showInactive = true } = {}) {
  const { byId, children } = buildIndex(nodes);
  const q = query.trim();
  let keep = null;
  const forced = new Set();
  if (q) {
    keep = new Set();
    for (const n of nodes) {
      if (!matches(n, q)) continue;
      if (!showInactive && n.effective_active === false && !n.context_only) continue;
      keep.add(n.id);
      for (const a of ancestorIds(byId, n.id)) { keep.add(a); forced.add(a); }
    }
  }
  const rows = [];
  const walk = (parentId) => {
    for (const node of children.get(parentId) || []) {
      if (keep && !keep.has(node.id)) continue;
      if (!keep && !showInactive && node.effective_active === false && !node.context_only) continue;
      const kids = (children.get(node.id) || []).filter((k) => {
        if (keep) return keep.has(k.id);
        return showInactive || k.effective_active !== false || k.context_only;
      });
      const hasChildren = kids.length > 0;
      const isOpen = hasChildren && (expanded.has(node.id) || forced.has(node.id));
      rows.push({ node, level: node.level, hasChildren, expanded: isOpen });
      if (isOpen) walk(node.id);
    }
  };
  walk(null);
  return rows;
}

/** Vị trí của nút trong danh sách hàng đang hiện (để di chuyển tiêu điểm bằng phím mũi tên). */
export function indexOfRow(rows, id) {
  return rows.findIndex((r) => r.node.id === id);
}
