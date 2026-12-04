// Phần thuần của màn xem gộp nhiều dự án (spec 021 việc A): không đụng DOM nên chạy được trong Node để test.

/** Trang của từng bước ở chế độ "Dự án này". */
export const STEP_PATH = {
  b0: "/du-an/b0", b1: "/du-an/b1", b2: "/du-an/b2", b3: "/du-an/b3", b4: "/du-an/b4",
  ncr: "/du-an/ncr", b5: "/du-an/b5", b6: "/du-an/b6", b7: "/du-an/b7",
};

/** Mã trạng thái của dòng để lọc, theo từng bước (nhãn chữ nằm ở texts.js nhóm cross.status). */
export const STATUS_OPTIONS = {
  b0: ["NONE", "NHAP", "DA_GUI", "DA_NHAN"],
  b1: ["NHAP", "LAY_Y_KIEN", "CHO_PM", "CHO_TGD", "DA_DUYET"],
  b2: ["NHAP", "CHO_PM", "DA_DUYET"],
  b3: ["MO", "DA_CHOT"],
  b4: ["ON", "CHU_Y", "VUOT", "NONE"],
  ncr: ["MO", "DA_GIAI_TRINH", "DONG"],
  b5: ["NHAP", "CHO_PM", "CHO_TGD", "DA_DUYET"],
  b6: ["NHAP", "CHO_PM", "DA_DUYET"],
  b7: ["NONE", "NHAP", "CHO_PM", "CHO_TGD", "DA_DUYET"],
};
/** B3 xem từng dòng có trạng thái kiểm tra khác kỳ. */
export const LINE_STATUS_OPTIONS = ["MOI", "DA_KIEM", "CAN_XEM_LAI"];

const OK = new Set(["DA_DUYET", "DA_NHAN", "DA_CHOT", "ON", "DA_KIEM"]);
const WARN = new Set(["CHO_PM", "CHO_TGD", "LAY_Y_KIEN", "DA_GUI", "CHU_Y", "DA_GIAI_TRINH", "MOI"]);
const BAD = new Set(["VUOT", "CAN_XEM_LAI"]);

/** Màu nhãn trạng thái. "MO" là NCR đang mở (cần xử lý: cam) hoặc kỳ đang mở (thông tin: xanh nhạt). Luôn kèm chữ. */
export function badgeKind(step, status) {
  if (status === "MO") return step === "ncr" ? "warn" : "info";
  if (OK.has(status)) return "ok";
  if (WARN.has(status)) return "warn";
  if (BAD.has(status)) return "bad";
  if (status === "NHAP") return "info";
  return "neutral";
}

/** Gộp trang mới vào danh sách đã có, bỏ nhóm trùng dự án (phòng khi người dùng bấm "Xem tiếp" hai lần). */
export function mergeGroups(existing, incoming) {
  const seen = new Set(existing.map((g) => g.project_id));
  return [...existing, ...incoming.filter((g) => !seen.has(g.project_id))];
}

/** Tham số gửi máy chủ từ bộ lọc; bỏ ô trống để địa chỉ ngắn gọn. */
export function buildQuery(filters, { after = "", limit = 20 } = {}) {
  const q = {};
  if (after) q.after = after;
  if (limit) q.limit = limit;
  if (filters.q?.trim()) q.q = filters.q.trim();
  if (filters.projects?.size) q.projects = [...filters.projects].sort((a, b) => a - b).join(",");
  if (filters.status) q.status = filters.status;
  if (filters.dateFrom) q.date_from = filters.dateFrom;
  if (filters.dateTo) q.date_to = filters.dateTo;
  if (filters.includeClosed) q.include_closed = "true";
  if (filters.view) q.view = filters.view;
  return q;
}

/** Mở hết hoặc thu hết: nếu mọi nhóm đang mở thì thu, ngược lại mở hết. */
export function toggleAll(open, groups) {
  const ids = groups.map((g) => g.project_id);
  return ids.length && ids.every((id) => open.has(id)) ? new Set() : new Set(ids);
}

/** Có bộ lọc nào đang bật không (để hiện nút "Bỏ lọc" và chọn câu trả lời rỗng đúng). */
export function hasFilter(filters) {
  return Boolean(filters.q?.trim() || filters.projects?.size || filters.status || filters.dateFrom || filters.dateTo || filters.includeClosed);
}

// ---- Lưới ghi chi phí nhiều dự án (cross-entry.js)
export const MAX_ROWS = 200;

/** Dự án chọn được: đang Thực hiện và người này có việc làm ở B3 (máy chủ vẫn kiểm lại từng dòng). */
export function enterableProjects(projects) {
  return projects.filter((p) => p.status === "THUC_HIEN" && p.step_access?.B3 === "edit");
}

/** Dòng nào được coi là "đã nhập": có bất kỳ giá trị nào ngoài dự án/ngày/loại mặc định. Dòng trống bị bỏ qua khi gửi. */
export function isBlankRow(r) {
  return !r.project_code_id && !r.amount && !r.doc_no && !r.party && !r.work_days;
}

/** Ghép lỗi của máy chủ (index theo dòng đã gửi) về chỉ số dòng trên lưới. */
export function mapIndexes(sentFrom, items) {
  const out = new Map();
  for (const it of items) out.set(sentFrom[it.index], it);
  return out;
}


// ---- Duyệt/trả lại hàng loạt (spec 022 việc B). Máy chủ gửi `actions` cho từng dòng: [{key, ok, why}].
/** Các bước có hành động hàng loạt trên danh sách gộp. */
export const BULK_STEPS = new Set(["b0", "b1", "b2", "b3", "b5", "b7"]);
const NEGATIVE = new Set(["reject", "return"]);
export const MAX_BULK = 100;

/** Dòng có hành động chờ xử lý nhưng người xem không làm được (hiện mờ, kèm lý do). */
export function isDimmed(row) {
  return Boolean(row.actions?.length) && !row.actions.some((a) => a.ok);
}

/** Lý do dòng không chọn được (để hiện ở `title`), hoặc "" nếu chọn được hoặc dòng không có hành động. */
export function whyNot(row) {
  return isDimmed(row) ? (row.actions.find((a) => a.why)?.why || "") : "";
}

export function approveKey(row) {
  return row.actions?.find((a) => a.ok && !NEGATIVE.has(a.key))?.key ?? null;
}

export function negativeKey(row) {
  return row.actions?.find((a) => a.ok && NEGATIVE.has(a.key))?.key ?? null;
}

/** Dòng được tích: chỉ khi có ít nhất một hành động làm được. */
export function selectable(row) {
  return Boolean(row.actions?.some((a) => a.ok));
}

/** Khoá chọn duy nhất của một dòng trong trang gộp. */
export function selKey(projectId, row) {
  return `${projectId}:${row.key}`;
}

/** Tổng hợp các dòng đang chọn: số dòng, số dự án, hành động duyệt chung và hành động trả lại chung.
 *  `approve`/`negative` là khoá hành động nếu mọi dòng cùng khoá, "mixed" nếu khác nhau, null nếu không dòng nào có. */
export function summarize(entries) {
  const pick = (fn) => {
    const keys = new Set(entries.map((e) => fn(e.row)));
    if (keys.size === 0 || (keys.size === 1 && keys.has(null))) return null;
    return keys.size === 1 ? [...keys][0] : "mixed";
  };
  return { n: entries.length, projects: new Set(entries.map((e) => e.projectId)).size, approve: pick(approveKey), negative: pick(negativeKey) };
}

/** Bước không đảo ngược phải gõ lại số dòng: duyệt cuối quyết toán (đóng dự án), chốt kỳ. */
export function needsTypedCount(step, key) {
  return (step === "b7" && key === "approve_final") || (step === "b3" && key === "close_period");
}

/** Phần thân gửi máy chủ từ các dòng đã chọn. */
export function bulkItems(entries) {
  return entries.map((e) => ({ project_id: e.projectId, object_id: e.row.obj ?? null }));
}

/** Chọn mọi dòng đủ điều kiện (có hành động duyệt làm được) trong các nhóm đã nạp; tối đa MAX_BULK. */
export function eligibleEntries(groups) {
  const out = [];
  for (const g of groups) {
    for (const row of g.rows) {
      if (approveKey(row) && out.length < MAX_BULK) out.push({ projectId: g.project_id, code: g.code, name: g.name, row });
    }
  }
  return out;
}
