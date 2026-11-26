# Nghiệm thu spec 002 – bảng đối chiếu tiêu chí

Ngày: 26/11/2026 · Nhánh: `claude/002-du-an-ma-chi-phi` · Kết quả chạy toàn bộ: **218 test pytest xanh** (đã gồm các test JS chạy bằng `node --test`) · Kiểm tay bằng trình duyệt: có (ảnh ở `docs/huong-dan/anh/`, số đo ở `docs/kiem-tra-375px.md`).
Quy ước: **Test** = có test tự động mang mã tiêu chí; **Tay** = kiểm bằng trình duyệt và có ghi lại; **Một phần** = kiểm được một phần, nêu rõ phần thiếu.

## Tiêu chí của spec 002
| TC | Nội dung | Cách kiểm | Kết quả | Test hoặc tài liệu |
|---|---|---|---|---|
| TC1 | Tạo dự án thiếu tên, trùng mã, kỳ 1 không phải thứ Hai bị từ chối, nêu rõ trường sai | Test | Đạt | `test_002_projects.py::test_tc1_project_validation` (14 trường hợp), `test_tc1_duplicate_code_any_case`, `test_tc1_valid_project_accepts_edge_values`, `test_percent_is_stored_as_integer_basis_points` |
| TC2 | Dự án mới ở BAN_GIAO, có bản sao cây mã chuẩn; chỉ QT tạo | Test + Tay | Đạt | `test_tc2_new_project_is_handover_and_only_admin_creates` (PM, QS, TP, TGĐ đều 403), `test_tc2_new_project_has_tree_copy`, `test_tc2_choose_branches_to_copy`; tạo dự án thử trên giao diện |
| TC3 | Sửa danh mục chuẩn không đổi dự án đã tạo | Test | Đạt | `test_tc3_catalog_change_does_not_touch_existing_project` (so sánh nguyên cây và phòng trước/sau) |
| TC4 | Tối đa 4 cấp; mã trùng bị từ chối | Test | Đạt | `test_002_codes.py::test_tc4_*` (2 test), `test_002_templates.py::test_tc4_catalog_enforces_levels`, `test_002_import.py::test_tc4_excel_import_rejects_level_5`; hai yêu cầu cùng lúc: `test_unique_index_is_last_line_of_defence` |
| TC5 | Mã đã dùng: không đổi mã, không đổi cha, không xoá; đổi tên, ngừng dùng được, có nhật ký | Test | Đạt (bộ đếm giả) | `test_tc5_used_code_is_locked`, `test_tc5_usage_registry`, `test_tc5_used_code_is_locked_via_api`, `test_tc5_trash_blocked_by_children`. **Chưa có số liệu thật** nào để dùng mã (ngân sách, thực tế ở spec 004–006); các spec đó đăng ký bộ đếm |
| TC6 | Mã ngừng dùng không hiện ở ô chọn mã mới, vẫn hiện ở báo cáo cũ | Test + Tay | Đạt | `test_tc6_inactive_code_hidden_for_new_entries` (cả con cháu của nút ngừng dùng) |
| TC7 | Code 30 gắn P.VT: VT thấy 30 và con, không thấy 40; P.CCM thấy tất cả | Test + Tay | Đạt | `test_tc7_department_scope_end_to_end` (**kiểm đầu cuối TC8 của 001**), `test_tc7_effective_departments_and_context_nodes`, `test_tc7_direct_id_access_is_404_outside_scope`, `test_mapping_permissions_and_scope` |
| TC8 | Ánh xạ "A12" ghi vào nút X; mã chưa ánh xạ báo lỗi kèm gợi ý "Thêm vào ánh xạ" | Test | Đạt | `test_002_mappings.py::test_tc8_*` (3 test; lỗi trả ra HTTP có trường `suggest_mapping`), `test_002_codes.py::test_tc8_resolve_source_code_unknown_suggests_mapping`. **Việc "nhập dòng dữ liệu có mã A12" chỉ kiểm qua hàm `resolve_source_code`**, vì trang nhập dữ liệu thuộc spec 003, 004, 006 |
| TC9 | Một mã nguồn không về hai nút; hai mã nguồn cùng về một nút | Test | Đạt | `test_tc9_one_source_code_one_node` |
| TC10 | Nhập cây mã từ Excel có lỗi thì không ghi gì, báo đủ lỗi theo dòng; sửa hết mới ghi đủ | Test + Tay | Đạt | `test_tc10_excel_import_all_or_nothing`, `test_tc10_corrected_file_is_written_completely`; thử trên giao diện với tệp lỗi và tệp đúng |
| TC11 | Tổng cha bằng tổng con | Test | Đạt | `test_tc11_parent_total_equals_children` (hàm `rollup`, số nguyên VND, hàng chục tỷ). **Chưa có báo cáo thật dùng hàm này** (spec 004 trở đi) |
| TC12 | Đổi ngưỡng ⑤ không đổi mức cảnh báo kỳ đã chốt | Chưa kiểm | **Chưa kiểm** | Kiểm ở spec 007. 002 chỉ chừa móc: ngưỡng lưu số nguyên phần vạn, `register_period_guard` |
| TC13 | Tệp sai loại, quá lớn, ZIP phình to, quá 5.000 dòng bị từ chối; không để lại tệp tạm | Test | Đạt | `test_tc13_excel_upload_limits` (kiểm thư mục tạm trống sau khi chạy) |
| TC14 | Đặt PM/SM: người đang hoạt động, vai trò gán cùng lúc, không gỡ PM cũ, chỉ QT | Test | Đạt | `test_tc14_set_pm_assigns_role` |
| TC15 | Ngừng dùng cả nhánh; bật lại thì trở lại | Test | Đạt | `test_tc15_deactivate_branch` |
| TC16 | Chuyển nút: chặn vòng lặp, vượt cấp, vào nhánh chính nó | Test | Đạt | `test_tc16_move_rules` |
| TC17 | Thùng rác khôi phục đúng chỗ, đúng quyền; mã giữ chỗ | Test | Đạt | `test_tc17_trash_and_restore_code`, `test_tc17_catalog_trash_keeps_code_reserved`, `test_catalog_trash_visible_only_to_those_who_can_restore` |
| TC18 | Danh mục chuẩn chỉ QT và TP/NV của P.CCM sửa | Test | Đạt | `test_tc18_catalog_permission` (qua `/auth/me`), `test_tc18_catalog_routes_permission`, `test_import_permissions` |

## Tiêu chí chung (spec 000) áp dụng cho 002
| TC | Cách kiểm | Kết quả | Ghi chú |
|---|---|---|---|
| TC-G1 không hộp thoại gốc | Test | Đạt | `test_no_native_dialogs` quét luôn các trang mới; `test_tc16_dialogs_are_awaited` |
| TC-G2 mọi API đòi đăng nhập | Test | Đạt | `test_every_api_requires_login` tự quét 21 route mới qua OpenAPI |
| TC-G3 lọc theo phạm vi | Một phần | **Một phần** | Cây mã, chi tiết nút, chọn mã, ánh xạ đều lọc ở máy chủ và có test; **xuất Excel, tải tệp** chưa có nên chưa kiểm (từ spec sau) |
| TC-G4 không tràn ngang, nút ≥ 44px | Tay | Đạt | `docs/kiem-tra-375px.md` (5 trang, 6 hộp thoại) |
| TC-G5 không gọi ra ngoài | Test | Đạt | `test_no_external_requests`, `test_002_static_ui.py` |
| TC-G6 tổng cha bằng tổng con | Test | Đạt | Xem TC11 |
| TC-G7 định dạng số và ngày | Test | Đạt | `tests/js/*.test.mjs`; trang mới dùng `fmt.js` |
| TC-G8 mọi thao tác ghi có nhật ký | Test | Đạt | `test_every_write_records_audit` khai thêm 21 route và chạy thật từng route |
| TC-G9 không xoá cứng | Test | Đạt | Không có route `DELETE`; xoá nút là xoá mềm; ánh xạ gỡ bằng `deleted_at` |
| TC-G10 test cô lập | Test | Đạt | Dùng cấu trúc `conftest.py` của 001 |
| TC-G11 lỗi tiếng Việt | Test | Đạt | Mọi lỗi mới có câu tiếng Việt kèm cách sửa (`test_new_texts_have_vietnamese_for_every_import_error`) |
| TC-G12 xung đột khi cùng sửa | Test | Đạt | `test_tc_g12_project_edit_conflict`, `test_tc_g12_code_edit_conflict` |

## Hiệu năng đo được (máy phát triển, SQLite)
Đọc cây 3.110 nút qua API: 0,1 đến 0,4 s · tạo dự án sao chép 3.018 nút: 0,3 đến 0,5 s · nhập Excel 3.000 dòng (xem trước và ghi): 1,2 s.

## Những gì **chưa** kiểm hoặc chưa làm (cần lão đại biết)
1. **PostgreSQL:** toàn bộ test chạy trên SQLite. Chỉ mục duy nhất **từng phần** của ánh xạ (`sqlite_where` và `postgresql_where`) chưa chạy thử trên PostgreSQL, cũng như migration `0005`.
2. **Cột Excel là cột tạm** (chưa có file mẫu, Q4). Nhập đúng quy trình nhưng cột có thể phải đổi khi nhận mẫu thật.
3. **Chưa có số liệu dùng mã:** khoá "mã đã dùng" mới kiểm bằng bộ đếm giả; sẽ kiểm thật ở spec 004–006.
4. **Điện thoại thật, trình đọc màn hình, trình duyệt khác** chưa thử; chỉ giả lập khổ 375px và kiểm bàn phím cây bằng script trong trình duyệt của ứng dụng. Chưa có test tự động chạy trình duyệt (không cài Playwright).
5. **`defusedxml`** chưa cài; chống tệp XML độc chỉ có giới hạn giải nén và số mục (xem `docs/ra-soat-002.md`).
6. **Rà soát bảo mật là rà tay** (skill `security-review` không chạy được vì kho chưa có `origin`).
7. **Chưa có:** đồng bộ lại dự án theo danh mục chuẩn mới (cố ý), thêm nguồn ánh xạ và đơn vị tính ngay trên giao diện, số tiền trên cây mã.
8. **Dự án đang có từ 001 chưa có cây mã** (chỉ dự án tạo mới mới được sao chép): xem Hướng dẫn 3 mục 8.
9. **Keycloak:** chưa liên kết; chờ lão đại trả lời ba điểm đã hỏi.

## Điều em đã làm thêm hoặc khác so với kế hoạch (chi tiết ở `tasks.md`, "Ghi chú thực hiện")
- Hộp thoại tạo dự án là một hộp có ba mục cuộn được, không phải ba bước.
- Mã tự `strip` khoảng trắng đầu cuối thay vì từ chối.
- Thùng rác thêm `restore_guard` (không khôi phục nút con khi nút cha còn trong thùng rác) và quyền khôi phục cho loại không thuộc dự án; `GET /api/trash` cho người sửa danh mục chuẩn xem không cần chọn dự án.
- Danh sách cây mã trả thêm `units` để giao diện không chép danh sách đơn vị tính.
- Đường dẫn gợi ý người là `/api/user-lookup` (tránh trùng `/users/{user_id}`).
- Hàng được chọn ở cây có thanh xanh đậm bên trái (viền nhạt chỉ 1,5:1, chưa đạt 3:1 của WCAG 1.4.11).
