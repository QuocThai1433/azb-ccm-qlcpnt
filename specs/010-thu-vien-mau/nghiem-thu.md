# 010 – Nghiệm thu: Thư viện mẫu

Ngày: 27/11/2026 · Nhánh `claude/du-an-hien-co-0b8d10` · Test: `tests/test_010_library.py` (13 test) · Toàn bộ: **404 xanh, 1 đỏ có sẵn không liên quan** (`test_008_b6.py::test_tc3_closed_period_weeks_are_locked`; đỏ cả trên bản gốc của nhánh trước khi sửa, xanh trên `main`, nên sẽ hết khi nhánh được cập nhật theo `main`).

## Đối chiếu tiêu chí
| TC | Nội dung | Test | Kết quả |
|---|---|---|---|
| TC1 | Có đủ 8 thư mục gốc B0–B7; chạy lại không trùng | `test_tc1_eight_root_folders_exist_and_ensure_is_idempotent` (CSDL dựng bằng migration `0010`) | Đạt |
| TC2 | QT, DT, phòng CCM tạo được; vai trò khác 403 khi ghi nhưng đọc được; không vai trò và không CCM không đọc, không ghi; chưa đăng nhập 401 | `test_tc2_who_can_write_and_who_can_read` | Đạt |
| TC3 | Thư mục gốc khoá; tên trùng, ký tự cấm, sâu quá 4 cấp bị từ chối | `test_tc3_root_locked_names_and_depth` | Đạt |
| TC4 | Tải lên pdf, xlsx, xlsm; ghi người tải, giờ tải, ghi chú | `test_tc4_upload_valid_files_records_uploader` | Đạt |
| TC5 | Đổi đuôi, loại cấm, tên có `..`, quá 50 MB, rỗng, quá 20 file bị từ chối; xlsm chỉ nhận ở thư viện mẫu | `test_tc5_rejected_files` | Đạt |
| TC6 | Trùng mã băm: cảnh báo kèm thư mục đang chứa, cho phép tải tiếp khi xác nhận | `test_tc6_duplicate_hash_warns_then_allows` | Đạt |
| TC7 | Tải về kiểm quyền (401/403/404), tên lưu ngẫu nhiên, tệp ngoài `frontend/`, file đã xoá không tải được | `test_tc7_download_is_permission_checked_and_not_in_web_dir` | Đạt |
| TC8 | Xoá chỉ vào Thùng rác, cả cây; Thùng rác chỉ hiện thư mục gốc của lần xoá; khôi phục lấy lại cả cây; cha còn trong thùng rác hoặc trùng tên thì báo rõ | `test_tc8_delete_cascade_goes_to_trash_and_restores_whole_tree`, `test_tc8_restore_guards` | Đạt |
| TC9 | Nhật ký đủ hành động, không chứa nội dung hay mã băm file | `test_tc9_audit_entries_without_file_content` | Đạt |
| TC10 | Người chỉ xem không có cờ ghi trong `/me` (giao diện ẩn nút) | `test_tc10_me_flags_hide_write_buttons`; kiểm trình duyệt: tài khoản QS chỉ thấy nút **Tải về** | Đạt |
| TC11 | Không hộp thoại gốc, không `style=`, hộp xoá màu đỏ nêu số file, khổ 375px | `test_tc11_library_page_follows_ui_rules` + `test_no_native_dialogs` và các test tĩnh sẵn có; kiểm trình duyệt 375px (không cuộn ngang, nút 44 px, cây gọn thành ô chọn) và sáng/tối | Đạt |
| TC12 | Đổi tên đồng thời: người lưu sau bị báo xung đột, dữ liệu giữ nguyên | `test_tc12_stale_version_is_rejected` | Đạt |

## Kiểm trong trình duyệt (CSDL thử giả, cổng 8111)
Đã chạy thật: tạo thư mục (lỗi tên hiện ngay dưới ô nhập), tải file (một file sai nội dung báo đỏ, file kia vẫn lưu), tải trùng (hộp "Vẫn tải / Huỷ"), sửa ghi chú, xoá thư mục (hộp đỏ nêu số file), khôi phục từ Thùng rác (cả file bên trong về lại), đổi sáng/tối, khổ 375px, tài khoản chỉ xem.

## Chưa làm hoặc ghi chú
- Chưa thử trên PostgreSQL (migration viết theo cách chạy được cả hai, chưa chạy thật trên PostgreSQL).
- Chưa thử tải file thật gần 50 MB qua mạng nội bộ hoặc proxy (test chỉ thử byte giả ở bộ nhớ).
- Chưa quét virus cho file tải lên (Q11 ở spec 000).
- Câu hỏi mở dùng mặc định: Q-A nhận `.xlsm` (đã làm, chỉ ở thư viện mẫu); Q-B người tải tự ẩn số liệu nhạy cảm (có dòng nhắc cố định); Q-C không ghi nhật ký tải về; Q-D thư mục riêng từng dự án để spec sau.
- Cơ chế chung đã sửa nhỏ, có mặc định nên chỗ cũ giữ nguyên: `Permission` (3 cờ), `TrashType` (2 trường), `files.validate_upload` (`extra_ext`), `/trash` (`type_prefix`, cho người sửa thư viện xem không cần chọn dự án).
