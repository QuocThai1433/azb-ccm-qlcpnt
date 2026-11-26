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
