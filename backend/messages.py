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
    # ---- spec 002: dự án, cây mã chi phí, ánh xạ, nhập Excel ----
    "code_format": (
        "Mã chưa hợp lệ.",
        "Mã cần từ 1 đến {max} ký tự và không chứa ký tự điều khiển.",
    ),
    "code_duplicate": (
        "Mã '{code}' đã có (có thể đang nằm trong thùng rác).",
        "Dùng mã khác, hoặc khôi phục nút cũ từ thùng rác.",
    ),
    "tree_depth": (
        "Cây mã chỉ có tối đa 4 cấp.",
        "Hãy thêm vào nút ở cấp cao hơn.",
    ),
    "level1_range": (
        "Mã cấp 1 phải là số từ 10 đến 80.",
        "Nhập số trong khoảng này. Cần mã ngoài dải thì quản trị viên tích \"cho phép mã ngoài dải\".",
    ),
    "placement_l2": (
        "Nút cấp 2 chỉ thuộc các code từ 10 đến 70.",
        "Chọn nút cha nằm trong code 10 đến 70.",
    ),
    "placement_l4": (
        "Vật tư, thiết bị (cấp 4) chỉ thuộc các code từ 10 đến 60.",
        "Chọn nút cha nằm trong code 10 đến 60.",
    ),
    "unit_invalid": (
        "Đơn vị tính '{unit}' chưa có trong danh sách.",
        "Chọn đơn vị có sẵn hoặc nhờ quản trị viên thêm.",
    ),
    "unit_level": (
        "Đơn vị tính chỉ dùng cho nút cấp 3 và cấp 4.",
        "Bỏ đơn vị tính, hoặc chọn nút ở cấp 3 hay 4.",
    ),
    "tree_cycle": (
        "Không thể chuyển nút vào chính nhánh của nó.",
        "Chọn một nút cha khác.",
    ),
    "code_locked": (
        "Mã này đã có số liệu nên không đổi mã hay chuyển sang nhánh khác được.",
        "Bạn có thể đổi tên hoặc ngừng dùng mã này.",
    ),
    "import_not_xlsx": (
        "Tệp tải lên không phải tệp Excel .xlsx hoặc .xlsm.",
        "Mở tệp bằng Excel, chọn Lưu thành, định dạng Excel Workbook (.xlsx) rồi tải lại. Không nhận .xls hay .csv.",
    ),
    "import_too_big": (
        "Tệp lớn quá {max_mb} MB.",
        "Tách tệp thành nhiều phần nhỏ hơn rồi nhập từng phần.",
    ),
    "import_unzipped_big": (
        "Nội dung bên trong tệp quá lớn để đọc an toàn.",
        "Chỉ giữ lại bảng cần nhập, bỏ ảnh và các trang tính không cần, rồi lưu lại.",
    ),
    "import_too_many_rows": (
        "Tệp có hơn {max_rows} dòng dữ liệu.",
        "Tách thành nhiều tệp, mỗi tệp tối đa {max_rows} dòng.",
    ),
    "import_bad_file": (
        "Không đọc được tệp Excel này.",
        "Kiểm tra tệp mở được bằng Excel, rồi lưu lại bằng Excel và tải lên lần nữa.",
    ),
    "import_header_missing": (
        "Hàng tiêu đề thiếu cột: {missing}.",
        "Hàng đầu tiên của trang tính đầu phải có đủ các cột này. Bấm Tải tệp mẫu để lấy mẫu đúng.",
    ),
    "import_sheet_missing": (
        "Tệp thiếu trang tính \"{name}\".",
        "Tệp phải có đủ hai trang BOQ và Tiến độ tổng. Bấm Tải tệp mẫu để lấy mẫu đúng.",
    ),
    "import_hash_mismatch": (
        "Tệp đã khác với bản bạn vừa xem trước.",
        "Chọn tệp và xem trước lại, rồi mới nhập.",
    ),
    "import_has_errors": (
        "Tệp còn {count} lỗi nên chưa nhập được.",
        "Sửa các dòng báo lỗi trong tệp rồi xem trước lại. Chưa có dòng nào được ghi.",
    ),
    "import_mode": (
        "Chế độ nhập không hợp lệ.",
        "Dùng xem trước (preview) hoặc nhập (commit).",
    ),
    "file_name_bad": (
        "Tên tệp không hợp lệ.",
        "Đổi tên tệp, không dùng các ký tự \\ / : * ? \" < > | hoặc dấu .. rồi tải lại.",
    ),
    "file_too_big": (
        "Tệp lớn quá {max_mb} MB.",
        "Nén hoặc tách tệp nhỏ hơn rồi tải lại.",
    ),
    "file_type_bad": (
        "Loại tệp này không được nhận.",
        "Chỉ nhận các loại: {types}.",
    ),
    "file_content_bad": (
        "Nội dung tệp không đúng loại .{ext}.",
        "Mở tệp bằng phần mềm tương ứng rồi lưu lại đúng định dạng, không chỉ đổi đuôi tệp.",
    ),
    "image_type_bad": (
        "Ảnh đại diện phải là tệp PNG hoặc JPG.",
        "Chọn tệp có đuôi .png, .jpg hoặc .jpeg rồi tải lại.",
    ),
    "image_too_big": (
        "Ảnh lớn quá {max_mb} MB.",
        "Chọn ảnh nhỏ hơn hoặc lưu lại với chất lượng thấp hơn rồi tải lại.",
    ),
    "image_dims_bad": (
        "Ảnh có kích thước quá lớn hoặc không đọc được.",
        "Dùng ảnh tối đa {max_px} điểm ảnh mỗi cạnh (ảnh ngang tỷ lệ 2:1 hoặc 16:9 như 1600 × 800 là đẹp nhất).",
    ),
    "level1_fixed": (
        "Dự án không thêm được nút cấp 1.",
        "Cấp 1 lấy từ danh mục mã chuẩn của công ty. Hãy thêm nút vào một nhánh có sẵn.",
    ),
    "restore_blocked": (
        "Không khôi phục được vì nút cha đang nằm trong thùng rác.",
        "Khôi phục nút cha trước, rồi khôi phục nút này.",
    ),
    "parent_invalid": (
        "Nút cha không tồn tại trong cây này.",
        "Chọn nút cha trong danh sách.",
    ),
    "source_unmapped": (
        "Mã nguồn '{source_code}' ({source}) chưa được ánh xạ tới mã chi phí nào.",
        "Thêm mã này vào bảng ánh xạ mã của dự án rồi làm lại.",
    ),
    "mapping_duplicate": (
        "Mã nguồn '{source_code}' ({source}) đã được ánh xạ.",
        "Sửa ánh xạ cũ, hoặc dùng mã nguồn khác. Một mã nguồn chỉ về một mã chi phí.",
    ),
    "source_invalid": (
        "Nguồn '{source}' không có trong danh sách.",
        "Chọn một nguồn trong danh sách.",
    ),
    "target_invalid": (
        "Mã chi phí đích không tồn tại hoặc đã ngừng dùng.",
        "Chọn mã chi phí trong danh sách của dự án.",
    ),
    "project_code_taken": (
        "Mã dự án '{code}' đã được dùng.",
        "Chọn mã khác. Mã của dự án đã chuyển vào thùng rác vẫn được giữ chỗ.",
    ),
    "pm_invalid": (
        "Người này không dùng được làm PM/SM.",
        "Chọn một người đang hoạt động.",
    ),
    "period_locked": (
        "Dự án đã có kỳ được chốt nên không đổi được ngày bắt đầu kỳ 1.",
        "Giữ nguyên ngày hiện tại.",
    ),
    "csrf": (
        "Yêu cầu không hợp lệ hoặc đã cũ.",
        "Tải lại trang rồi thử lại.",
    ),
    "conflict": (
        "Người khác vừa sửa dòng này, hãy tải lại.",
        "Tải lại trang để xem bản mới nhất rồi sửa lại.",
    ),
    "schema_outdated": (
        "Cơ sở dữ liệu chưa được nâng cấp lên bản mới nhất.",
        "Báo quản trị viên chạy scripts\\migrate.bat (hoặc khởi động lại máy chủ) rồi tải lại trang.",
    ),
    "internal": (
        "Hệ thống gặp sự cố, hãy thử lại. Nếu còn lỗi, báo quản trị viên kèm mã {ref}.",
        "",
    ),
}


def text(key: str, **kwargs) -> tuple[str, str]:
    message, how_to_fix = MESSAGES[key]
    return message.format(**kwargs), how_to_fix.format(**kwargs)
