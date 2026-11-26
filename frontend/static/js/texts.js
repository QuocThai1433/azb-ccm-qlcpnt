// Mọi chữ hiển thị trên giao diện nằm ở đây (spec 000 mục 10): sau này dịch sang ngôn ngữ khác chỉ cần thêm một bản.
// Dùng: t("login.title") hoặc t("common.pageOf", { page: 2, pages: 5 }).
// Quy tắc viết: nút ghi động từ cụ thể; lỗi nói rõ sai gì và cách sửa; trạng thái rỗng chỉ cách bắt đầu.

export const TEXTS = {
  app: {
    name: "CCM – Quản lý chi phí nhà thầu",
    short: "CCM",
    company: "Công ty Cổ phần AZB",
    footer: "© AZB · Phần mềm CCM",
  },
  common: {
    save: "Lưu", cancel: "Huỷ", close: "Đóng", edit: "Sửa", add: "Thêm", copy: "Sao chép", copied: "Đã sao chép",
    search: "Tìm kiếm", searchHint: "Gõ để tìm…", loading: "Đang tải…", saving: "Đang lưu…", retry: "Thử lại",
    all: "Tất cả", yes: "Có", no: "Không", select: "Chọn…", none: "Chưa có",
    prev: "Trang trước", next: "Trang sau", pageOf: "Trang {page}/{pages}", totalItems: "{total} mục",
    active: "Đang hoạt động", inactive: "Đã vô hiệu", details: "Chi tiết",
    required: "Ô này là bắt buộc.",
    networkError: "Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại.",
    unknownError: "Có lỗi xảy ra. Hãy thử lại, nếu vẫn lỗi thì báo quản trị viên.",
    loadError: "Không tải được nội dung này.",
    noResults: "Không có kết quả nào khớp",
    noResultsHint: "Thử bỏ bớt bộ lọc hoặc đổi từ khoá tìm kiếm.",
    skipToContent: "Bỏ qua, đến nội dung chính",
  },
  files: {
    choose: "Chọn tệp", none: "Chưa chọn tệp", dropHint: "hoặc kéo thả tệp vào đây",
    badType: "Tệp “{name}” có loại không được nhận. Chỉ nhận: {types}.",
    tooBig: "Tệp “{name}” lớn hơn {mb} MB. Hãy chọn tệp nhỏ hơn hoặc chia nhỏ tệp.",
  },
  session: {
    expiredTitle: "Phiên làm việc đã hết hạn",
    expiredMsg: "Hệ thống đã đăng xuất bạn để bảo vệ dữ liệu. Nội dung đang nhập vẫn còn trên màn hình, hãy sao chép lại nếu cần rồi đăng nhập lại.",
    relogin: "Đăng nhập lại",
  },
  nav: {
    home: "Trang chủ", inbox: "Việc chờ tôi", trash: "Thùng rác", admin: "Quản trị",
    users: "Người dùng", departments: "Phòng ban", audit: "Nhật ký hoạt động", menu: "Mở menu",
  },
  account: { menu: "Tài khoản", changePassword: "Đổi mật khẩu", logout: "Đăng xuất", signedInAs: "Đăng nhập với" },
  project: {
    label: "Dự án", pick: "Chọn dự án", none: "Chưa có dự án nào",
    stepsLabel: "Các bước quản lý chi phí", soon: "Sắp có", locked: "Chưa mở", done: "Đã xong", current: "Đang làm",
    steps: [
      { code: "B0", name: "Hợp đồng & bàn giao" },
      { code: "B1", name: "Kế hoạch tổng thể" },
      { code: "B2", name: "Kế hoạch chi tiết" },
      { code: "B3", name: "Ghi nhận thực tế" },
      { code: "B4", name: "So sánh, đánh giá" },
      { code: "B5", name: "Đổi ngân sách", soon: true },
      { code: "B6", name: "Điều chỉnh kế hoạch" },
      { code: "B7", name: "Quyết toán", soon: true },
    ],
  },
  login: {
    title: "Đăng nhập", titleEm: "vào CCM", lead: "Quản lý chi phí nhà thầu của AZB.",
    email: "Email công ty", emailPlaceholder: "ten@azb.com.vn", password: "Mật khẩu",
    submit: "Đăng nhập", submitting: "Đang đăng nhập…",
    help: "Quên mật khẩu hoặc bị khoá tài khoản? Liên hệ quản trị viên để được đặt lại.",
    needEmail: "Nhập email của bạn.", needPassword: "Nhập mật khẩu.",
  },
  changePassword: {
    title: "Đổi", titleEm: "mật khẩu",
    forcedLead: "Bạn đang dùng mật khẩu tạm do quản trị viên cấp. Hãy đặt mật khẩu của riêng bạn để tiếp tục.",
    lead: "Đặt mật khẩu mới. Các thiết bị khác đang đăng nhập sẽ phải đăng nhập lại.",
    current: "Mật khẩu hiện tại", next: "Mật khẩu mới", confirm: "Nhập lại mật khẩu mới",
    rules: "Mật khẩu mới cần có ít nhất {min} ký tự, không trùng email, không phải dãy số hoặc chữ liên tiếp và không phải mật khẩu phổ biến.",
    mismatch: "Hai lần nhập chưa giống nhau.", submit: "Đổi mật khẩu", submitting: "Đang đổi…",
    done: "Đã đổi mật khẩu.", logout: "Đăng xuất",
  },
  home: {
    title: "Trang", titleEm: "chủ", hello: "Xin chào, {name}.",
    leadProjects: "Chọn một dự án ở thanh phía trên để làm việc.",
    projectsTitle: "Dự án của bạn",
    noProjects: "Bạn chưa được gán vào dự án nào",
    noProjectsHint: "Nhờ quản trị viên gán vai trò cho bạn ở dự án cần làm việc, sau đó tải lại trang.",
    colCode: "Mã dự án", colName: "Tên dự án", open: "Chọn dự án này", current: "Đang chọn",
  },
  inbox: {
    title: "Việc chờ", titleEm: "tôi", lead: "Các phiếu cần bạn duyệt, kiểm tra hoặc giải trình, việc chờ lâu nhất ở trên cùng.",
    empty: "Không có việc nào đang chờ bạn",
    emptyHint: "Khi có phiếu cần bạn duyệt, kiểm tra hoặc giải trình, việc sẽ hiện ở đây.",
    colTask: "Việc cần làm", colProject: "Dự án", colFrom: "Người gửi", colWaiting: "Đã chờ", open: "Xử lý",
  },
  users: {
    title: "Người", titleEm: "dùng", lead: "Tạo tài khoản, gán phòng ban và vai trò. Không xoá người dùng, chỉ vô hiệu để giữ nguyên lịch sử.",
    searchPlaceholder: "Tìm theo tên hoặc email", add: "Thêm người dùng", manage: "Quản lý",
    colName: "Họ tên", colEmail: "Email", colDepartments: "Phòng ban", colRoles: "Vai trò", colStatus: "Trạng thái", colLastLogin: "Đăng nhập gần nhất",
    neverLoggedIn: "Chưa đăng nhập", mustChange: "Chờ đổi mật khẩu tạm", noDepartment: "Chưa có phòng", noRole: "Chưa có vai trò",
    empty: "Chưa có người dùng nào khớp", emptyHint: "Bấm “Thêm người dùng” để tạo tài khoản đầu tiên.",
    createTitle: "Thêm người dùng", createOk: "Tạo tài khoản", fieldEmail: "Email công ty", fieldName: "Họ tên",
    fieldDepartments: "Phòng ban", noDepartmentsHint: "Có thể bỏ trống và gán phòng sau.",
    tempTitle: "Mật khẩu tạm của {name}", tempWarn: "Chỉ hiện một lần. Hãy gửi cho người đó qua kênh an toàn. Họ sẽ phải đổi mật khẩu ngay lần đăng nhập đầu.",
    tempDone: "Đã ghi lại", copyFailed: "Không sao chép được. Hãy bôi đen mật khẩu rồi sao chép bằng tay.",
    manageTitle: "Quản lý {name}", sectionProfile: "Thông tin", sectionRoles: "Vai trò", sectionAccount: "Tài khoản",
    saveProfile: "Lưu thông tin", saved: "Đã lưu thông tin.",
    rolePlaceholder: "Chọn vai trò…", pickRole: "Chọn một vai trò trước khi gán.", pickProjectFirst: "Chọn dự án trước khi gán vai trò này.",
    grantAdminTitle: "Gán quyền quản trị hệ thống cho {name}?",
    grantAdminMsg: "Quản trị viên tạo và vô hiệu người dùng, gán mọi vai trò và xem toàn bộ nhật ký. Chỉ gán cho người thật sự cần.",
    grantAdminOk: "Gán quyền quản trị",
    addRole: "Gán vai trò", fieldRole: "Vai trò", fieldProject: "Dự án", systemWide: "Toàn hệ thống",
    revoke: "Gỡ", revokeTitle: "Gỡ vai trò {role}?", revokeMsg: "{name} sẽ mất quyền này ngay ở thao tác kế tiếp. Có thể gán lại sau.", revokeOk: "Gỡ vai trò",
    revoked: "Đã gỡ vai trò.", granted: "Đã gán vai trò.",
    resetPassword: "Đặt lại mật khẩu", resetTitle: "Đặt lại mật khẩu cho {name}?",
    resetMsg: "Mật khẩu cũ hết hiệu lực, mọi phiên đang đăng nhập của người này bị đăng xuất, và họ phải đổi mật khẩu tạm ở lần đăng nhập sau.", resetOk: "Đặt lại mật khẩu",
    deactivate: "Vô hiệu hoá", deactivateTitle: "Vô hiệu hoá {name}?",
    deactivateMsg: "Người này không đăng nhập được nữa và phiên đang mở bị đăng xuất. Dữ liệu và lịch sử của họ vẫn giữ nguyên, có thể kích hoạt lại.", deactivateOk: "Vô hiệu hoá",
    activate: "Kích hoạt lại", activated: "Đã kích hoạt lại tài khoản.", deactivated: "Đã vô hiệu hoá tài khoản.",
    noProjectsForRole: "Chưa có dự án nào để gán. Dự án được tạo ở bước sau.",
  },
  departments: {
    title: "Phòng", titleEm: "ban", lead: "Danh mục phòng ban dùng để chia quyền theo nhóm code. Đổi tên hoặc ngừng dùng, không xoá.",
    add: "Thêm phòng ban", colCode: "Mã", colName: "Tên phòng ban", colStatus: "Trạng thái", colOrder: "Thứ tự",
    createTitle: "Thêm phòng ban", fieldCode: "Mã phòng", codeHint: "2 đến 30 chữ hoa, số hoặc dấu gạch dưới, ví dụ ATLD.",
    fieldName: "Tên phòng ban", editTitle: "Sửa phòng ban {code}", fieldActive: "Đang dùng",
    stop: "Ngừng dùng", stopTitle: "Ngừng dùng phòng {code}?", stopMsg: "Phòng này không còn chọn được cho người dùng mới. Dữ liệu cũ vẫn giữ nguyên.", stopOk: "Ngừng dùng",
    resume: "Dùng lại", created: "Đã thêm phòng ban.", updated: "Đã lưu phòng ban.",
  },
  audit: {
    title: "Nhật ký", titleEm: "hoạt động", lead: "Ai làm gì, lúc nào. Nhật ký chỉ thêm, không sửa và không xoá được.",
    filterText: "Tìm trong mô tả", filterAction: "Nhóm hành động", filterProject: "Dự án", filterFrom: "Từ ngày", filterTo: "Đến ngày",
    colTime: "Thời điểm", colUser: "Người làm", colAction: "Hành động", colSummary: "Mô tả", colProject: "Dự án",
    viewChange: "Xem thay đổi", changeTitle: "Thay đổi: {summary}", before: "Trước", after: "Sau", noChangeData: "Hành động này không lưu giá trị trước và sau.",
    empty: "Chưa có hoạt động nào khớp", emptyHint: "Thử mở rộng khoảng ngày hoặc bỏ bớt bộ lọc.",
    unknownUser: "Chưa xác định",
    groups: { auth: "Đăng nhập, đăng xuất", user: "Người dùng", role: "Vai trò", department: "Phòng ban", trash: "Thùng rác", admin: "Quản trị hệ thống" },
    actions: {
      "auth.login": "Đăng nhập", "auth.login_failed": "Đăng nhập thất bại", "auth.login_blocked": "Đăng nhập bị chặn", "auth.logout": "Đăng xuất",
      "auth.change_password": "Đổi mật khẩu", "user.create": "Tạo tài khoản", "user.update": "Sửa tài khoản",
      "user.reset_password": "Đặt lại mật khẩu", "user.deactivate": "Vô hiệu hoá", "user.activate": "Kích hoạt lại",
      "role.grant": "Gán vai trò", "role.revoke": "Gỡ vai trò", "department.create": "Thêm phòng ban", "department.update": "Sửa phòng ban",
      "trash.delete": "Xoá vào thùng rác", "trash.restore": "Khôi phục", "admin.create_first": "Tạo quản trị đầu tiên",
    },
  },
  trash: {
    title: "Thùng", titleEm: "rác", lead: "Mục đã xoá được giữ lại ở đây và khôi phục được. Không có xoá vĩnh viễn. Bạn chỉ thấy các mục mình có quyền khôi phục.",
    pickProject: "Chọn một dự án để xem thùng rác", pickProjectHint: "Thùng rác được chia theo dự án. Chọn dự án ở thanh phía trên.",
    empty: "Thùng rác đang trống", emptyHint: "Khi ai đó xoá một mục trong dự án này, mục đó sẽ nằm ở đây cho tới khi được khôi phục.",
    colType: "Loại", colItem: "Mục", colDeletedBy: "Xoá bởi", colDeletedAt: "Lúc", colReason: "Lý do", restore: "Khôi phục",
    restoreTitle: "Khôi phục “{label}”?", restoreMsg: "Mục sẽ quay lại đúng chỗ cũ với nội dung như trước khi xoá.", restoreOk: "Khôi phục", restored: "Đã khôi phục.",
    searchPlaceholder: "Tìm trong thùng rác",
  },
  errors: {
    forbidden: "Bạn không có quyền xem trang này.", forbiddenHint: "Nếu cần, nhờ quản trị viên cấp quyền.",
    notFound: "Không tìm thấy trang này.", notFoundHint: "Kiểm tra lại đường dẫn hoặc quay về trang chủ.", home: "Về trang chủ",
  },
};

/** Lấy chữ theo đường dẫn "nhom.khoa" và thay {tên} bằng giá trị trong `vars`. Thiếu khoá thì trả chính khoá để dễ phát hiện. */
export function t(path, vars = {}) {
  let value = TEXTS;
  for (const part of path.split(".")) {
    value = value?.[part];
    if (value === undefined) return path;
  }
  if (typeof value !== "string") return value;
  return value.replace(/\{(\w+)\}/g, (m, key) => (key in vars ? String(vars[key]) : m));
}
