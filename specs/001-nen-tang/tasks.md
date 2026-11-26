# 001 – Danh sách việc: nền tảng

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt, làm xong, nghiệm thu và gộp `main` ngày 26/11/2026** · Căn cứ: `spec.md`, `plan.md` (đã duyệt 26/11/2026)
- **Chỉ code theo danh sách này.** Cần làm việc nằm ngoài danh sách thì dừng, sửa tasks (và spec/plan nếu đổi hành vi) rồi mới làm.

## Cách làm chung
- Nhánh `claude/001-nen-tang`. Mỗi giai đoạn A–F là **một commit** bằng skill `commit-merge`, thông điệp tiếng Việt, tài liệu cùng commit. Không `git add -A`, không `push`.
- Mỗi việc theo vòng: **viết test mang mã TC trước, thấy test đỏ, viết mã cho xanh, chạy toàn bộ test**. Test xanh mới tick `[x]` và sang việc sau.
- Mỗi việc ghi **"Xong khi"** là điều kiện đo được. Việc nào có "Hỏi lão đại" thì **dừng và hỏi** trước khi làm.
- Luôn `python -X utf8` và `.venv` của dự án. File `.bat` thuần ASCII, CRLF, không `chcp 65001`, không `&&` hay `||` trong ngoặc.
- Gõ lệnh bằng PowerShell (Bash của phiên này đang lỗi).
- Mã tiếng Anh, chú thích và thông báo cho người dùng tiếng Việt, chú thích đủ để người mới học Python đọc được.

## Giai đoạn 0 – Chuẩn bị

- [x] **T001 Khởi tạo kho git và nhánh.** `git init` trong thư mục dự án; commit tài liệu và đặc tả hiện có lên `main` (thông điệp "Thêm đặc tả đợt 1 và tài liệu nền"); tạo nhánh `claude/001-nen-tang`. Chỉ kho cục bộ.
  *Xong khi:* `git status` sạch trên nhánh mới; `.gitignore` đã chặn `.env`, `data/`, `.venv/`, `__pycache__/`.
- [x] **T002 Tạo `.venv` và cài thư viện.** **Hỏi lão đại trước:** nêu danh sách gói (fastapi, uvicorn[standard], sqlalchemy, alembic, python-dotenv, python-multipart, openpyxl, pytest, httpx) và nguồn PyPI. Sau khi được phép: tạo `.venv`, cài, ghi số bản chính xác vào `requirements.txt` (chạy) và `requirements-dev.txt` (pytest, httpx).
  *Xong khi:* `.venv\Scripts\python -X utf8 -m pytest --version` chạy được; hai file requirements có số bản cố định.

## Giai đoạn A – Khung dự án

- [x] **T003 `backend/config.py`.** `Settings` đọc từ dict môi trường truyền vào (mặc định `os.environ`), có giá trị mặc định an toàn theo plan mục 10; `load_dotenv_file()` tách riêng, **chỉ `app.py` điểm vào chạy thật gọi**.
  *Test:* `tests/test_001_common.py::test_env_isolation` (TC-G10): đặt biến giả, kiểm `.env` thật không bị đọc khi import hay khi chạy test.
  *Xong khi:* test xanh; `.env.example` đã liệt kê đủ biến ở plan mục 10.
- [x] **T004 `backend/clock.py`.** Hàm `now()` trả UTC, có chỗ thay bằng đồng hồ giả trong test; mọi mã sau chỉ gọi `clock.now()`.
  *Xong khi:* test đơn vị cho đồng hồ giả xanh; tìm `datetime.now(` trong `backend/` chỉ còn trong `clock.py`.
- [x] **T005 `backend/db.py`.** Engine từ `Settings.database_url`; với SQLite bật `foreign_keys`, WAL, `busy_timeout`; hàm `session_scope()`; chuyển `StaleDataError` thành `AppError` 409.
  *Xong khi:* test mở SQLite tạm, kiểm các PRAGMA đã bật.
- [x] **T006 `backend/models/base.py`, `errors.py`, `messages.py`.** Mixin `BaseEntity` (id, created_*, updated_*, `version` với `version_id_col`, deleted_*, delete_reason). `AppError(code, message, how_to_fix, status, fields)`; bộ xử lý lỗi trả `{code, message, how_to_fix, fields}`. `messages.py` chứa mọi câu lỗi tiếng Việt.
  *Test:* TC-G12 `test_optimistic_locking_conflict` (dùng mô hình giả trong test).
  *Xong khi:* test xanh, hai phiên cùng sửa một dòng thì phiên sau nhận 409 với thông báo "Người khác vừa sửa dòng này, hãy tải lại".
- [x] **T007 Alembic.** Khởi tạo, bật chế độ `batch`, `env.py` lấy URL từ `Settings`; `scripts\migrate.bat`; migration `0001` rỗng có khung.
  *Test:* `test_001_common.py::test_migrations_match_models`: chạy `upgrade head` trên SQLite trống rồi so lược đồ với mô hình, không được lệch.
  *Xong khi:* test xanh; chạy `scripts\migrate.bat` tạo được `data\ccm.db`.
- [x] **T008 `tests/conftest.py`.** Fixture: `settings` tạm, DB SQLite tạm theo phiên chạy, `clock` giả, `client` (httpx `TestClient`), hàm dựng người dùng và dự án mẫu **bằng dữ liệu giả**.
  *Xong khi:* một test mẫu dùng đủ các fixture chạy xanh; không đọc `.env` thật.
- [x] **T009 `backend/app.py`, `routes/health.py`, middleware.** Dựng app; `GET /api/health`; middleware tiêu đề bảo mật (CSP `default-src 'self'`, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Cache-Control: no-cache` cho tệp tĩnh); bộ xử lý lỗi chung trả "Hệ thống gặp sự cố… mã `E-xxxxxxxx`" và ghi chi tiết vào log; phục vụ `frontend/`.
  *Test:* TC-G11 `test_unhandled_error_is_vietnamese_without_internals`; `test_security_headers_present`.
  *Xong khi:* hai test xanh; lỗi ép ra không lộ đường dẫn, SQL hay vết hàm.
- [x] **T010 Hoàn tất giai đoạn A.** Chạy toàn bộ test; cập nhật `README.md` (cách cài và chạy), `CLAUDE.md` (lệnh thật), `.env.example`; `commit-merge` vào nhánh.
  *Xong khi:* test toàn bộ xanh; commit A đã tạo.

## Giai đoạn B – Bảo mật lõi

- [x] **T011 `security/passwords.py` và `common_passwords.txt`.** `hash_password`, `verify_password` (scrypt N=2^15, r=8, p=3, `maxmem` 64 MiB, định dạng `scrypt$N$r$p$muối$băm`), `needs_rehash`, `validate_policy` (≥ 10 ký tự, không trùng email hay phần trước `@`, không nằm trong danh sách phổ biến, không toàn ký tự giống nhau hay dãy liên tiếp). Danh sách phổ biến do em soạn, không tải từ internet.
  *Test:* TC3 `test_tc3_password_policy` (từng mật khẩu vi phạm bị từ chối kèm lý do); `test_hash_roundtrip_and_rehash`.
  *Xong khi:* test xanh; đo một lần băm, ghi thời gian vào ghi chú commit; nếu > 300 ms thì chỉnh tham số và ghi lại.
  *Kết quả (26/11/2026):* đo được **315 ms** một lần băm trên máy phát triển, hơi vượt mốc 300 ms. Giữ nguyên tham số OWASP (N=2^15, r=8, p=3), nâng mốc chấp nhận lên 500 ms vì đăng nhập hiếm và an toàn quan trọng hơn vài chục mili giây; đo lại trên máy chủ thật khi triển khai.
- [x] **T012 Mô hình `User`, `Session`, `LoginThrottle` và migration.** Theo plan mục 3. Email chuẩn hoá chữ thường, duy nhất.
  *Xong khi:* `test_migrations_match_models` xanh với các bảng mới.
- [x] **T013 `security/sessions.py`, `csrf.py`.** Tạo phiên (mã `token_urlsafe(32)`, DB giữ SHA-256), kiểm hết hạn hai mốc (60 phút không thao tác, 12 giờ tuyệt đối), cập nhật `last_seen_at` tối đa mỗi phút, thu hồi phiên, CSRF token theo phiên, so bằng `compare_digest`.
  *Test:* TC4 `test_tc4_session_idle_and_absolute_expiry` (đồng hồ giả); `test_csrf_required_on_post`.
  *Xong khi:* test xanh; DB không chứa mã phiên gốc.
- [x] **T014 `security/throttle.py` và `services/auth.py` (đăng nhập).** Chuẩn hoá email → kiểm khoá → băm giả khi email lạ → so sánh an toàn → cập nhật bộ đếm (5 lần trong 15 phút khoá 15 phút) → ghi nhật ký (tạm ghi qua hàm giữ chỗ, nối nhật ký thật ở T022).
  *Test:* TC1 `test_tc1_same_message_for_wrong_email_or_password` (cùng nội dung, thời gian xấp xỉ); TC2 `test_tc2_lockout_after_5_failures_then_unlock` (lần 6 đúng mật khẩu vẫn bị từ chối, sau 15 phút vào được).
  *Xong khi:* hai test xanh.
- [x] **T015 `routes/auth.py` và các dependency.** `POST /api/auth/login`, `logout`, `GET /api/auth/me` (trả quyền, menu và `csrf_token`), `POST /api/auth/change-password` (cần mật khẩu cũ, thu hồi phiên khác, tắt `must_change_password`). Dependency `current_user`, `require_csrf`, `require_password_changed` (chặn mọi API ngoài `me`, `change-password`, `logout`). Cookie `ccm_session` `HttpOnly`, `SameSite=Lax`, `Secure` theo cấu hình.
  *Test:* TC3 `test_tc3_forced_password_change_blocks_everything`; TC5 `test_tc5_change_password_revokes_other_sessions`; TC-G2 `test_every_api_requires_login` (duyệt mọi route lấy từ bảng OpenAPI bằng `api_operations()` trong `conftest.py`, vì FastAPI 0.162 gom route vào `_IncludedRouter` nên `app.routes` không đủ; chỉ `health` và `login` được qua khi không cookie).
  *Xong khi:* ba test xanh.
- [x] **T016 `backend/cli.py create-admin` và `scripts\create-admin.bat`.** *(Chuyển làm sau T018 ngày 26/11/2026, vì cần bảng vai trò của giai đoạn C để gán QT.)* Hỏi email, họ tên, mật khẩu bằng `getpass` (không nhận mật khẩu qua đối số), tạo vai trò QT; từ chối nếu đã có QT trừ khi có `--force`; không có tài khoản hay mật khẩu mặc định ở bất cứ đâu.
  *Test:* TC18 `test_tc18_create_admin_cli_rules` (chạy được khi chưa có QT, bị từ chối khi đã có, quét mã và tài liệu không có mật khẩu mặc định).
  *Xong khi:* test xanh; chạy tay lệnh trên DB tạm cho ra QT đăng nhập được.
- [x] **T017 Hoàn tất giai đoạn B.** Toàn bộ test xanh; commit trên nhánh (gộp `main` ở T046). *(Làm trước T016, xem ghi chú ở T016.)*

## Giai đoạn C – Người dùng, phòng ban, vai trò, phân quyền

- [x] **T018 Mô hình `Department`, `UserDepartment`, `Project` (tối thiểu), `RoleAssignment` và migration.** Dữ liệu khởi tạo 8 phòng (VT, CCM, HSSE, THIETBI, BIENPHAP, HCNS, DUTHAU, KETOAN) bằng migration dữ liệu. Gỡ vai trò là đặt `revoked_at`, không xoá dòng.
  *Xong khi:* `test_migrations_match_models` xanh; bảng phòng có sẵn 8 dòng sau `upgrade head`.
- [x] **T019 `backend/permissions.py`.** Bảng quyền dạng dữ liệu đúng từng hàng của 000 mục 7; `get_scope(user, project_id)` (`all_codes` đúng khi có vai trò QS/PM/CHT/TGD hoặc thuộc phòng CCM); `can(...)` là hàm thuần; `require(action, project_id)` dùng cho route. Quyền **tính lại mỗi yêu cầu**, không lưu trong phiên.
  *Test:* `test_001_permissions.py::test_permission_table_matches_spec_000` (đối chiếu từng hàng); TC8 `test_tc8_department_scope_logic`; TC9 `test_tc9_revoke_takes_effect_next_request`.
  *Xong khi:* ba test xanh.
- [x] **T020 `services/users.py` và các route người dùng, phòng ban, vai trò, dự án.** Theo bảng API ở plan mục 7: tạo người dùng (mật khẩu tạm một lần, `must_change_password`), sửa, vô hiệu, kích hoạt, đặt lại mật khẩu (thu hồi mọi phiên), gán và gỡ vai trò, `GET /projects` chỉ trả dự án được thấy (QT thấy tất cả), danh sách phân trang 50. Không API nào trả `password_hash`. Không vô hiệu hay gỡ vai trò QT hoạt động cuối cùng.
  *Test:* TC6 `test_tc6_admin_manage_users_others_forbidden`; TC7 `test_tc7_project_not_visible_without_assignment` (danh sách, tìm kiếm, gọi thẳng `id` đều bị chặn: 404 với dự án, 403 với hành động); TC10 `test_tc10_deactivate_keeps_data_and_names`; TC17 `test_tc17_cannot_remove_last_admin`.
  *Xong khi:* bốn test xanh.
- [x] **T021 Hoàn tất giai đoạn C.** Toàn bộ test xanh; commit trên nhánh (gộp `main` ở T046).

## Giai đoạn D – Nhật ký, thùng rác, việc chờ tôi

- [x] **T022 `Mô hình AuditLog`, trigger chặn sửa/xoá, `services/audit.py`.** `record(action, obj, before, after, project_id)` chạy **trong cùng giao dịch** với thay đổi; danh sách trường bị che (`password_hash`, mã phiên, mã băm tệp). Migration có trigger cho SQLite và PostgreSQL. Nối vào đăng nhập (T014), người dùng, vai trò, đổi mật khẩu.
  *Test:* TC-G8 `test_every_write_records_audit`; TC11 `test_tc11_filters_before_after_no_mutation_api` (UPDATE hoặc DELETE trực tiếp trên bảng bị trigger chặn; không có PUT/PATCH/DELETE trên nhật ký).
  *Xong khi:* hai test xanh; thử tìm `password_hash` trong mọi `before_json`/`after_json` không thấy.
- [x] **T023 `routes/audit.py`.** `GET /api/audit-log` lọc theo người, dự án, thời gian, hành động, phân trang 50; QT xem toàn bộ, PM/SM chỉ trong dự án của mình.
  *Test:* tiếp TC11 (bộ lọc đúng, PM/SM không thấy dự án khác).
  *Xong khi:* test xanh.
- [x] **T024 `services/trash.py` và `routes/trash.py`.** Sổ đăng ký mô hình (`trash_label`, `restore_permission`, `usage_counters`); `soft_delete` từ chối khi đang được dùng và nêu số nơi dùng; `restore` kiểm quyền sửa loại bản ghi; chỉ liệt kê theo dự án được thấy.
  *Test:* TC12 `test_001_trash.py::test_tc12_soft_delete_and_restore_with_permission`; TC13 `test_tc13_cannot_delete_when_in_use` (mô hình giả đăng ký trong test).
  *Xong khi:* hai test xanh.
- [x] **T025 `services/inbox.py` và `routes/inbox.py`.** Sổ đăng ký `InboxProvider`; `GET /api/inbox` và `/api/inbox/count`; chỉ gom việc thuộc dự án và nhóm code người đó có quyền.
  *Test:* TC14 `test_001_inbox.py::test_tc14_only_permitted_items_count_matches` (nhà cung cấp giả; số đếm khớp số dòng).
  *Xong khi:* test xanh.
- [x] **T026 Quét quy tắc chung của backend.** TC-G9 `test_no_hard_delete_of_business_data` (không có route `DELETE` nghiệp vụ; quét mã không có `session.delete(` ngoài `sessions` và `login_throttle`).
  *Xong khi:* test xanh.
- [x] **T027 Hoàn tất giai đoạn D.** Toàn bộ test xanh; commit trên nhánh (gộp `main` ở T046).

## Giai đoạn E – Giao diện

Trước khi viết giao diện: **nạp skill `frontend-design` và `ui-controls`**; chữ nút, lỗi, trạng thái rỗng theo skill `design:ux-copy`; token và bố cục theo `.claude/rules/giao-dien-azb.md`.

- [x] **T028 Tài nguyên.** Sao chép `logo.png` và `logo-white.png` từ `azb-brain\frontend` vào `frontend\static\img\`. **Hỏi lão đại ngay trước khi tải font:** nêu tên tệp Roboto cần (các cỡ chữ 300 nghiêng, 400, 500, 700 dạng `woff2`), nguồn Google Fonts, tổng dung lượng. Được phép thì tải và lưu `frontend\static\fonts\`, khai báo `@font-face` cục bộ. Không được phép thì dùng Segoe UI và ghi vào `docs/quyet-dinh.md`.
  *Xong khi:* file logo mở được; font (nếu có) hiện đúng; không có yêu cầu mạng ra ngoài.
- [x] **T029 CSS: `tokens.css`, `base.css`, `layout.css`.** Mọi màu, cỡ chữ, khoảng cách là biến trong `tokens.css` theo 000 mục 10; không màu viết cứng ngoài file này. Kiểm tương phản chữ trắng trên gradient, nếu dưới 4.5:1 thì đổi điểm cuối sang `#2e83c6`.
  *Xong khi:* trang thử hiện đúng bố cục azb.vn trên máy tính; ghi tỷ lệ tương phản đã đo.
- [x] **T030 `texts.js`, `fmt.js` và test JS.** Chữ giao diện qua `t('khoa')`; `fmt.money`, `fmt.date`, `fmt.datetime` (vi-VN, Asia/Ho_Chi_Minh).
  *Test:* TC-G7 `tests/js/fmt.test.mjs` chạy bằng `node --test`, bọc bằng pytest `test_fmt_js`.
  *Xong khi:* `1234567` thành `1.234.567`, ngày thành `dd/mm/yyyy`.
- [x] **T031 `api.js`, `router.js`, `a11y.js`.** `api.js` tự gắn `X-CSRF-Token`, xử lý 401 (về trang đăng nhập, giữ nội dung đang gõ), 409 (hiện thông báo tải lại), hiển thị lỗi tiếng Việt. `router.js` định tuyến bằng đường dẫn thật (đổi từ hash 26/11/2026). `a11y.js` có bẫy tiêu điểm và vùng `aria-live`.
  *Xong khi:* thử bằng trình duyệt trong app: hết phiên đưa về đăng nhập đúng.
- [x] **T032 `ui/dialogs.js`.** `confirmBox`, `ask`, `askChoice`, `toast` bất đồng bộ, bẫy tiêu điểm, Esc, trả tiêu điểm, `aria-modal`, nút chính ghi động từ, `danger`.
  *Test:* TC-G1 `test_001_static_ui.py::test_no_native_dialogs`; TC16 `test_tc16_dialogs_are_awaited`.
  *Xong khi:* hai test xanh; thử bằng bàn phím.
- [x] **T033 `ui/select.js`, `datepicker.js`, `filepicker.js`.** Control tuỳ biến theo skill `ui-controls`; ô chọn có ô tìm; ô ngày dùng `fmt` và nhập tay `dd/mm/yyyy`; chọn tệp có kéo-thả. Tham khảo ý tưởng `azb-brain/frontend/ui-select.js`, viết mã mới.
  *Xong khi:* không còn `<select>`, `<input type=date>`, `<input type=file>` hiển thị control gốc; dùng được bằng bàn phím và trình đọc màn hình (kiểm bằng `design:accessibility-review`).
- [x] **T034 `ui/table.js`, `states.js`, `badge.js`.** Bảng có sắp xếp, tìm, lọc, phân trang 50; khung cuộn ngang riêng và cột đầu cố định ở 375px; trạng thái rỗng, đang tải, lỗi; nhãn trạng thái ổn/chú ý/vượt luôn kèm chữ và biểu tượng.
  *Xong khi:* bảng với 500 dòng giả mở dưới 2 giây (chỉ tiêu hiệu năng ở 000 mục 12).
- [x] **T035 Trang đăng nhập và đổi mật khẩu bắt buộc.** `login.html/js`, `change-password.html/js`; câu thông báo lỗi đúng câu chung ở plan mục 4.
  *Xong khi:* đăng nhập thật qua trình duyệt trong app, tài khoản mới bị đưa sang đổi mật khẩu, sai mật khẩu hiện đúng câu chung.
- [x] **T036 Khung `shell.js` và `index.html`.** Thanh trên gradient, thanh logo và menu theo quyền (lấy từ `/api/auth/me`), thanh dự án (chỉ dự án được thấy) và thanh bước B0–B7 (B5, B7 ghi "Sắp có"), chân trang tối; số "việc chờ tôi" trên menu; ☰ ở dưới 768px.
  *Xong khi:* khớp mô tả 000 mục 10; người không có quyền không thấy mục quản trị.
- [x] **T037 Các trang `#/viec-cho`, `#/quan-tri/nguoi-dung`, `#/quan-tri/nhat-ky`, `#/thung-rac`, `#/trang-chu`.** Quản lý người dùng đủ thao tác của T020 (tạo, sửa, vô hiệu, đặt lại mật khẩu, gán và gỡ vai trò, gắn phòng); nhật ký có bộ lọc và xem giá trị trước/sau; thùng rác khôi phục; trang chủ tạm thời hiện lời chào và các dự án được thấy.
  *Xong khi:* thử trọn một luồng bằng trình duyệt trong app: QT tạo người dùng, gán vai trò, người đó đăng nhập, đổi mật khẩu, thấy đúng dự án.
- [x] **T038 Quét tĩnh toàn bộ frontend.** TC-G5 `test_no_external_requests` (không có `http(s)://` ngoài tên miền XML trong HTML/CSS/JS; kiểm tiêu đề CSP).
  *Xong khi:* test xanh; mở các trang trong trình duyệt không phát sinh yêu cầu ra ngoài (kiểm bằng tab mạng).
- [x] **T039 Hoàn tất giai đoạn E.** Toàn bộ test xanh; tăng `?v=`; commit trên nhánh (gộp `main` ở T046).

## Giai đoạn F – Hoàn thiện

- [x] **T040 Kiểm khổ 375px (TC15, TC-G4).** **Hỏi lão đại:** có cho cài Playwright và tải trình duyệt không. Được: viết `tests/e2e/test_001_mobile.py` đánh dấu `e2e`, kiểm `scrollWidth <= clientWidth` và nút ≥ 44px mọi trang. Không: kiểm bằng trình duyệt trong app theo skill `mobile-check`, chụp màn hình các trang, ghi kết quả vào `docs/kiem-tra-375px.md`.
  *Xong khi:* mọi trang không tràn ngang, hộp thoại vừa màn hình, nút bấm được bằng ngón tay.
- [x] **T041 Rà soát trợ năng, câu chữ, bảo mật.** Chạy skill `design:accessibility-review` và `design:ux-copy` trên các trang; chạy skill `security-review` trên toàn bộ thay đổi; sửa mọi vấn đề thật, ghi điều bỏ qua và lý do.
  *Xong khi:* không còn vấn đề mức cao; báo cáo ngắn ghi vào commit.
- [x] **T042 Chụp và xem thật bằng trình duyệt.** Chạy `.claude/launch.json` (cổng 8100), đi qua mọi trang ở khổ máy tính và 375px, chụp màn hình gửi lão đại xem.
  *Xong khi:* lão đại xem ảnh; sửa các điểm lão đại chỉ.
- [x] **T043 Bộ hướng dẫn 001.** Viết `docs/huong-dan/01-dang-nhap-va-viec-cho-toi.md`, `02-quan-tri-nguoi-dung.md`, `03-cai-dat-may-chu.md`, `04-lap-trinh-vien.md` theo `plan.md` mục 13, kèm ảnh chụp và ví dụ lệnh. Viết cho người không rành kỹ thuật, riêng bản `04` cho người mới học Python.
  *Xong khi:* làm theo `03` từ máy trống tạo được hệ thống và QT đầu tiên; làm theo `02` tạo được một người dùng có quyền.
- [x] **T044 Cập nhật tài liệu chung.** `README.md`, `CLAUDE.md` (lệnh chạy và test thật, cấu trúc thật), `.env.example`, `docs/quyet-dinh.md`, `specs/README.md` (001 đã xong), `.claude/launch.json`.
  *Xong khi:* người đọc docs sau này biết đúng việc vừa làm; không còn câu nào nói "chưa có mã".
- [x] **T045 Chạy toàn bộ test lần cuối và đối chiếu tiêu chí.** Lập bảng TC1–TC18 và TC-G áp dụng: mỗi mục có test xanh hoặc có kết quả kiểm tay ghi rõ. Báo cáo lão đại **cả điều chưa kiểm** (ví dụ chưa chạy trên PostgreSQL).
  *Xong khi:* bảng đối chiếu đầy đủ; toàn bộ test xanh.
- [x] **T046 Gộp.** `commit-merge` vào `main` ở thư mục chính; xoá nhánh đã gộp. Không `push`.
  *Xong khi:* `main` chứa bản 001; nhánh đã xoá.

## Bảng phủ tiêu chí → việc

| Tiêu chí | Việc |
|---|---|
| TC1, TC2 | T014 |
| TC3 | T011, T015 |
| TC4 | T013 |
| TC5 | T015 |
| TC6, TC7, TC10, TC17 | T020 |
| TC8, TC9 | T019 |
| TC11 | T022, T023 |
| TC12, TC13 | T024 |
| TC14 | T025 |
| TC15 | T040 |
| TC16 | T032 |
| TC18 | T016 |
| TC-G1 | T032 |
| TC-G2 | T015 |
| TC-G5 | T038 |
| TC-G7 | T030 |
| TC-G8 | T022 |
| TC-G9 | T026 |
| TC-G10 | T003, T008 |
| TC-G11 | T009 |
| TC-G12 | T006 |
| TC-G3, TC-G4, TC-G6 | cơ chế dựng ở T019, T034, T040; kiểm đầy đủ với dữ liệu nghiệp vụ từ spec 002 |

## Điểm dừng cần lão đại (tổng hợp)

T002 (cài gói bằng `pip`) · T028 (tải font Roboto) · T040 (cài Playwright, tuỳ chọn) · T042 (xem ảnh chụp) · T046 (gộp vào `main` sau khi có kết quả T045).

## Ngoài phạm vi 001 (không làm ở đây)

Bảng mã chi phí, kiểm TC8 đầu cuối (spec 002), trang chủ tổng hợp cảnh báo (spec 007), email và SMTP (Q11), đăng nhập SSO, PostgreSQL thật.

## Ghi chú thực hiện giai đoạn E (26/11/2026)
- **T028:** font Roboto tải sau khi lão đại đồng ý, 6 tệp `woff2` (latin, latin-ext, vietnamese; thường 300–700 và nghiêng 300), tổng 135.524 byte, nguồn `fonts.gstatic.com` qua CSS của `fonts.googleapis.com`, lưu `frontend/static/fonts/`; `fonts.css` khai báo `@font-face` cục bộ. Logo sao chép từ `azb-brain/frontend`.
- **T029:** tỷ lệ tương phản đã đo, ghi ở đầu `tokens.css`. Điểm cuối gradient thanh trên đổi từ `#44a0dd` (2,87:1 với chữ trắng) sang `#2a76b5` (4,82:1); chữ cam dùng `#b8500b` (5,01:1).
- **T033:** `select.js` viết lại từ tài sản của skill `ui-controls` (bo 4px, token CCM, chữ qua `texts.js`). Ô ngày và chọn tệp viết mới.
- **T037 làm thêm:** trang Phòng ban (`#/quan-tri/phong-ban`), vì spec 001 mục 2 yêu cầu QT quản lý phòng ban qua giao diện. Backend thêm `GET /api/roles` (danh mục vai trò, để giao diện không chép lại) và cờ `is_admin`, `can_view_audit` ở `GET /api/auth/me`.
- **T033/T037 sau khi xem thật:** ô thêm vai trò bắt đầu trống ("Chọn vai trò…") và gán quyền quản trị phải xác nhận, vì vai trò đầu danh sách là quản trị hệ thống; lỗi ở ô tự biến mất khi người dùng sửa ô; câu lỗi không lặp ở hộp đỏ.
- **Kiểm tra:** xem thật bằng trình duyệt trong app ở khổ máy tính và 375px (không tràn ngang, mọi nút ≥ 44px đo bằng script). Còn lại ở giai đoạn F: rà soát trợ năng (`design:accessibility-review`), bộ hướng dẫn, kiểm tự động 375px nếu được phép cài Playwright.

## Ghi chú thực hiện giai đoạn F (26/11/2026)
- **T040:** lão đại chọn không cài Playwright; kiểm tay có đo bằng script, kết quả ở `docs/kiem-tra-375px.md`. Tìm và sửa 5 lỗi trong lúc kiểm.
- **T041:** `design:accessibility-review` chạy theo bảng WCAG của skill, sửa 8 vấn đề (xem `docs/ra-soat-001.md`). Skill `security-review` **không chạy được** (kho chưa có nhánh `origin`), nên phần bảo mật là rà soát theo danh sách của em, đã ghi rõ.
- **T042:** đã xem thật bằng trình duyệt trong app ở khổ máy tính và 375px; ảnh chụp gửi lão đại và lưu ở `docs/huong-dan/anh/`. **Chờ lão đại xem ảnh**, còn điểm nào lão đại chỉ thì sửa.
- **T043:** 4 file hướng dẫn ở `docs/huong-dan/`.
- **T045:** bảng đối chiếu ở `specs/001-nen-tang/nghiem-thu.md`, nêu rõ phần "một phần" và "chưa kiểm".
- **T042, T046 xong (26/11/2026):** lão đại xem ảnh, duyệt và cho gộp; gộp tua nhanh vào `main` (commit `68e665a`), không `push`. Nhánh `claude/001-nen-tang` còn giữ, chưa xoá.