# 012 – Danh sách việc: Thư viện mẫu

Làm xong 27/11/2026 (kết quả ở `nghiem-thu.md`). Chỗ làm khác tasks ban đầu: T4 không viết test riêng cho hai trường mới của `TrashType`, chúng được phủ bởi TC8 (khôi phục dây chuyền, Thùng rác chỉ hiện thư mục gốc); T26 kiểm bằng trình duyệt trong ứng dụng, ảnh chụp sáng/tối và 375px.

Căn cứ: `spec.md` và `plan.md` (lão đại duyệt 27/11/2026). Chỉ code theo danh sách này; mỗi việc xong thì đánh dấu. Mỗi nhóm kết thúc bằng chạy test; **toàn bộ** `scripts\test.bat` phải xanh trước khi merge.

## A. Nền (sửa cơ chế chung, làm trước, chạy lại toàn bộ test sau nhóm này)
- [x] T1 Sửa spec 000: thêm hai dòng quyền `library.view`, `library.edit` vào mục 7; ghi ngoại lệ `.xlsm` của thư viện mẫu vào R10 (mục 9); ghi `docs/quyet-dinh.md`.
- [x] T2 `permissions.py`: thêm cờ `anywhere_roles`, `ccm_members`, `any_role` vào `Permission`; `can()` đọc cờ; khai `library.view`, `library.edit`. Test hồi quy: các quyền cũ giữ nguyên kết quả (`catalog.edit` vẫn đúng sau khi tổng quát hoá đoạn "vai trò ở bất kỳ dự án").
- [x] T3 `services/files.py`: `validate_upload(..., extra_ext=())`, nhánh `xlsm` trong `detect_type`, `CONTENT_TYPES["xlsm"]`; chuyển `_read_upload` từ `routes/b0.py` sang `files.py` (route B0 gọi lại, hành vi giữ nguyên).
- [x] T4 `services/trash.py`: thêm `TrashType.after_restore` và `TrashType.hide_cascaded` (mặc định không đổi hành vi), kèm test với mô hình giả sẵn có ở `test_001_trash.py`.
- [x] T5 Chạy `scripts\test.bat` toàn bộ: phải xanh như trước khi sửa.

## B. Dữ liệu
- [x] T6 `models/library.py` (`LibraryFolder`, `LibraryFile`), đăng ký trong `models/__init__.py`.
- [x] T7 Migration `0013` tạo hai bảng, chỉ mục duy nhất từng phần, và 8 thư mục gốc B0–B7 (tên theo `docs/nghiep-vu.md`); thử `upgrade` rồi `downgrade` trên CSDL tạm.
- [x] T8 `services/library.py::ensure_root_folders(db)` idempotent; gọi ở `create_app()` và fixture test.

## C. Dịch vụ và API
- [x] T9 `services/library.py`: `tree`, `list_files`, `create_folder`, `rename_folder` (tên, trùng, độ sâu ≤ 4, thư mục gốc khoá, phiên bản R9).
- [x] T10 `services/library.py`: `impact`, `delete_folder` (xoá dây chuyền một giao dịch, `deleted_with_id`), `delete_file`, `update_note`.
- [x] T11 `services/library.py`: `upload` (nhiều file, từng file xử lý riêng, trùng mã băm trả 409 kèm thư mục chứa, `confirm_duplicates`, tối đa 20 file) và `download`.
- [x] T12 Mọi hàm ghi gọi `audit.record` (`library.folder.create|rename|delete`, `library.file.upload|delete`); không ghi nội dung hay mã băm.
- [x] T13 Đăng ký Thùng rác `library_folder`, `library_file` (guard cha còn trong thùng, trùng tên, `after_restore` khôi phục cây con trong một giao dịch, `hide_cascaded`).
- [x] T14 `routes/library.py` đủ 10 đường dẫn ở plan mục 5; đăng ký trong `app.py`; thêm route ghi vào `tests/audited_routes.py`; thông báo lỗi tiếng Việt mới ở `messages.py`.
- [x] T15 `/api/auth/me` trả `can_view_library`, `can_edit_library`.

## D. Test (`tests/test_012_library.py`, mỗi TC một hàm `test_tcN_...`)
- [x] T16 Dựng dữ liệu nền ở `tests/world.py` nếu thiếu: người DT, người thuộc phòng CCM, người chỉ có vai trò khác, người chưa có vai trò. File giả `%PDF-…`, zip có `xl/`; thư mục tệp tạm; cô lập `.env`.
- [x] T17 TC1, TC2, TC3, TC10 (khởi tạo, ma trận quyền gồm cờ `/me`, thư mục gốc và tên/độ sâu).
- [x] T18 TC4, TC5, TC6, TC7 (tải lên gồm `.xlsm`, file sai loại/đổi đuôi/quá 50 MB/tên có ký tự đường dẫn, trùng mã băm, tải về 401/403 và tệp không nằm trong `frontend/`).
- [x] T19 TC8, TC9, TC12 (xoá và khôi phục dây chuyền, trùng tên khi khôi phục, nhật ký không lộ nội dung, xung đột phiên bản).
- [x] T20 Chạy `scripts\test.bat tests\test_012_library.py` xanh, rồi toàn bộ xanh.

## E. Giao diện (nạp `ui-controls` trước; theo `thiet-ke-giao-dien.md`)
- [x] T21 Chữ giao diện ở `texts.js` (`nav.library`, `library.*`), mục menu "Thư viện mẫu" trong nhóm "Chung" của `navLinks()` và đường dẫn `/thu-vien-mau` ở `shell.js`, `state.canViewLibrary`, `state.canEditLibrary` lấy từ `/me`.
- [x] T22 `pages/library.js`: cây thư mục + bảng file, nút ghi chỉ dựng khi `canEditLibrary`; tạo, đổi tên (`ask`), xoá (`confirmBox`, `danger: true`, số liệu từ `impact`); trạng thái rỗng viết theo `design:ux-copy`.
- [x] T23 Tải lên bằng `ui/filepicker.js` + kéo thả, ghi chú mỗi file, báo kết quả từng file, hộp "Vẫn tải / Huỷ" khi trùng; dòng nhắc "Chỉ tải file mẫu đã ẩn số liệu thật".
- [x] T24 CSS theo token ở `components.css`/`layout.css`/`skin.css`, đủ sáng và tối; tăng `?v=` trong `index.html`.
- [x] T25 Thêm trang mới vào `test_001_static_ui.py` (TC11: không hộp thoại gốc, không `style=`), chạy lại `test_no_native_dialogs`.
- [x] T26 Kiểm bằng trình duyệt: máy chủ thử cổng khác 8100, CSDL tạm, đăng nhập QT và một người chỉ xem; chụp sáng/tối và 375px (skill `mobile-check`); không lỗi console, không tràn ngang.

## F. Tài liệu và đóng việc
- [x] T27 `docs/huong-dan/14-thu-vien-mau.md` (mới); sửa `01`, `02`, `03` (giới hạn dung lượng nếu có), `04`; `docs/nghiep-vu.md`, `docs/so-do-ky-thuat.md`, `docs/kiem-tra-375px.md`; `README.md`, `CLAUDE.md` (dòng hướng dẫn 14 và trạng thái), `.claude/rules/giao-dien-azb.md` nếu thêm mục menu.
- [x] T28 `specs/012-thu-vien-mau/nghiem-thu.md` đối chiếu TC1–TC12 với tên test; cập nhật `specs/README.md` (trạng thái, số test).
- [x] T29 Chạy toàn bộ `scripts\test.bat` lần cuối rồi dùng skill `commit-merge` (không `push`).

## Thứ tự và phụ thuộc
A → B → C → D (có thể viết test song song với C) → E → F. E cần C xong; T26 cần E xong.

## Ghi chú
- Không thêm thư viện; không tải tệp ngoài.
- Nếu `test_001_permissions.py` có kiểm "mọi quyền khai trong `PERMISSIONS` khớp bảng spec 000", làm T1 trước T2.
