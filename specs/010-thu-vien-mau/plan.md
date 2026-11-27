# 010 – Kế hoạch triển khai: Thư viện mẫu

- Ngày lập: 27/11/2026 · Căn cứ: `spec.md` (lão đại duyệt 27/11/2026), kiến trúc chung ở `specs/001-nen-tang/plan.md`.
- Nguyên tắc: **tái dùng cái đã có** (`services/files.py`, `services/trash.py`, `services/audit.py`, khung giao diện `ui/`), chỉ thêm phần mới. Không thêm thư viện Python hay JS.

## 1. Dữ liệu (migration `0010`)
Hai bảng mới, đều theo `BaseEntity` (id, người tạo, giờ tạo, số phiên bản R9, xoá mềm R7), không thuộc dự án nào.

| Bảng | Cột riêng | Ràng buộc |
|---|---|---|
| `library_folders` | `parent_id` (khoá ngoại tới chính nó, rỗng = thư mục gốc), `name` (≤ 100), `step_code` (`B0`…`B7`, chỉ có ở 8 thư mục gốc, còn lại rỗng), `deleted_with_id` | duy nhất theo (`parent_id`, tên viết thường) trong số bản ghi chưa xoá (chỉ mục từng phần, như `handovers`); duy nhất `step_code` khi khác rỗng |
| `library_files` | `folder_id`, `original_name`, `stored_name` (duy nhất), `size`, `sha256` (có chỉ mục), `content_type`, `note` (≤ 500), `deleted_with_id` | khoá ngoại `folder_id` |

- 8 thư mục gốc được **tạo ngay trong migration** (`op.bulk_insert`), tên theo `docs/nghiep-vu.md`; chạy lại không tạo trùng nhờ `step_code` duy nhất. Test dựng CSDL tạm bằng `create_all` nên hàm `ensure_root_folders(db)` (idempotent) trong `services/library.py` cũng được gọi ở fixture và lúc khởi động `create_app()`.
- `deleted_with_id` = id thư mục gốc của lần xoá dây chuyền (mục 4). Bản ghi xoá riêng lẻ thì cột này rỗng.
- Độ sâu tối đa 4 cấp kiểm trong dịch vụ (đi ngược `parent_id`), không bằng ràng buộc CSDL.

## 2. Quyền
Hai hành động mới trong `permissions.PERMISSIONS`; thêm cờ vào `Permission`, `can()` đọc cờ (không viết hàm riêng, để Thùng rác và mọi nơi dùng chung một cách kiểm):

| Hành động | Phạm vi | Ai | Cách tính |
|---|---|---|---|
| `library.edit` | system | QT; DT ở ít nhất một dự án; mọi người thuộc phòng CCM | cờ mới `anywhere_roles=(DT)` (vai trò tính nếu có ở **bất kỳ** dự án nào, tổng quát hoá đoạn riêng của `catalog.edit`); cờ mới `ccm_members=True` (thuộc phòng CCM là đủ) |
| `library.view` | system | QT; mọi người có ít nhất một vai trò (hệ thống hoặc dự án); mọi người thuộc phòng CCM | cờ mới `any_role=True` |

- Thêm hai dòng vào bảng quyền ở **spec 000 mục 7** (sửa spec trước, ghi `docs/quyet-dinh.md`).
- `/api/auth/me` (nơi `state.canEditCatalog` lấy dữ liệu) trả thêm `can_view_library`, `can_edit_library` để giao diện ẩn mục menu và nút ghi (TC10).
- Nếu `tests/test_001_permissions.py` có kiểm "mọi hành động trong `PERMISSIONS` đều khớp bảng spec 000" thì cập nhật cùng lúc.

## 3. Dịch vụ `backend/services/library.py`
- `tree(db)`: toàn bộ thư mục chưa xoá kèm số file trực tiếp và số file cả cây con (một truy vấn nhóm, không N+1). Cây nhỏ (vài trăm nút) nên trả cả cây một lần, không phân trang.
- `list_files(db, folder_id, sort)`: tên, loại, dung lượng, ghi chú, người tải (tên), giờ tải; sắp theo tên hoặc ngày tải.
- `create_folder(parent_id, name)`, `rename_folder(id, name, version)`: kiểm tên (bộ ký tự cấm như `files.safe_name` nhưng giới hạn 100 ký tự), trùng tên cùng cha không phân biệt hoa thường, độ sâu ≤ 4, thư mục gốc (`step_code` có giá trị) không đổi tên; số phiên bản cũ thì báo xung đột R9 như các nơi khác.
- `delete_folder(id)`: chặn thư mục gốc; `impact(id)` đếm file và thư mục con để hộp xác nhận nêu số liệu; xoá mềm **cả cây trong một giao dịch**, mọi nút con và file đặt `deleted_with_id` = id thư mục gốc của lần xoá. Nhật ký một dòng cho cả lần xoá.
- `upload(folder_id, files, notes, confirm_duplicates)`: mỗi file qua `files.validate_upload` (kiểm chữ ký nội dung) rồi `files.store_bytes`.
  - **Sửa `services/files.py`:** `validate_upload` nhận thêm `extra_ext=()`; thư viện mẫu truyền `("xlsm",)`. `detect_type` thêm nhánh `xlsm`: zip hợp lệ có mục `xl/` (macro có hay không đều được). `CONTENT_TYPES` thêm `xlsm`. Nơi khác (B0, NCR) không truyền `extra_ext` nên vẫn đúng R10.
  - Trùng `sha256` với file chưa xoá ở bất kỳ thư mục nào: trả `409` kèm tên thư mục đang chứa; giao diện hỏi "Vẫn tải / Huỷ", rồi gửi lại với `confirm_duplicates=true`.
  - Tải nhiều file một lần: mỗi file xử lý riêng, file lỗi báo riêng và các file khác vẫn lưu (file độc lập nhau, khác với nhập Excel "tất cả hoặc không"). Tối đa 20 file mỗi lần, 50 MB mỗi file.
- `download(file_id)`: giống `routes/b0.py::download` (`nosniff`, `no-store`, tên gốc). Không ghi nhật ký (Q-C mặc định).
- `update_note(file_id, note, version)`, `delete_file(file_id)` (xoá mềm).
- Mọi hàm ghi gọi `audit.record(...)` với `action` dạng `library.folder.create|rename|delete`, `library.file.upload|delete`; tóm tắt tiếng Việt, không có nội dung hay mã băm file.

## 4. Thùng rác
- Đăng ký hai loại: `library_folder` ("Thư mục mẫu") và `library_file` ("File mẫu"), `project_column=None`, `restore_action="library.edit"` (đi qua `_can_restore` hiện có, đã hỗ trợ hành động phạm vi hệ thống).
- `restore_guard` thư mục: cha còn trong thùng rác thì từ chối ("Hãy khôi phục thư mục cha trước"); tên đã bị thư mục khác dùng thì báo lỗi nêu tên và cách xử lý. `restore_guard` file: thư mục chứa nó còn trong thùng rác thì từ chối tương tự; trùng mã băm **không** chặn khôi phục.
- **Sửa `services/trash.py`** (cơ chế chung, chỉ thêm trường tuỳ chọn có mặc định): `TrashType.after_restore(db, obj)` gọi trong `restore()` sau khi bỏ `deleted_at`; thư mục dùng nó để khôi phục mọi bản ghi có `deleted_with_id == obj.id` (thư mục con và file) rồi xoá cột này. `TrashType.hide_cascaded` (mặc định tắt) cho `list_trash` bỏ qua bản ghi có `deleted_with_id` khác rỗng, nên Thùng rác chỉ hiện **thư mục gốc của lần xoá** và file xoá riêng lẻ, không hiện từng con.
- Khôi phục dây chuyền kiểm trùng tên từng con; có trùng thì quay lại giao dịch, không khôi phục nửa chừng.

## 5. Đường dẫn (API) `backend/routes/library.py`, đăng ký trong `app.py` với tiền tố `/api`
| Method và đường dẫn | Quyền |
|---|---|
| `GET /library/tree` | `library.view` |
| `GET /library/folders/{id}/files?sort=name` hoặc `uploaded` | `library.view` |
| `POST /library/folders` `{parent_id, name}` | `library.edit` |
| `PATCH /library/folders/{id}` `{name, version}` | `library.edit` |
| `GET /library/folders/{id}/impact` | `library.edit` |
| `POST /library/folders/{id}/delete` | `library.edit` |
| `POST /library/folders/{id}/files` (multipart: files, notes, confirm_duplicates) | `library.edit` |
| `GET /library/files/{id}/download` | `library.view` |
| `PATCH /library/files/{id}` `{note, version}` | `library.edit` |
| `POST /library/files/{id}/delete` | `library.edit` |
- Dùng `require_permission("library.view" | "library.edit")` như `routes/catalog.py` (không có `project_param`). Chưa đăng nhập: 401; thiếu quyền: 403 (R10, TC7).
- Hàm `_read_upload` của `routes/b0.py` chuyển sang `services/files.py` để hai nơi cùng dùng, không chép.
- Thêm các route ghi của `library.py` vào `tests/audited_routes.py` (route ghi phải có nhật ký, TC-G8).

## 6. Cấu hình và triển khai
- Tệp lưu chung thư mục `CCM_FILES_DIR` (đã có), tên ngẫu nhiên; không cần biến môi trường mới nên `.env.example` không đổi. Kiểm tra uvicorn và proxy phía trước không giới hạn thân yêu cầu nhỏ hơn 50 MB; nếu có thì ghi vào `docs/huong-dan/03`.
- Sao lưu: `data/files` đã nằm trong quy trình sao lưu máy chủ, thư viện mẫu dùng chung chỗ đó, chỉ cần ghi chú.

## 7. Giao diện `frontend/static/js/pages/library.js`
- Đường dẫn `/thu-vien-mau`, đăng ký trong `shell.js` (theo mẫu `catalogAccess`, chặn bằng `state.canViewLibrary`), mục menu **"Thư viện mẫu"** ở nhóm "Chung"; chữ ở `texts.js` (`nav.library`, `library.*`), thông báo lỗi mới ở `messages.py` (`folder_name_dup`, `folder_depth`, `folder_root_locked`, `file_duplicate`, `restore_parent_trashed`…).
- Bố cục: trái = cây thư mục (dùng `ui/tree.js` nếu hợp, không thì danh sách lồng thu gọn được), phải = bảng file (`ui/table.js`). Nút "Thư mục mới", "Đổi tên", "Xoá", "Tải file lên" chỉ dựng khi `canEditLibrary`. Khổ 375px: cây thành ô chọn (`ui/select.js`), bảng thành dạng thẻ như các trang khác.
- Tải lên bằng `ui/filepicker.js` (không dùng nút "Chọn tệp" gốc) cộng vùng kéo thả; mỗi file một ô ghi chú; kết quả từng file báo bằng `toast`; trùng mã băm mở `confirmBox` "Vẫn tải / Huỷ".
- Xoá: `confirmBox` với `danger: true`, mô tả lấy từ `/impact` ("Thư mục X cùng 3 thư mục con và 12 file sẽ vào Thùng rác."). Đổi tên: `ask({title, input})`. **Không** `alert/confirm/prompt`, không `style=""`, không `<script>` nội tuyến (CSP).
- Tăng `?v=` của JS/CSS đã sửa trong `index.html`. CSS mới viết theo token có sẵn, đủ chế độ sáng/tối.
- Dòng nhắc "Chỉ tải file mẫu đã ẩn số liệu thật" cố định trên ô tải lên; chữ viết theo skill `design:ux-copy`.
- Quy trình thiết kế: theo `.claude/rules/thiet-ke-giao-dien.md` và `giao-dien-azb.md`; nạp skill `ui-controls` trước khi viết form, `mobile-check` sau khi xong.

## 8. Test (`tests/test_010_library.py`, mỗi TC một test mang mã `tcN`)
- Dùng fixture `tests/world.py` (người dùng QT, DT, CCM, vai trò khác), CSDL tạm, thư mục tệp tạm. File mẫu dựng bằng byte giả hợp lệ (`%PDF-…`, zip có `xl/`).
- TC1 (migration và `ensure_root_folders`), TC2 và TC10 (ma trận quyền QT/DT/CCM/QS/người không vai trò/chưa đăng nhập; `/me` trả cờ đúng), TC3 (thư mục gốc, tên, độ sâu), TC4–TC6 (tải lên, `.xlsm`, sai loại, trùng mã băm), TC7 (tải về, 401/403, tệp không nằm trong `frontend/`), TC8 (xoá dây chuyền, khôi phục, trùng tên), TC9 (nhật ký không chứa nội dung), TC12 (xung đột phiên bản), TC11 (thêm trang mới vào `test_001_static_ui.py`; `test_no_native_dialogs` quét cả file mới).
- Bắt buộc chạy lại **toàn bộ** `scripts\test.bat` vì sửa `permissions.py`, `trash.py`, `files.py`.
- Không có test gọi dịch vụ ngoài hay tốn tiền.

## 9. Tài liệu đi cùng (cùng commit)
`docs/huong-dan/12-thu-vien-mau.md` (mới); sửa `01`, `02`, `03` (giới hạn dung lượng nếu cần), `04`, `docs/nghiep-vu.md`, `docs/so-do-ky-thuat.md` (hai bảng mới), `README.md`, `CLAUDE.md` (dòng hướng dẫn 12), `specs/000` mục 7 (hai quyền) và mục 9 R10 (ngoại lệ `.xlsm`), `specs/README.md`, `docs/quyet-dinh.md`, `specs/010-thu-vien-mau/nghiem-thu.md` (đối chiếu TC1–TC12), `docs/kiem-tra-375px.md` (thêm trang mới).

## 10. Rủi ro và giả định
- **`.xlsm` có macro:** máy chủ không mở, chỉ phát lại byte; tải về luôn `Content-Disposition: attachment` + `nosniff`. Máy người tải về mở bằng Excel sẽ có cảnh báo macro của Office. Chưa có quét virus (Q11 ở spec 000, ngoài phạm vi).
- Sửa `Permission`/`can()` và `TrashType` là thay đổi **cơ chế chung**; chỉ thêm trường có mặc định nên nơi cũ giữ nguyên hành vi, nhưng phải chạy lại toàn bộ test (mục 8).
- Giả định cây nhỏ (dưới vài trăm nút, vài nghìn file); lớn hơn thì phải phân trang danh sách file.
- Không làm: phiên bản file, xem trước nội dung, tìm trong nội dung, thư mục riêng từng dự án (theo spec mục 1 và Q-D).

## 11. Khác với kế hoạch ban đầu (ghi khi làm xong, 27/11/2026)
- `ensure_root_folders` **không** gọi ở `create_app()` (CSDL có thể chưa nâng cấp lúc khởi động); thay vào đó `tree()` gọi nó (idempotent, rẻ). Migration vẫn tạo sẵn 8 thư mục.
- Lỗi mới dùng `services/common.rule(...)` (như các dịch vụ B0–B6) thay vì thêm khoá vào `messages.py`.
- `/trash` thêm tham số `type_prefix` và cho người có `library.edit` xem không cần chọn dự án; trang Thùng rác thêm mục "Thư viện mẫu đã xoá" khi đang chọn dự án.
- Giao diện thêm hai biểu tượng `library` và `download` vào `dom.js`; ô chọn thư mục ở khổ điện thoại dùng `<select>` thường (tự được `ui/select.js` thay bằng menu tuỳ biến).
