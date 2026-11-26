# 001 – Kế hoạch triển khai: nền tảng

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Căn cứ: `spec.md` cùng thư mục và `specs/000-tong-quan/spec.md`
- Plan này cũng là **kiến trúc chung** của CCM. Các plan 002–008 chỉ ghi phần thêm, không lặp lại.
- Nói **làm thế nào**. Cái gì và vì sao nằm ở spec. Quyết định công nghệ đã ghi ở `docs/quyet-dinh.md`.

## 1. Công nghệ

| Hạng mục | Chọn | Lý do |
|---|---|---|
| Ngôn ngữ | Python 3.12.10 (đã có trên máy) | Cùng các dự án khác của lão đại |
| Web | FastAPI 0.162.0, uvicorn 0.54.0 | Đúng bản `azb-take-off`, `azb-brain` đang dùng |
| Dữ liệu | SQLAlchemy 2.0 + Alembic. SQLite khi phát triển và test, PostgreSQL ở giai đoạn triển khai (chưa quyết đặt ở đâu) | Quyết định của lão đại 26/11/2026 |
| Excel | openpyxl 3.1.5 (dùng từ spec 002 trở đi) | Đúng bản các dự án khác |
| Test | pytest 9.2.0, httpx (cho `TestClient`), `node --test` cho phần JS thuần | Node đã có trên máy |
| Giao diện | HTML, CSS, JS thuần (ES module), không framework, không bước build, không CDN | Quy ước chung và TC-G5 |
| Băm mật khẩu | `hashlib.scrypt` của thư viện chuẩn, N=2^15, r=8, p=3, `maxmem` 64 MiB, muối ngẫu nhiên 16 byte | Cùng cách `azb-brain`, tham số theo khuyến nghị OWASP, không thêm phụ thuộc |
| Đọc `.env` | `python-dotenv`, **chỉ gọi ở điểm vào chạy thật**, không gọi khi import | Cô lập `.env` khỏi test (quy ước chung) |

**Số bản các gói còn lại** (SQLAlchemy, Alembic, httpx, python-dotenv, python-multipart) em chốt khi cài và ghi cố định vào `requirements.txt`, không đoán trước ở đây. Việc cài là tải tệp từ PyPI nên **em xin phép lão đại trước, nêu danh sách gói**.

**Cổng chạy 8100** (`azb-brain` dùng 8000). Chạy chung máy được.

## 2. Cấu trúc thư mục

```
backend/
  app.py              nhà máy create_app(settings): dựng FastAPI, gắn middleware, router, phục vụ frontend
  main.py             điểm vào chạy thật (uvicorn backend.main:app): nạp .env rồi gọi create_app
  deps.py             phụ thuộc dùng chung cho route (phiên CSDL, cấu hình)
  config.py           Settings đọc từ biến môi trường; mặc định an toàn; nhận env truyền vào để test
  db.py               engine, session, bật khoá ngoại và WAL cho SQLite, chuyển lỗi xung đột phiên bản
  clock.py            hàm "bây giờ" có thể thay trong test (không gọi datetime.now rải rác)
  errors.py           AppError(code, message, how_to_fix, status); bộ xử lý lỗi trả JSON tiếng Việt
  messages.py         mọi câu thông báo/lỗi tiếng Việt ở một chỗ
  permissions.py      ma trận quyền dạng dữ liệu (000 mục 7), get_scope(), can(), require()
  models/             base.py (mixin chung), user.py, department.py, project.py, role.py, session.py,
                      audit.py, throttle.py
  security/           passwords.py, sessions.py, csrf.py, throttle.py, common_passwords.txt
  services/           auth.py, users.py, audit.py, trash.py, inbox.py   (nghiệp vụ, không biết HTTP)
  routes/             auth.py, users.py, departments.py, projects.py, audit.py, trash.py, inbox.py, health.py
  cli.py              lệnh dòng lệnh: create-admin
migrations/           Alembic (env.py, versions/)
frontend/
  index.html  login.html  change-password.html
  static/css/         tokens.css (token azb.vn), base.css, layout.css, components.css
  static/js/          api.js, router.js, shell.js, texts.js, fmt.js, a11y.js
  static/js/ui/       dialogs.js (confirmBox, ask, askChoice, toast), select.js, datepicker.js,
                      filepicker.js, table.js, badge.js, states.js
  static/js/pages/    login.js, change-password.js, inbox.js, users.js, audit.js, trash.js, home.js
  static/fonts/       Roboto (xem mục 9)
  static/img/         logo.png, logo-white.png (sao chép từ azb-brain)
scripts/              run.bat, run-lan.bat, create-admin.bat, migrate.bat, test.bat   (ASCII + CRLF)
tests/                conftest.py, test_001_*.py, js/*.test.mjs
.claude/launch.json   cấu hình xem trước trong trình duyệt của app (cổng 8100)
alembic.ini  requirements.txt  requirements-dev.txt
```

Tên module và hàm bằng tiếng Anh; chú thích và thông báo tiếng Việt. Chia **service** (nghiệp vụ) khỏi **route** (HTTP mỏng: kiểm quyền, gọi service, trả JSON) để test nghiệp vụ không cần dựng web.

## 3. Mô hình dữ liệu

**Cột chung** (mixin `BaseEntity`, dùng cho mọi bảng nghiệp vụ): `id` (số nguyên tự tăng), `created_at`, `created_by`, `updated_at`, `updated_by`, `version` (số nguyên, khoá lạc quan, R9), `deleted_at`, `deleted_by`, `delete_reason`. Thời điểm lưu theo UTC; giao diện đổi sang Asia/Ho_Chi_Minh khi hiển thị.

| Bảng | Trường chính | Ghi chú |
|---|---|---|
| `users` | `email` (chuẩn hoá chữ thường, duy nhất), `full_name`, `password_hash`, `must_change_password`, `is_active`, `last_login_at` | Không xoá, chỉ vô hiệu (TC10) |
| `departments` | `code` (duy nhất), `name`, `is_active`, `sort_order` | Khởi tạo sẵn VT, CCM, HSSE, THIETBI, BIENPHAP, HCNS, DUTHAU, KETOAN. `CCM` được hệ thống coi là phòng tổng hợp |
| `user_departments` | `user_id`, `department_id` | Nhiều–nhiều |
| `projects` | `code` (duy nhất), `name` | **Bản tối thiểu** để gán quyền và chọn dự án; spec 002 thêm cột bằng migration |
| `role_assignments` | `user_id`, `project_id` (rỗng với vai trò toàn hệ thống như QT), `role`, `granted_by`, `revoked_at`, `revoked_by` | Gỡ quyền là **đặt `revoked_at`**, không xoá dòng (R7, TC-G9). Duy nhất theo (người, dự án, vai trò) khi chưa gỡ |
| `sessions` | `token_hash` (SHA-256 của mã phiên), `user_id`, `csrf_token`, `created_at`, `last_seen_at`, `idle_expires_at`, `absolute_expires_at`, `revoked_at` | Mã phiên chỉ có ở cookie, **DB không giữ bản gốc**. Bảng kỹ thuật, được xoá khi hết hạn |
| `login_throttle` | `email_key`, `failed_count`, `first_failed_at`, `locked_until` | Khoá theo email **kể cả email không tồn tại**, để hành vi giống hệt nhau (không lộ email có hay không) |
| `audit_log` | `at`, `user_id` (rỗng khi đăng nhập thất bại), `email_snapshot`, `action`, `object_type`, `object_id`, `project_id`, `before_json`, `after_json`, `summary`, `ip` | Chỉ thêm. Có trigger chặn UPDATE và DELETE ở cả SQLite lẫn PostgreSQL (phòng thủ chiều sâu, ngoài việc không có API sửa) |

**Chưa có** bảng mã chi phí, nên TC8 (nhóm code theo phòng) kiểm bằng hàm thuần ở mục 5; kiểm đầu cuối nằm ở spec 002 TC7.

## 4. Bảo mật và phiên

- **Đăng nhập:** chuẩn hoá email → tra `login_throttle` → nếu đang khoá thì từ chối ngay, **không kiểm mật khẩu** (TC2) → tra người dùng; email lạ vẫn **băm một chuỗi giả** để thời gian phản hồi không lộ → so sánh bằng `hmac.compare_digest`. Mọi lỗi cùng một câu: "Email hoặc mật khẩu chưa đúng. Nếu quên mật khẩu hoặc bị khoá, hãy liên hệ quản trị viên." (TC1).
- **Khoá đăng nhập:** thất bại thứ 5 trong cửa sổ 15 phút đặt `locked_until` = bây giờ + 15 phút; thành công hoặc hết cửa sổ thì xoá bộ đếm. Mọi lần thành công hay thất bại ghi `audit_log` (TC2).
- **Phiên:** mã `secrets.token_urlsafe(32)` đặt trong cookie `ccm_session` (`HttpOnly`, `SameSite=Lax`, `Secure` bật bằng biến môi trường khi có HTTPS). Hết hạn theo **hai mốc**: 60 phút không thao tác và 12 giờ tuyệt đối (đều cấu hình được). Cập nhật `last_seen_at` tối đa mỗi phút một lần để không ghi DB mỗi yêu cầu (TC4).
- **Đổi mật khẩu** và **QT đặt lại mật khẩu:** đặt `revoked_at` cho mọi phiên khác của người đó (TC5); mật khẩu tạm bật `must_change_password`.
- **Buộc đổi mật khẩu:** dependency `require_password_changed` chặn mọi API ngoài `/api/auth/me`, `/api/auth/change-password`, `/api/auth/logout` (TC3).
- **Chính sách mật khẩu:** tối thiểu 10 ký tự, không trùng email hay phần trước `@`, không nằm trong danh sách mật khẩu phổ biến, không toàn ký tự giống nhau hay dãy liên tiếp. Danh sách `common_passwords.txt` do em soạn (vài trăm mục, mở rộng được), **không tải từ internet**. Thông số lấy từ `Settings`.
- **CSRF:** mỗi phiên có `csrf_token`, trả về ở `/api/auth/me`; giao diện gửi header `X-CSRF-Token` cho mọi yêu cầu không phải GET; máy chủ so bằng `compare_digest`, sai thì 403.
- **Tiêu đề bảo mật** gắn bằng middleware: `Content-Security-Policy: default-src 'self'` (chặn mọi tài nguyên ngoài, TC-G5), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Cache-Control: no-cache` cho tệp tĩnh.
- **Chống leo thang quyền:** chỉ QT gán và gỡ vai trò, ở máy chủ. Không vô hiệu hoá hay gỡ vai trò QT cuối cùng (TC17). Khởi tạo QT đầu bằng `cli.py create-admin`, hỏi mật khẩu bằng `getpass`, không nhận mật khẩu qua đối số dòng lệnh (không để lại trong lịch sử lệnh), từ chối chạy khi đã có QT trừ khi có cờ `--force` (TC18).
- **Lỗi chưa lường trước:** bộ xử lý chung trả "Hệ thống gặp sự cố, hãy thử lại. Nếu còn lỗi, báo quản trị viên kèm mã `E-xxxxxxxx`", ghi chi tiết vào log, **không lộ đường dẫn, câu SQL hay vết gọi hàm** (TC-G11).

## 5. Phân quyền (`permissions.py`)

- **Bảng quyền dạng dữ liệu**: mỗi hàng 000 mục 7 là một mục `action → {roles, phạm vi}`; phạm vi là `system`, `project` hoặc `project+code`. Một test đối chiếu từng hàng của bảng với tài liệu để quyền không trôi.
- `get_scope(user, project_id)` trả về `Scope(roles, department_ids, all_codes)`:
  - `all_codes` đúng nếu người đó có vai trò QS, PM/SM, CHT hoặc TGD ở dự án, hoặc thuộc phòng CCM.
  - Ngược lại bị giới hạn theo `department_ids` của chính họ. 002 dùng chúng để lọc code qua bảng code ↔ phòng.
- `can(user, action, project_id=None, owner_department_ids=None)` là **hàm thuần** (không đụng DB nếu đã có scope), nên test được kỹ (TC8).
- **Dự án nào người dùng thấy:** các dự án có vai trò chưa gỡ. QT thấy mọi dự án vì phải tạo dự án và gán quyền (000 mục 7).
- **Mọi `id` trong đường dẫn** đều qua bước kiểm quyền (R14, chống đoán id). Ngoài phạm vi trả 404 cho dự án và bản ghi (không lộ sự tồn tại), 403 cho hành động không được phép.
- Gỡ quyền có hiệu lực ngay: không lưu quyền trong phiên, mỗi yêu cầu tính lại từ `role_assignments` (TC9). Số dòng nhỏ nên chi phí không đáng kể.

## 6. Nhật ký, thùng rác, việc chờ tôi

- **Nhật ký (`services/audit.py`):** một hàm `record(action, obj, before, after, project_id)` gọi **trong cùng giao dịch** với thay đổi để không có thay đổi nào thiếu nhật ký hay ngược lại (TC-G8). Có danh sách trường bị che (`password_hash`, mã phiên, mã băm tệp lớn) nên không bao giờ lọt vào `before_json` hay `after_json`.
- **Thùng rác (`services/trash.py`):** đăng ký theo mô hình: mỗi bảng nghiệp vụ khai `trash_label`, `restore_permission` và (tuỳ chọn) `usage_counters()` trả về các nơi đang dùng. `soft_delete` từ chối khi đang được dùng, nêu số nơi dùng (TC13). `restore` kiểm quyền sửa loại bản ghi đó (TC12). Bản 001 chưa có bảng nghiệp vụ thật, nên test dùng một mô hình giả đăng ký trong test.
- **Việc chờ tôi (`services/inbox.py`):** sổ đăng ký `InboxProvider(name, collect(user, session) -> list[InboxItem])`. Mỗi tính năng sau tự đăng ký. 001 làm trang, số đếm trên menu và bộ gom; test bằng nhà cung cấp giả (TC14).
- **Khoá lạc quan:** dùng `version_id_col` của SQLAlchemy; khi xung đột bắt `StaleDataError` và trả 409 "Người khác vừa sửa dòng này, hãy tải lại" (R9, TC-G12). Giao diện giữ lại nội dung người dùng đang gõ.

## 7. API

Tiền tố `/api`. Mọi lỗi cùng một dạng `{"code", "message", "how_to_fix", "fields"}` tiếng Việt.

| Nhóm | Đường dẫn | Ai |
|---|---|---|
| Sức khoẻ | `GET /health` | Công khai, chỉ báo "ok" |
| Xác thực | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, `POST /auth/change-password` | Công khai (login), còn lại cần phiên |
| Người dùng | `GET/POST /users`, `PATCH /users/{id}`, `POST /users/{id}/reset-password`, `POST /users/{id}/deactivate`, `POST /users/{id}/activate` | QT |
| Phòng ban | `GET/POST /departments`, `PATCH /departments/{id}` | QT ghi, người đăng nhập đọc |
| Vai trò | `GET /users/{id}/roles`, `POST /users/{id}/roles`, `POST /users/{id}/roles/{rid}/revoke` | QT |
| Danh mục vai trò | `GET /roles` (mã, tên, có phải vai trò toàn hệ thống), để giao diện không chép lại danh sách | Người đăng nhập |
| Dự án | `GET /projects` (chỉ dự án được thấy) | Người đăng nhập |
| Nhật ký | `GET /audit-log` (lọc người, dự án, thời gian, hành động, phân trang 50) | QT, PM/SM trong dự án mình |
| Thùng rác | `GET /trash?project_id=`, `POST /trash/{type}/{id}/restore` | Theo quyền sửa loại bản ghi |
| Việc chờ tôi | `GET /inbox`, `GET /inbox/count` | Người đăng nhập |

Không có `DELETE` cho dữ liệu nghiệp vụ (TC-G9). Danh sách dùng phân trang `?page=&page_size=` (mặc định 50, tối đa 200).

## 8. Giao diện

- **Token và bố cục** theo `specs/000-tong-quan/spec.md` mục 10 và `.claude/rules/giao-dien-azb.md`. `tokens.css` giữ toàn bộ biến màu, chữ, khoảng cách; không có màu viết cứng ngoài file này.
- **Khung:** `shell.js` dựng thanh trên, menu (mục hiện theo quyền, lấy từ `/api/auth/me`), thanh dự án và thanh bước B0–B7, chân trang. Định tuyến bằng đường dẫn thật (`/trang-chu`, `/viec-cho`, `/quan-tri/nguoi-dung`, `/quan-tri/nhat-ky`, `/thung-rac`; History API, không dấu `#`; máy chủ trả `index.html` cho mọi đường dẫn không phải tệp, đổi 26/11/2026). Khi phiên hết hạn (401), `api.js` đưa về trang đăng nhập và **giữ nội dung đang gõ** nếu có.
- **Thành phần** (nạp skill `ui-controls` trước khi viết; tham khảo ý tưởng `azb-brain/frontend/ui-select.js`, **viết mã mới trong CCM, không nhập chéo dự án**):
  - `dialogs.js`: `confirmBox`, `ask`, `askChoice`, `toast`; bất đồng bộ, bẫy tiêu điểm, đóng bằng Esc, trả tiêu điểm về nơi gọi, `aria-modal`, nút chính ghi động từ cụ thể, việc không hoàn tác bật `danger`.
  - `select.js`, `datepicker.js`, `filepicker.js`: control tuỳ biến, có bàn phím và đọc được bằng trình đọc màn hình.
  - `table.js`: sắp xếp, tìm, lọc, phân trang 50; khung cuộn ngang riêng, cột đầu cố định ở 375px.
  - `states.js`: trạng thái rỗng, đang tải, lỗi (chữ viết theo skill `design:ux-copy`).
- **Chữ giao diện** qua `texts.js` (`t('khoa')`) để về sau dịch được. **Định dạng** qua `fmt.js`: tiền `1.234.567`, ngày `dd/mm/yyyy`, giờ 24 giờ, múi giờ Asia/Ho_Chi_Minh; có test `node --test` (TC-G7).
- **Trợ năng:** nhãn cho mọi ô nhập, vùng `aria-live` cho `toast`, vòng tiêu điểm nhìn thấy được, màu luôn đi kèm chữ và biểu tượng.
- **Chống bộ nhớ đệm cũ:** tăng `?v=` ở thẻ vào của HTML mỗi lần sửa JS/CSS, và máy chủ gửi `Cache-Control: no-cache`.

## 9. Tài nguyên cần xin phép (làm lúc thực hiện, không làm trước)

| Việc | Cách | Lưu ý |
|---|---|---|
| Cài thư viện | `pip install` trong `.venv` của dự án | Xin phép, nêu danh sách gói và nguồn PyPI |
| Font Roboto | Tải một lần từ Google Fonts, lưu `frontend/static/fonts/` | **Hỏi lại lão đại ngay trước khi tải** (tên tệp, nguồn, dung lượng). Khai báo `@font-face` cục bộ, không gọi Google khi chạy |
| Logo | Sao chép `logo.png` và `logo-white.png` từ `azb-brain/frontend` vào `frontend/static/img/` | Sao chép cục bộ, không tải internet |
| Trình duyệt kiểm 375px tự động (tuỳ chọn) | Playwright cho Python, cần tải trình duyệt khoảng vài trăm MB | Xin phép; nếu không thì kiểm bằng trình duyệt trong app và skill `mobile-check`, ghi kết quả vào `docs/` |
| Git | `git init` thư mục dự án để dùng skill `commit-merge` | Chỉ tạo kho cục bộ, không `push` |

## 10. Cấu hình, chạy, test

- **`.env.example`** (cập nhật cùng commit): `CCM_DATABASE_URL` (mặc định `sqlite:///data/ccm.db`), `CCM_HOST`, `CCM_PORT=8100`, `CCM_COOKIE_SECURE`, `CCM_SESSION_IDLE_MINUTES=60`, `CCM_SESSION_MAX_HOURS=12`, `CCM_LOGIN_MAX_FAILURES=5`, `CCM_LOGIN_LOCK_MINUTES=15`, `CCM_PASSWORD_MIN_LENGTH=10`. Không có khoá bí mật nào phải đặt sẵn.
- **Lệnh chạy:** `scripts\run.bat` (127.0.0.1:8100) và `run-lan.bat` (0.0.0.0:8100, in địa chỉ IPv4), theo mẫu `azb-brain/scripts/run-lan.bat`. Luôn `python -X utf8`. File `.bat` thuần ASCII, kết thúc dòng CRLF, không `chcp 65001`, không `&&` hay `||` trong ngoặc.
- **Cơ sở dữ liệu:** Alembic chạy bằng lệnh rõ ràng (`scripts\migrate.bat`), **ứng dụng không tự di trú khi khởi động**. SQLite bật `foreign_keys`, WAL, `busy_timeout`; giao dịch ghi ngắn.
- **Test:**
  - Dữ liệu tạm: mỗi lần chạy dựng một tệp SQLite tạm; `Settings` truyền vào trực tiếp, **không đọc `.env` thật**, không phụ thuộc máy chạy.
  - Đồng hồ giả (`clock.py`) cho các tiêu chí về thời gian (TC2, TC4).
  - Một test kiểm **bản di trú Alembic cho ra đúng lược đồ như mô hình** để không trôi.
  - Mỗi TC có ít nhất một test mang mã `tcN` (bảng mục 11). Chạy toàn bộ trước khi báo xong.
- **PostgreSQL chưa có:** vì làm SQLite trước, mọi test chạy trên SQLite. Để khác biệt không lộ muộn: chỉ dùng kiểu và hàm của SQLAlchemy, **không viết SQL riêng của một CSDL**; trước khi triển khai thật phải chạy lại di trú và toàn bộ test trên PostgreSQL (mục việc còn lại của giai đoạn triển khai).

## 11. Ánh xạ tiêu chí → test

| TC | File và tên test (viết tắt) | Cách kiểm |
|---|---|---|
| TC1 | `test_001_auth.py::test_tc1_same_message_for_wrong_email_or_password` | So sánh nội dung và thời gian xấp xỉ hai trường hợp sai |
| TC2 | `test_tc2_lockout_after_5_failures_then_unlock` | Đồng hồ giả; lần 6 đúng mật khẩu vẫn bị từ chối; sau 15 phút vào được; có nhật ký |
| TC3 | `test_tc3_forced_password_change_blocks_everything` + `test_tc3_password_policy` | Gọi API ngoài danh sách cho phép phải bị chặn; thử các mật khẩu vi phạm |
| TC4 | `test_tc4_session_idle_and_absolute_expiry` | Đồng hồ giả; 401 sau khi hết hạn |
| TC5 | `test_tc5_change_password_revokes_other_sessions` | Hai phiên, đổi mật khẩu ở phiên A, phiên B bị 401 |
| TC6 | `test_001_users_roles.py::test_tc6_admin_manage_users_others_forbidden` | Không API nào trả `password_hash` |
| TC7 | `test_001_permissions.py::test_tc7_project_not_visible_without_assignment` | Danh sách, tìm kiếm, gọi thẳng `id` |
| TC8 | `test_tc8_department_scope_logic` | Hàm thuần `can()`/`get_scope()`; kiểm đầu cuối ở 002 TC7 |
| TC9 | `test_tc9_revoke_takes_effect_next_request` | Phiên đang mở, gỡ quyền, yêu cầu kế tiếp bị chặn |
| TC10 | `test_tc10_deactivate_keeps_data_and_names` | Nhật ký và bản ghi cũ còn nguyên, hiện đúng tên |
| TC11 | `test_001_audit.py::test_tc11_filters_before_after_no_mutation_api` | Quét bảng OpenAPI không có PUT/PATCH/DELETE trên nhật ký; thử UPDATE/DELETE trực tiếp bị trigger chặn |
| TC12 | `test_001_trash.py::test_tc12_soft_delete_and_restore_with_permission` | Mô hình giả |
| TC13 | `test_tc13_cannot_delete_when_in_use` | Mô hình giả có `usage_counters` |
| TC14 | `test_001_inbox.py::test_tc14_only_permitted_items_count_matches` | Nhà cung cấp giả |
| TC15 | Kiểm 375px: Playwright (nếu được phép) hoặc trình duyệt trong app, ghi kết quả vào `docs/` | `scrollWidth <= clientWidth`, nút ≥ 44px |
| TC16 | `test_001_static_ui.py::test_tc16_dialogs_are_awaited` | Quét `frontend/` tìm `if (confirmBox(`, `if (ask(` thiếu `await` |
| TC17 | `test_001_users_roles.py::test_tc17_cannot_remove_last_admin` | Vô hiệu hoá và gỡ vai trò |
| TC18 | `test_tc18_create_admin_cli_rules` | Lệnh chạy được khi chưa có QT, bị từ chối khi đã có; quét mã tìm mật khẩu mặc định |
| TC-G1 | `test_001_static_ui.py::test_no_native_dialogs` | Quét `alert(`, `confirm(`, `prompt(`, `window.confirm(` và hàm cục bộ trùng tên |
| TC-G2 | `test_001_auth.py::test_every_api_requires_login` | Duyệt mọi route lấy từ bảng OpenAPI (`api_operations()`, vì FastAPI 0.162 gom route trong `_IncludedRouter`), gọi không cookie, chỉ `health` và `login` được qua. Vì vậy **mọi route phải để `include_in_schema=True`** |
| TC-G5 | `test_001_static_ui.py::test_no_external_requests` | Quét HTML/CSS/JS không có `http(s)://` ngoài tên miền XML; kiểm tiêu đề CSP |
| TC-G7 | `tests/js/fmt.test.mjs` (`node --test`) + bọc bằng pytest | Số tiền và ngày |
| TC-G8 | `test_001_audit.py::test_every_write_records_audit` | Duyệt các thao tác ghi của 001 |
| TC-G9 | `test_001_common.py::test_no_hard_delete_of_business_data` | Không có route `DELETE` nghiệp vụ; quét mã không có `session.delete(` ngoài bảng kỹ thuật (`sessions`, `login_throttle`) |
| TC-G10 | Cấu trúc `conftest.py` + một test cô lập `.env` | Biến môi trường giả, `.env` thật không bị đọc |
| TC-G11 | `test_001_common.py::test_unhandled_error_is_vietnamese_without_internals` | Ép lỗi, kiểm nội dung trả về |
| TC-G12 | `test_001_common.py::test_optimistic_locking_conflict` | Hai phiên cùng sửa |

TC-G3, TC-G4, TC-G6 áp dụng cho dữ liệu nghiệp vụ nên được kiểm đầy đủ từ 002 trở đi; 001 chỉ dựng cơ chế (`get_scope`, khung cuộn ngang, hàm cộng tiền chính xác).

## 12. Thứ tự làm và cách chia commit

Mỗi giai đoạn một commit trên nhánh `claude/001-nen-tang`, test xanh mới sang giai đoạn sau, tài liệu cùng commit.
- **A. Khung dự án:** `.venv`, requirements, `config.py`, `clock.py`, `db.py`, mô hình chung, Alembic, `conftest.py`, `health`.
- **B. Bảo mật lõi:** `passwords`, `sessions`, `csrf`, `throttle`, đăng nhập/đăng xuất/đổi mật khẩu, `cli.py create-admin`.
- **C. Người dùng, phòng ban, vai trò, `permissions.py`, danh sách dự án tối thiểu.**
- **D. Nhật ký, thùng rác, việc chờ tôi.**
- **E. Giao diện:** token, khung, thành phần, các trang (đăng nhập, đổi mật khẩu, việc chờ tôi, người dùng, nhật ký, thùng rác, trang chủ).
- **F. Hoàn thiện:** kiểm 375px, trợ năng, quét tĩnh, **bộ hướng dẫn 001** (`docs/huong-dan/`), cập nhật `README.md`, `CLAUDE.md`, `.env.example`, `docs/quyet-dinh.md`, rồi `commit-merge`.

## 13. Tài liệu cùng commit

- `docs/huong-dan/01-dang-nhap-va-viec-cho-toi.md` (người dùng), `02-quan-tri-nguoi-dung.md` (quản trị: tạo người dùng, vai trò, đặt lại mật khẩu, nhật ký, thùng rác), `03-cai-dat-may-chu.md` (cài đặt và lệnh khởi tạo QT), `04-lap-trinh-vien.md` (thêm một quyền mới, thêm một nhà cung cấp việc chờ tôi, thêm mô hình vào thùng rác). Viết cho người mới học Python.
- Cập nhật `README.md` (cách chạy), `CLAUDE.md` (lệnh chạy và test thật), `.env.example`.

## 14. Rủi ro

| Rủi ro | Cách giảm |
|---|---|
| SQLite khoá khi nhiều người ghi cùng lúc | WAL, `busy_timeout`, giao dịch ngắn; quy mô đợt 1 nhỏ (000 mục 12). Chuyển PostgreSQL trước khi dùng thật nhiều người |
| Khác biệt SQLite và PostgreSQL lộ muộn | Chỉ dùng kiểu và hàm SQLAlchemy; chạy lại toàn bộ trên PostgreSQL trước khi triển khai |
| `ALTER` ở SQLite hạn chế (Alembic) | Dùng chế độ `batch` của Alembic ngay từ đầu |
| scrypt tốn bộ nhớ, đăng nhập chậm khi nhiều người cùng lúc | Tham số 32 MiB mỗi lần băm. **Đo 26/11/2026: 315 ms** một lần băm trên máy phát triển; giữ tham số OWASP, mốc chấp nhận nâng lên 500 ms; đo lại trên máy chủ thật |
| Mã tiếng Việt bị lỗi mã hoá trên Windows | Luôn `python -X utf8`, tệp `.bat` thuần ASCII |
| Trình duyệt giữ JS/CSS cũ | `Cache-Control: no-cache` và tăng `?v=` |
| Sửa nhật ký bằng tay trong DB | Trigger chặn UPDATE/DELETE; quyền ghi DB của tài khoản ứng dụng ở PostgreSQL chỉ nên có INSERT trên bảng này (ghi vào hướng dẫn cài đặt) |
| Spec 001 TC8 cần dữ liệu mã chi phí của 002 | Kiểm bằng hàm thuần ở 001, đầu cuối ở 002 TC7 (đã ghi ở mục 11) |

## 15. Điều chỉnh spec đã làm khi lập plan

Bổ sung vào spec 001 (26/11/2026): lệnh tạo QT đầu tiên, luôn còn một QT, TC17, TC18. Lý do: không có QT đầu tiên thì hệ thống không dùng được, và không được để tài khoản mặc định. Ghi ở `docs/quyet-dinh.md`.

## 16. Câu hỏi còn mở riêng của plan

Không có câu hỏi chặn. Hai điều lão đại có thể muốn đổi: danh sách mật khẩu phổ biến do em soạn thay vì lấy bộ có sẵn từ internet (em chưa tải gì), và việc không tự di trú cơ sở dữ liệu khi khởi động.
