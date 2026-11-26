# 009 – Nghiệm thu: tự đăng ký, chờ Quản trị viên duyệt

- Ngày lập: 26/11/2026 · Trạng thái: **lão đại nghiệm thu và gộp `main` ngày 26/11/2026** · Nhánh: `claude/009-tu-dang-ky`
- Kết quả chạy toàn bộ test: **154 test xanh** (115 của 001 và các test cũ, 39 mới: `tests/test_009_registration.py` 34 test, `tests/test_009_static_ui.py` 5 test; chạy `scripts\test.bat`).
- Ba test quét của 001 được cập nhật vì có route mới: `test_every_api_requires_login` (thêm hai API đăng ký công khai vào danh sách công khai), `test_every_write_records_audit` (khai báo ba route ghi mới và chạy thử luồng đăng ký, duyệt, từ chối), `test_no_hard_delete_of_business_data` (cho phép `security/rate_limit.py` dọn bảng đếm kỹ thuật quá 24 giờ). Test giao diện của 001 đổi số trang HTML từ 3 lên 4.

## Đối chiếu tiêu chí

| TC | Test | Kết quả |
|---|---|---|
| TC1 Đăng ký hợp lệ tạo tài khoản chờ duyệt, không đăng nhập được, không vai trò | `test_tc1_pending_cannot_login_no_role` | Xanh |
| TC2 Email ngoài tên miền bị từ chối, thông báo rõ | `test_tc2_wrong_domain_rejected` (7 trường hợp), `test_tc2_domain_case_insensitive_and_normalized` | Xanh |
| TC3 Mật khẩu yếu bị từ chối theo chính sách | `test_tc3_weak_password_rejected` (6 trường hợp), `test_inactive_department_rejected` | Xanh |
| TC4 Email đã tồn tại cùng một thông báo, không tạo thêm bản ghi | `test_tc4_existing_email_same_response` | Xanh |
| TC5 Chỉ QT xem, duyệt, từ chối; người khác 403 | `test_tc5_only_admin_reviews` | Xanh |
| TC6 Duyệt thì đăng nhập được chưa có vai trò; từ chối thì báo đúng lý do | `test_tc6_approve_then_login`, `test_tc6_reject_blocks_and_reports_reason`, `test_tc6_wrong_password_does_not_leak_status`, `test_double_approve_second_gets_409`, `test_approve_when_email_created_elsewhere`, `test_list_filters_and_search` | Xanh |
| TC7 Đăng ký, duyệt, từ chối có nhật ký, không có mật khẩu | `test_tc7_audit_entries_no_password` | Xanh |
| TC8 Vượt giới hạn thì bị chặn tạm thời | `test_tc8_rate_limit_per_ip`, `test_tc8_other_ip_not_affected`, `test_old_attempts_are_purged` | Xanh |
| TC9 Trang đăng ký đạt 375px, không hộp thoại gốc, nhãn và lỗi theo ô | `test_tc9_register_page_static_ui`, `test_tc9_register_page_touch_targets_and_phone_layout`, `test_tc9_login_links_to_register`, `test_tc9_registrations_page_static_ui`, `test_tc9_pages_are_served`; kiểm tay 375px ở `docs/kiem-tra-375px.md` | Xanh (tự động) và đạt (kiểm tay) |

Bổ sung ngoài tiêu chí: `test_config_defaults_and_validation`, `test_env_example_lists_new_variables`, `test_migration_0005_up_down`, `test_register_disabled_returns_404`, `test_options_exposes_only_id_and_name`, `test_inbox_provider_only_for_admin`; các test quét chung của 001 (`test_migrations_match_models`, mọi chữ giao diện có khoá) vẫn xanh.

## Đã thử bằng trình duyệt (CSDL tạm, cổng 8110, dữ liệu giả `@azb.test`)
Gửi tên miền sai (lỗi hiện ở ô email) → gửi đúng, màn "Yêu cầu đã gửi" → đăng nhập báo "đang chờ duyệt" → QT thấy ở trang Yêu cầu đăng ký và ở Việc chờ tôi → bấm Duyệt, hộp xác nhận → toast nhắc gán vai trò. Khổ 375px: không cuộn ngang, không phần tử nào dưới 44px.

## Việc chưa làm hoặc chưa kiểm (cần lão đại biết)
1. Chưa thử trên điện thoại thật và trình đọc màn hình; chưa kiểm hộp từ chối riêng ở 375px (hộp dùng chung đã đạt ở 001).
2. Chưa xác minh email bằng thư (chờ Q11): QT phải đối chiếu người thật khi duyệt (đã ghi trong hướng dẫn 2).
3. Số "Việc chờ tôi" trên thanh menu chỉ cập nhật khi mở lại trang đó hoặc tải lại; duyệt xong ở trang Yêu cầu đăng ký con số cũ còn đến lần sau.
4. Giới hạn 5 lần/giờ tính theo địa chỉ máy: nhiều người dùng chung một địa chỉ có thể chạm giới hạn; chỉnh `CCM_REGISTER_MAX_PER_HOUR`.
5. Chưa có giới hạn tổng số yêu cầu chờ; chưa có "mở lại" yêu cầu bị từ chối (đã ghi ở plan 009 mục 8).
6. Server thử cổng 8110 đã tắt; không đụng tới server cổng 8100 và dữ liệu thật của lão đại.

## Điều em đã làm thêm so với `tasks.md`
- Cập nhật ba test quét của 001 và số trang HTML (nêu ở trên): bắt buộc vì có route và trang mới.
- Thêm các chữ cho nhật ký (`registration.*`, `auth.login_pending`, `auth.login_rejected`) và nhóm "Đăng ký" ở bộ lọc trang Nhật ký, để nhật ký đọc được bằng tiếng Việt.
- Gộp commit giai đoạn A và B thành một commit (`81a2489`) vì hai giai đoạn cùng chạm các test quét chung.
