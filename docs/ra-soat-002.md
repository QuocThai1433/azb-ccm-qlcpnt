# Rà soát spec 002: tải tệp Excel, phạm vi mã, giao diện

Ngày 26/11/2026. Rà bằng tay theo danh sách kiểm; **không có công cụ quét tự động nào đã chạy** (skill `security-review` không dùng được vì kho chưa có `origin`, xem `docs/ra-soat-001.md`). Phần giao diện và trợ năng ở mục 4.

## 1. Tải tệp Excel (giai đoạn E)
| Mối nguy | Cách chặn | Kiểm bằng |
|---|---|---|
| Tệp sai loại (xls, csv, tệp đổi đuôi) | Nhận đuôi `.xlsx`/`.xlsm` (macro không chạy, 27/11/2026) **và** chữ ký ZIP `PK\x03\x04` **và** có `xl/workbook.xml` trong ZIP. | `test_tc13_excel_upload_limits` |
| Tệp quá lớn làm đầy bộ nhớ | Đọc tối đa 25 MB + 1 byte (trước 27/11/2026 là 10 MB) rồi dừng, báo 413; không nạp cả tệp khổng lồ | cùng test |
| ZIP phình to (zip bomb) | Cộng `file_size` mọi mục trong ZIP **trước khi** mở bằng openpyxl; từ chối trên 100 MB giải nén hoặc trên 2.000 mục | cùng test (tệp 101 MB giải nén, nén dưới 1 MB) |
| Bảng khổng lồ | Tối đa 5.000 dòng dữ liệu, đếm trong lúc đọc | cùng test (5.001 từ chối, 5.000 qua) |
| Công thức, liên kết ngoài, macro | Mở `read_only=True, data_only=True`: chỉ đọc giá trị đã lưu, không chạy công thức, không theo liên kết; không đọc macro | `test_formulas_and_special_text_are_data_not_code` |
| Giá trị độc hại (`=HYPERLINK(...)`, `<script>`) | Luôn là chữ thường; giao diện chỉ hiển thị bằng `textContent`; không xuất ngược ra Excel ở 002 | cùng test |
| Tệp hỏng làm lộ lỗi nội bộ | Mọi lỗi đọc đổi thành "Không đọc được tệp Excel này" kèm cách sửa; không lộ đường dẫn hay vết gọi hàm | `import_bad_file` trong TC13 |
| Tệp tạm chứa dữ liệu công ty trên đĩa | Mã không ghi tệp nào; tệp nhỏ nằm trong bộ nhớ, tệp lớn của máy chủ web tự xoá khi đóng (`file.file.close()` trong `finally`) | cùng test: thư mục tạm sau khi chạy trống |
| Nhập một nửa rồi lỗi | Bước nhập kiểm lại toàn bộ từ đầu rồi ghi trong **một giao dịch**; có lỗi thì không ghi dòng nào | TC10 |
| Người khác đổi tệp giữa hai bước | Bước nhập phải gửi lại đúng tệp kèm SHA-256 của bước xem trước; khác mã băm thì từ chối | TC10 |
| Nội dung dòng lọt vào nhật ký | Nhật ký lô chỉ có tên tệp, SHA-256, số dòng; từng nút có nhật ký riêng như tạo tay | TC10 |
| Gọi nhập không đăng nhập, thiếu CSRF, sai quyền, dự án ngoài phạm vi | Dùng `require_permission` (404 dự án ngoài phạm vi, 403 sai quyền) và CSRF chung của 001 | `test_import_permissions`, `test_import_requires_login_and_csrf` |
| Tên tệp độc hại | Chỉ ghi `filename[:200]` vào nhật ký, không dùng làm đường dẫn | đọc mã |

**Rủi ro còn lại (chưa có biện pháp trọn vẹn):**
- Thư viện openpyxl đọc XML bằng bộ phân tích chuẩn; em chưa bật `defusedxml` (chưa cài, xin phép nếu cần). Hai lớp chặn hiện có (giới hạn giải nén 100 MB và 2.000 mục) giảm nguy cơ "billion laughs" nhưng không loại hẳn. Đề nghị cân nhắc cài `defusedxml` khi triển khai thật.
- Giới hạn kích thước đang đặt theo giả định ở mục `IMPORT_*` của `backend/cost_codes.py`; chưa thử với tệp thật của công ty.
- Đọc tệp 25 MB nằm trong bộ nhớ của tiến trình trong lúc xử lý; máy chủ nhỏ có nhiều người nhập cùng lúc cần theo dõi.

## 2. Phạm vi code (TC-G3 cho cây mã)
- Lọc **ở máy chủ** bằng `filter_by_scope`; giao diện không nhận nút ngoài phạm vi. Nút chỉ làm đường dẫn chỉ trả mã, tên, cấp.
- Gọi thẳng `id` nút ngoài phạm vi hoặc nút của dự án khác trả 404 (`test_tc7_direct_id_access_is_404_outside_scope`).
- Ánh xạ chỉ trả những dòng có nút đích trong phạm vi (`test_mapping_permissions_and_scope`).
- Việc đổi `get_scope()` cho DT/KT/MH (A2) làm họ thấy **tên mã** của cả dự án; số liệu vẫn theo quyền riêng ở các spec sau. Đây là quyết định đã được lão đại duyệt (Q17), không phải lỗi.

## 3. Ghi chú khác
- Mã nút trong thùng rác vẫn giữ chỗ; không thể dùng lại mã của nút đã xoá cho đến khi khôi phục hoặc đổi mã (chủ ý, tránh xung đột khi khôi phục).
- Chỉ mục duy nhất từng phần của ánh xạ đã chạy trên SQLite; **chưa chạy trên PostgreSQL** (nằm trong danh sách PostgreSQL chưa kiểm của 001).

## 4. Giao diện và trợ năng (giai đoạn F, 26/11/2026)
Rà theo WCAG 2.1 AA (skill `design:accessibility-review`), bằng đo trong trình duyệt và đọc mã; **chưa thử trình đọc màn hình**.

| Mục | Kết quả |
|---|---|
| Cây mã dùng bàn phím (2.1.1) | Đạt. `role="tree"`, `treeitem`, `aria-level`, `aria-expanded`, `aria-selected`; ↑ ↓ → ← Home End Enter Space; một hàng `tabindex=0` |
| Tên và trạng thái (4.1.2) | Đạt. Cây có `aria-label`; nút ngừng dùng, riêng dự án, chỉ để hiện đường dẫn đều có **chữ**, không chỉ màu (1.4.1); nút bị khoá có `title` nêu lý do |
| Nhãn ô nhập (3.3.2, 1.3.1) | Đạt. Mọi ô nằm trong `label.cb-field`; ô tìm người PM/SM và ô chọn có `aria-label`; nhóm phòng dùng `fieldset` và `legend` |
| Lỗi (3.3.1) | Đạt. Dùng `showFieldErrors` của 001: câu lỗi cạnh ô, `aria-invalid`, `aria-describedby`, `role="alert"` |
| Hộp thoại (2.4.3, 2.1.2) | Đạt (kế thừa 001): bẫy tiêu điểm, Esc đóng, tiêu điểm trả về nút đã mở |
| Kết quả xem trước nhập Excel | `aria-live="polite"` cho trạng thái; bảng lỗi có `caption` ẩn, vùng cuộn có `tabindex=0` và `role="region"` |
| Tương phản chữ (1.4.3) | Đạt. Chữ ngữ cảnh 5,3 đến 6,0:1; khung cảnh báo 5,9:1; chữ lỗi 5,7:1; chữ OK 6,5:1; tiêu đề 8,5:1 |
| Tương phản trạng thái chọn (1.4.11) | **Có lỗi, đã sửa:** viền hàng được chọn (`--brand-200`) chỉ 1,5:1 trên trắng. Thêm thanh xanh đậm bên trái (`--azb-primary`, 8,5:1) |
| Vùng chạm (2.5.5) và cuộn ngang | Đạt ở 375px (`docs/kiem-tra-375px.md`) |
| Ngày (3.3.1) | Cảnh báo "không phải thứ Hai" bằng chữ ngay dưới ô, không chỉ màu |

**Rủi ro bảo mật giao diện:** mọi nội dung người dùng (tên mã, tên dự án, lỗi từ tệp Excel) hiển thị bằng `textContent` qua `h()`; test `test_new_pages_never_build_html_from_strings` cấm `innerHTML` trong mã mới; không có style hay script nội tuyến (CSP). Quyền hiển thị nút lấy từ máy chủ (`permissions` của dự án, `can_edit_catalog`); máy chủ kiểm lại mọi thao tác ghi.
