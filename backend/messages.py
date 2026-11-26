"""Mọi thông báo lỗi tiếng Việt của máy chủ nằm ở một chỗ này.

Mỗi mục là (câu báo lỗi, cách sửa). Viết theo quy tắc R11: nói rõ sai gì và cách sửa,
không lộ chi tiết nội bộ (đường dẫn, câu SQL...).
"""

MESSAGES: dict[str, tuple[str, str]] = {
    "validation": (
        "Dữ liệu gửi lên chưa hợp lệ.",
        "Kiểm tra các ô được đánh dấu rồi gửi lại.",
    ),
    "required": ("Ô này là bắt buộc.", ""),
    "invalid_value": ("Giá trị chưa hợp lệ.", ""),
    "not_found": (
        "Không tìm thấy nội dung bạn cần.",
        "Kiểm tra lại đường dẫn hoặc quay về trang chủ.",
    ),
    "method_not_allowed": (
        "Thao tác này không được hỗ trợ ở đây.",
        "Quay về trang trước và thử lại.",
    ),
    "unauthorized": (
        "Bạn chưa đăng nhập hoặc phiên làm việc đã hết hạn.",
        "Hãy đăng nhập lại.",
    ),
    "forbidden": (
        "Bạn không có quyền làm việc này.",
        "Nếu cần, nhờ quản trị viên cấp quyền.",
    ),
    "invalid_credentials": (
        "Email hoặc mật khẩu chưa đúng.",
        "Nếu quên mật khẩu hoặc bị khoá, hãy liên hệ quản trị viên.",
    ),
    "password_change_required": (
        "Bạn cần đổi mật khẩu trước khi tiếp tục.",
        "Vào trang đổi mật khẩu, đặt mật khẩu mới rồi làm tiếp.",
    ),
    "wrong_current_password": (
        "Mật khẩu hiện tại chưa đúng.",
        "Nhập lại mật khẩu đang dùng. Quên mật khẩu thì nhờ quản trị viên đặt lại.",
    ),
    "password_policy": (
        "Mật khẩu mới chưa đạt yêu cầu.",
        "Sửa theo các điểm nêu rồi gửi lại.",
    ),
    "last_admin": (
        "Không thể làm việc này vì đây là quản trị viên đang hoạt động cuối cùng.",
        "Hãy tạo hoặc gán vai trò quản trị cho một người khác trước, rồi làm lại.",
    ),
    "in_use": (
        "Không thể xoá vì mục này đang được dùng ở {count} nơi ({detail}).",
        "Chỉ có thể ngừng dùng, hoặc gỡ các nơi đang dùng trước rồi xoá lại.",
    ),
    "project_needed": (
        "Cần chọn một dự án.",
        "Chọn dự án rồi xem lại.",
    ),
    "admin_exists": (
        "Hệ thống đã có quản trị viên.",
        "Dùng tài khoản quản trị hiện có để tạo thêm người. Nếu thật sự cần tạo thêm bằng lệnh này, thêm cờ --force.",
    ),
    "database_not_ready": (
        "Cơ sở dữ liệu chưa được khởi tạo.",
        "Chạy scripts\\migrate.bat trước, rồi chạy lại lệnh này.",
    ),
    "duplicate_role": (
        "Người này đã có vai trò đó trong phạm vi này.",
        "Không cần gán lại. Muốn đổi thì gỡ vai trò cũ trước.",
    ),
    "invalid_role": (
        "Vai trò không hợp lệ.",
        "Chọn một vai trò trong danh sách.",
    ),
    "project_required": (
        "Vai trò này phải gán cho một dự án cụ thể.",
        "Chọn dự án rồi gán lại.",
    ),
    "project_forbidden": (
        "Vai trò quản trị hệ thống áp dụng cho toàn hệ thống, không gán theo dự án.",
        "Bỏ chọn dự án rồi gán lại.",
    ),
    "email_invalid": (
        "Email chưa đúng dạng.",
        "Nhập email công ty, ví dụ ten@azb.com.vn.",
    ),
    "email_taken": (
        "Email này đã có tài khoản.",
        "Dùng email khác, hoặc kích hoạt lại tài khoản cũ nếu đã bị vô hiệu.",
    ),
    "department_invalid": (
        "Phòng ban không tồn tại hoặc đã ngừng dùng.",
        "Chọn phòng ban trong danh sách.",
    ),
    "code_taken": (
        "Mã này đã được dùng.",
        "Chọn mã khác.",
    ),
    "register_domain": (
        "Chỉ nhận email công ty đúng tên miền {domain}.",
        "Nhập email công ty, ví dụ ten@{domain}.",
    ),
    "register_rate_limited": (
        "Bạn đã gửi yêu cầu đăng ký quá nhiều lần.",
        "Chờ khoảng một giờ rồi thử lại, hoặc nhờ quản trị viên tạo tài khoản giúp.",
    ),
    "registration_pending": (
        "Tài khoản của bạn đang chờ quản trị viên duyệt.",
        "Chờ quản trị viên duyệt rồi đăng nhập lại. Cần gấp thì liên hệ quản trị viên.",
    ),
    "registration_rejected": (
        "Yêu cầu đăng ký của bạn chưa được chấp nhận.",
        "Liên hệ quản trị viên để biết lý do hoặc nhờ tạo tài khoản.",
    ),
    "registration_decided": (
        "Yêu cầu này đã được xử lý.",
        "Tải lại danh sách để xem trạng thái mới nhất.",
    ),
    "register_disabled": (
        "Tính năng tự đăng ký đang tắt.",
        "Nhờ quản trị viên tạo tài khoản cho bạn.",
    ),
    "csrf": (
        "Yêu cầu không hợp lệ hoặc đã cũ.",
        "Tải lại trang rồi thử lại.",
    ),
    "conflict": (
        "Người khác vừa sửa dòng này, hãy tải lại.",
        "Tải lại trang để xem bản mới nhất rồi sửa lại.",
    ),
    "internal": (
        "Hệ thống gặp sự cố, hãy thử lại. Nếu còn lỗi, báo quản trị viên kèm mã {ref}.",
        "",
    ),
}


def text(key: str, **kwargs) -> tuple[str, str]:
    message, how_to_fix = MESSAGES[key]
    return message.format(**kwargs), how_to_fix.format(**kwargs)
