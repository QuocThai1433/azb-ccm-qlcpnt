# Nghiệm thu spec 001 – bảng đối chiếu tiêu chí

Ngày: 26/11/2026 · Nhánh: `claude/001-nen-tang` · Kết quả chạy toàn bộ: **113 test pytest xanh** (đã gồm 7 test JS chạy bằng `node --test`) · Kiểm tay bằng trình duyệt: có (ảnh và số đo ở `docs/huong-dan/anh/`, `docs/kiem-tra-375px.md`).
Quy ước: **Test** = có test tự động mang mã tiêu chí; **Tay** = kiểm bằng trình duyệt và có ghi lại; **Một phần** = kiểm được một phần, nêu rõ phần còn thiếu.

## Tiêu chí của spec 001
| TC | Nội dung | Cách kiểm | Kết quả | Test hoặc tài liệu |
|---|---|---|---|---|
| TC1 | Sai email và sai mật khẩu cùng một thông báo, không lộ email | Test | Đạt | `test_001_auth.py::test_tc1_same_message_for_wrong_email_or_password` (thời gian phản hồi kiểm gián tiếp: email lạ vẫn tốn đúng một lần băm giả; **chưa đo thời gian thật**) |
| TC2 | Khoá sau 5 lần sai, mở sau 15 phút, mỗi lần có nhật ký | Test | Đạt | `test_tc2_lockout_after_5_failures_then_unlock`, `..._failures_outside_window_...`, `..._success_resets_counter`, `..._unknown_email_is_throttled_too`, `test_001_audit.py::test_tc2_every_login_attempt_is_logged` |
| TC3 | Buộc đổi mật khẩu tạm, chính sách mật khẩu | Test + Tay | Đạt | `test_tc3_forced_password_change_blocks_everything`, `test_tc3_new_password_must_meet_policy`, `test_001_passwords.py::test_tc3_*` |
| TC4 | Phiên hết hạn 60 phút không thao tác và 12 giờ tuyệt đối | Test | Đạt | `test_tc4_session_idle_expiry_slides_with_activity`, `test_tc4_session_absolute_expiry_after_12_hours` |
| TC5 | Đổi mật khẩu thu hồi phiên khác | Test | Đạt | `test_tc5_change_password_revokes_other_sessions` |
| TC6 | QT quản lý người dùng; người khác bị từ chối; không API nào trả mật khẩu hay mã băm | Test + Tay | Đạt | `test_001_users_roles.py::test_tc6_*` (8 test) |
| TC7 | Dự án ngoài phạm vi không thấy (danh sách, tìm kiếm, gọi thẳng id) | Test + Tay | Đạt | `test_001_permissions.py::test_tc7_*`; thanh chọn dự án của QS chỉ có dự án được gán (xem trên trình duyệt) |
| TC8 | Phòng VT chỉ thấy code của phòng VT | Test | Đạt (đầu cuối ở spec 002) | `test_tc8_*` kiểm hàm thuần; **kiểm đầu cuối ở `test_002_project_codes.py::test_tc7_department_scope_end_to_end`** (26/11/2026, spec 002 TC7) với bảng mã chi phí thật |
| TC9 | Gỡ quyền có hiệu lực ngay | Test | Đạt | `test_tc9_revoke_takes_effect_next_request` |
| TC10 | Vô hiệu hoá giữ nguyên dữ liệu và tên | Test | Đạt | `test_tc10_deactivate_keeps_data_and_names` |
| TC11 | Nhật ký lọc được, có trước/sau, không sửa không xoá | Test + Tay | Đạt (SQLite) | `test_001_audit.py::test_tc11_*`. Trigger **PostgreSQL chưa chạy thử** |
| TC12 | Xoá vào thùng rác, khôi phục đúng chỗ, đúng quyền | Test + Tay | Đạt | `test_001_trash.py::test_tc12_*` (4 test; dùng mô hình giả vì chưa có bảng nghiệp vụ thật) |
| TC13 | Không xoá mục đang được dùng | Test | Đạt | `test_tc13_cannot_delete_when_in_use` |
| TC14 | Việc chờ tôi đúng phạm vi, số đếm khớp | Test + Tay | Đạt | `test_001_inbox.py::test_tc14_*` (nhà cung cấp giả; chưa có nhà cung cấp thật) |
| TC15 | Khung giao diện ở 375px | Tay | Đạt | `docs/kiem-tra-375px.md` (đo bằng script cho 8 trang và 4 hộp thoại). **Chưa có test tự động chạy trình duyệt**, chưa thử trên điện thoại thật |
| TC16 | Hộp thoại luôn bất đồng bộ và được `await` | Test | Đạt | `test_001_static_ui.py::test_tc16_dialogs_are_awaited`, `..._are_async` |
| TC17 | Không vô hiệu hoá hay gỡ QT cuối cùng | Test | Đạt | `test_tc17_cannot_remove_last_admin` |
| TC18 | Lệnh tạo QT đầu tiên, không tài khoản mặc định | Test + Tay | Đạt | `test_001_cli.py::test_tc18_*` (4 test); đã chạy tay lệnh trên CSDL phát triển |

## Tiêu chí chung (spec 000) áp dụng cho 001
| TC | Cách kiểm | Kết quả | Ghi chú |
|---|---|---|---|
| TC-G1 không hộp thoại gốc | Test | Đạt | `test_no_native_dialogs` |
| TC-G2 mọi API đòi đăng nhập | Test | Đạt | `test_every_api_requires_login` (duyệt mọi route qua OpenAPI) |
| TC-G3 lọc theo phạm vi | Một phần | **Một phần** | Cơ chế (`get_scope`, 404 cho dự án ngoài phạm vi, bộ lọc của việc chờ tôi) có test; kiểm đầy đủ cho danh sách, tìm kiếm, xuất Excel, tải tệp cần dữ liệu nghiệp vụ từ spec 002 trở đi |
| TC-G4 không tràn ngang, nút ≥ 44px | Tay | Đạt | `docs/kiem-tra-375px.md` |
| TC-G5 không gọi ra ngoài | Test + Tay | Đạt | `test_no_external_requests`; tab mạng của trình duyệt chỉ thấy yêu cầu tới máy chủ nội bộ |
| TC-G6 tổng cha bằng tổng con | Chưa áp dụng | – | 001 chưa có số tiền; kiểm từ spec 002 |
| TC-G7 định dạng số và ngày | Test | Đạt | `tests/js/fmt.test.mjs` (7 test), chạy qua `test_fmt_js` |
| TC-G8 mọi thao tác ghi có nhật ký | Test | Đạt | `test_every_write_records_audit` (route ghi mới mà quên khai báo thì đỏ) |
| TC-G9 không xoá cứng | Test | Đạt | `test_no_hard_delete_of_business_data` |
| TC-G10 test cô lập, dữ liệu tạm | Test | Đạt | `test_env_isolation`, cấu trúc `conftest.py` |
| TC-G11 lỗi tiếng Việt, không lộ nội bộ | Test | Đạt | `test_unhandled_error_is_vietnamese_without_internals`, `test_unknown_api_path_...`, `test_validation_error_...` |
| TC-G12 xung đột khi cùng sửa | Test | Đạt | `test_optimistic_locking_conflict`, `test_optimistic_locking_on_user_update` |

## Những gì **chưa** kiểm hoặc chưa làm (cần lão đại biết)
1. **PostgreSQL**: toàn bộ test chạy trên SQLite. Trigger nhật ký cho PostgreSQL, khoá lạc quan và mọi truy vấn chưa từng chạy trên PostgreSQL. Phải chạy lại trước khi triển khai.
2. **Điện thoại thật** và trình đọc màn hình (NVDA, VoiceOver) chưa thử; chỉ giả lập khổ 375px trong trình duyệt của ứng dụng.
3. **Chưa có test tự động chạy trình duyệt** (không cài Playwright theo quyết định 26/11/2026).
4. **Thời gian phản hồi đăng nhập** (chống dò email) chưa đo thật; chỉ kiểm gián tiếp bằng số lần băm.
5. **Hiệu năng**: chưa đo với dữ liệu lớn (chưa có dữ liệu nghiệp vụ). Bảng 500 dòng giả chưa thử.
6. **Chưa có**: gửi email, thông báo ngoài ứng dụng, đăng nhập một lần (SSO), dọn phiên hết hạn, nút mở khoá sớm cho tài khoản bị khoá, chạy như dịch vụ Windows.
7. **Rủi ro bảo mật còn lại**: xem `docs/ra-soat-001.md` mục 2 (đáng kể nhất là chạy HTTP trong LAN thì mật khẩu và mật khẩu tạm đi không mã hoá; câu hỏi Q11).
8. **Ngoài phạm vi 001**: bảng mã chi phí, kiểm TC8 đầu cuối, trang chủ tổng hợp cảnh báo.

## Điều em đã làm thêm so với `tasks.md` và vì sao
- Trang **Phòng ban** (spec 001 mục 2 yêu cầu QT quản lý phòng ban qua giao diện).
- `GET /api/roles` và cờ quyền ở `/api/auth/me` (giao diện không phải chép lại danh sách vai trò hay đoán quyền).
- Đổi ô thêm vai trò thành "Chọn vai trò…" trống và bắt xác nhận khi gán quản trị.
- Tiêu đề HSTS khi chạy sau HTTPS.
- Chuyển T016 (lệnh tạo quản trị đầu tiên) ra sau T018 vì cần bảng vai trò.
- Chỉnh màu `--muted` và viền ô nhập cho đạt WCAG (số đo ở `tokens.css` và `docs/ra-soat-001.md`).
