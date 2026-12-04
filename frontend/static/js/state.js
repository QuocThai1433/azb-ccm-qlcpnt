// Trạng thái dùng chung của giao diện: người đang đăng nhập, mã CSRF, danh sách dự án, dự án đang chọn.

const PROJECT_KEY = "ccm.project";
const listeners = new Set();

export const state = {
  user: null,        // thông tin người đang đăng nhập (từ /api/auth/me)
  csrf: null,        // mã CSRF của phiên, gửi kèm mọi yêu cầu ghi
  isAdmin: false,    // có vai trò quản trị hệ thống
  canViewAudit: false,
  canEditCatalog: false,   // sửa danh mục mã chuẩn (QT, TP/NV của P.CCM)
  canViewLibrary: false,   // xem thư viện mẫu (spec 012)
  canEditLibrary: false,   // tạo thư mục, tải file lên, xoá (QT, DT, phòng CCM)
  canViewQltc: false,      // xem đối tác, danh mục, quy trình duyệt (spec 013)
  canViewReport: false,    // báo cáo hợp đồng (profit.view, spec 019)
  canViewCashflow: false,  // xem dòng tiền của dự án (cashflow.view, spec 023)
  canEditQltc: false,      // sửa đối tác, danh mục
  canConfigApproval: false, // sửa quy trình duyệt
  inboxCount: 0,
  projects: [],      // dự án người này thấy
  projectId: null,   // dự án đang chọn ở thanh dự án
};

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function notify() {
  for (const fn of listeners) fn(state);
}

export function currentProject() {
  return state.projects.find((p) => p.id === state.projectId) || null;
}

/** Chọn dự án và nhớ cho lần sau. Bộ nhớ trình duyệt có thể bị chặn nên bọc try/catch và vẫn chạy bình thường khi không lưu được. */
export function setProject(id) {
  state.projectId = id;
  try {
    if (id == null) localStorage.removeItem(PROJECT_KEY);
    else localStorage.setItem(PROJECT_KEY, String(id));
  } catch { /* không lưu được thì thôi */ }
  notify();
}

export function restoreProject() {
  let saved = null;
  try { saved = Number(localStorage.getItem(PROJECT_KEY)) || null; } catch { /* bỏ qua */ }
  const found = state.projects.find((p) => p.id === saved);
  state.projectId = found ? found.id : (state.projects[0]?.id ?? null);
}
