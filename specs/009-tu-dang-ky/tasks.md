# 009 – Danh sách việc: tự đăng ký, chờ Quản trị viên duyệt

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt, làm xong, nghiệm thu và gộp `main` ngày 26/11/2026** (`nghiem-thu.md`) · Căn cứ: `spec.md`, `plan.md` (đã duyệt 26/11/2026)
- **Chỉ code theo danh sách này.** Cần làm việc nằm ngoài danh sách thì dừng, sửa tasks (và spec/plan nếu đổi hành vi) rồi mới làm.

## Cách làm chung
- Nhánh `claude/009-tu-dang-ky` (tách từ `main`). Mỗi giai đoạn A–C là **một commit** bằng skill `commit-merge`, thông điệp tiếng Việt, tài liệu cùng commit. Không `git add -A`, không `push`.
- Mỗi việc theo vòng: **viết test mang mã TC trước, thấy test đỏ, viết mã cho xanh, chạy toàn bộ test** (cả 113 test của 001). Test xanh mới tick `[x]` và sang việc sau.
- Luôn `python -X utf8` và `.venv` của dự án. Không thêm thư viện. File `.bat` không đổi.
- Test dùng CSDL tạm và `fake_clock` có sẵn ở `tests/conftest.py`; email trong test là `@azb.test` nên fixture `settings` phải đặt `CCM_REGISTER_EMAIL_DOMAIN=azb.test`, không phụ thuộc `.env` máy.
- Mã tiếng Anh, chú thích và thông báo tiếng Việt; chữ giao diện nằm ở `texts.js`.

## Giai đoạn A – Dữ liệu, cấu hình, nghiệp vụ

- [x] **T901 Cấu hình mới.** `Settings` thêm `register_enabled` (mặc định bật), `register_email_domain` (`azb.com.vn`), `register_max_per_hour` (5); đọc từ `CCM_SELF_REGISTER`, `CCM_REGISTER_EMAIL_DOMAIN`, `CCM_REGISTER_MAX_PER_HOUR` (số ≥ 1, báo lỗi tiếng Việt nếu sai). Ghi 3 biến vào `.env.example` kèm giải thích.
  *Test:* `tests/test_009_registration.py::test_config_defaults_and_validation`.
  *Xong khi:* test xanh; `.env.example` có đủ 3 biến; fixture `settings` đặt tên miền test.
- [x] **T902 Mô hình và migration 0005.** `backend/models/registration.py` (`RegistrationRequest`, `RegistrationAttempt`) đăng ký ở `models/__init__.py`; migration `0005_yeu_cau_dang_ky.py` tạo hai bảng, email duy nhất, chỉ mục `status` và (`ip`, `at`), chạy được trên SQLite (batch) và PostgreSQL; có `downgrade`.
  *Test:* `test_migration_0005_up_down`.
  *Xong khi:* lên rồi xuống rồi lên lại không lỗi; mô hình khớp migration (test so lược đồ của 001 vẫn xanh).
- [x] **T903 Bộ đếm theo IP `security/rate_limit.py`.** Ghi lần nộp, đếm trong 60 phút qua `clock.now()`, dọn dòng cũ hơn 24 giờ.
  *Test:* TC8 `test_tc8_rate_limit_per_ip` (lần thứ 6 bị chặn; đổi `fake_clock` qua giờ thì nộp lại được; IP khác không ảnh hưởng; lần nộp lỗi cũng được đếm).
  *Xong khi:* test xanh.
- [x] **T904 Thông báo lỗi mới.** `messages.py` thêm `register_domain`, `register_rate_limited`, `registration_pending`, `registration_rejected`, `registration_decided`, `register_disabled`, mỗi câu kèm cách sửa (câu `register_domain` nêu tên miền cho phép).
  *Xong khi:* test của 001 quét `messages` (mọi mã đều có câu tiếng Việt) vẫn xanh.
- [x] **T905 Dịch vụ nộp đăng ký `services/registration.submit()`.** Theo plan mục 4: kiểm công tắc, giới hạn IP, hợp lệ từng ô, băm mật khẩu trước khi tra email, email đã có thì chỉ ghi nhật ký `registration.duplicate`, ngược lại tạo `pending` và ghi `registration.submit`. Trả cùng một kết quả cho cả hai nhánh.
  *Test:* TC1 `test_tc1_pending_cannot_login_no_role` (phần tạo yêu cầu: không có `User`, không vai trò); TC2 `test_tc2_wrong_domain_rejected` (kể cả `azb.test.evil.com`, `AZB.TEST` viết hoa); TC3 `test_tc3_weak_password_rejected`; TC4 `test_tc4_existing_email_same_response` (email có user, đang chờ, bị từ chối, vô hiệu: cùng kết quả, số dòng không đổi); TC7 phần ghi nhật ký `test_tc7_audit_entries_no_password`.
  *Xong khi:* các test trên xanh.
- [x] **T906 Dịch vụ duyệt và từ chối.** `list_requests()` (lọc trạng thái, tìm tên/email, phân trang, cũ nhất lên đầu), `approve()` (một giao dịch: yêu cầu còn `pending`, email chưa có `User`, tạo `User` với mã băm đã có, `must_change_password=False`, gắn phòng, đánh dấu `approved`, ghi `registration.approve`), `reject()` (lý do tuỳ chọn ≤ 300 ký tự, ghi `registration.reject`), `pending_count()`. Không đổi vai trò nào.
  *Test:* TC6 `test_tc6_approve_then_login_reject_blocks` (phần duyệt/từ chối: user có đúng phòng, chưa vai trò, duyệt lần hai → 409, email bị tạo nơi khác trước khi duyệt → báo `email_taken`); `test_concurrent_approve_only_one_wins`.
  *Xong khi:* test xanh.
- [x] **T907 Đăng nhập nhận biết yêu cầu đăng ký.** Sửa nhánh "không có `User`" trong `services/auth.authenticate`: có yêu cầu thì verify mật khẩu với mã băm của yêu cầu; đúng + `pending` → `registration_pending`, đúng + `rejected` → `registration_rejected`, **không tính khoá tạm**, ghi nhật ký; mọi trường hợp khác giữ nguyên hành vi cũ (một lần băm, câu chung, tính khoá tạm).
  *Test:* TC6 phần đăng nhập (đúng mật khẩu thấy trạng thái; sai mật khẩu và email lạ đều ra câu chung, không lộ trạng thái); các test đăng nhập TC1/TC2 của 001 vẫn xanh.
  *Xong khi:* test xanh; kiểm thời gian ba nhánh cùng bậc (một lần `verify_*`).
- [x] **T908 Nhà cung cấp "Việc chờ tôi".** Đăng ký provider `registration` ở `services/registration.py`: chỉ QT nhận, mỗi yêu cầu chờ một dòng "Duyệt đăng ký của <họ tên>", `link` tới `/quan-tri/yeu-cau-dang-ky`, `project_id=None`.
  *Test:* `test_inbox_provider_only_for_admin`.
  *Xong khi:* QT thấy dòng, người khác không thấy; test `inbox` của 001 vẫn xanh.

**Cổng A:** chạy toàn bộ test xanh, rồi commit giai đoạn A.

## Giai đoạn B – API

- [x] **T909 `routes/registration.py` công khai.** `GET /api/auth/register/options` (`enabled`, `domain`, `password_min_length`, phòng đang hoạt động chỉ `id`, `name`), `POST /api/auth/register` (không cần CSRF như `/auth/login`; lấy IP từ `request.client.host`, không đọc `X-Forwarded-For`). Công tắc tắt → 404 cho cả hai. Gắn router ở `app.py`.
  *Test:* TC1 (qua HTTP), TC2, TC3, TC4, TC8 qua HTTP (429 kèm thời gian chờ); `test_register_disabled_returns_404`; `test_options_exposes_only_id_and_name`.
  *Xong khi:* test xanh; phản hồi không chứa mã băm hay dữ liệu người khác.
- [x] **T910 `routes/registration.py` cho QT.** `GET /api/registrations`, `POST /api/registrations/{id}/approve`, `POST /api/registrations/{id}/reject`, dùng `admin_only` và CSRF như các API quản trị của 001.
  *Test:* TC5 `test_tc5_only_admin_reviews` (chưa đăng nhập 401, người không phải QT 403, QT 200; quét phản hồi không có `password_hash`); TC7 phần duyệt/từ chối có nhật ký.
  *Xong khi:* test xanh; chạy toàn bộ test xanh.

**Cổng B:** chạy toàn bộ test xanh, rồi commit giai đoạn B.

## Giai đoạn C – Giao diện, tài liệu, nghiệm thu

Trước khi sửa giao diện: nạp skill `ui-controls`; chữ viết theo `design:ux-copy`; theo `.claude/rules/giao-dien-azb.md`.

- [x] **T911 Trang đăng ký công khai.** `frontend/register.html` + `static/js/pages/register.js` + chữ ở `texts.js`: họ tên, email, phòng ban (ô chọn tuỳ biến `ui/select.js`), mật khẩu, nhập lại mật khẩu; lỗi theo từng ô bằng `showFieldErrors`; màn "Đã gửi yêu cầu" với nút "Về trang đăng nhập"; xử lý 429 và công tắc tắt. `login.html` thêm dòng "Chưa có tài khoản? Đăng ký" (ẩn nếu `enabled=false`); và `login.js` hiện đúng câu cho `registration_pending` / `registration_rejected`. Tăng `?v=` các file đã sửa.
  *Test:* TC9 `test_tc9_register_page_static_ui` (có file, mỗi ô có nhãn, không `alert/confirm/prompt`, nút có `min-height` ≥ 44px, không gọi CDN); `test_001_static_ui` vẫn xanh.
  *Xong khi:* test xanh; chạy trang bằng trình duyệt trong app ở **cổng khác 8100** (lão đại đang dùng), nộp thử bằng email giả `@azb.test` trên CSDL tạm.
- [x] **T912 Trang duyệt cho QT.** `static/js/pages/registrations.js` (route `/quan-tri/yeu-cau-dang-ky`, `adminOnly`), mục menu "Yêu cầu đăng ký" chỉ hiện với QT ở `shell.js`; bảng (họ tên, email, phòng, thời điểm), nút **Duyệt**, **Từ chối** (hộp `ask` nhập lý do, không hộp gốc), lọc trạng thái, trạng thái rỗng "Không có yêu cầu nào đang chờ"; sau khi duyệt hiện toast kèm liên kết sang trang Người dùng để gán vai trò.
  *Test:* `test_tc9_registrations_page_static_ui`; hàm thuần của trang (nếu tách) có test ở `tests/js/`.
  *Xong khi:* test xanh; thử bằng trình duyệt: nộp → QT thấy → duyệt → người đó đăng nhập được, chưa thấy dự án.
- [x] **T913 Kiểm 375px.** Chạy skill `mobile-check` cho `register.html`, trang yêu cầu đăng ký và dòng mới ở `login.html`; hộp từ chối vừa màn hình, nút bấm được bằng ngón tay. Ghi kết quả vào `docs/ra-soat-001.md` (mục mới "009").
  *Xong khi:* không tràn ngang ở 375px; ghi nhận trong tài liệu.
- [x] **T914 Rà soát bảo mật.** Tự rà theo `.claude/rules/security.md` và ghi vào `docs/ra-soat-001.md`: không lộ email tồn tại (phản hồi và thời gian), không mật khẩu trong nhật ký và log, không `password_hash` trong mọi phản hồi, giới hạn IP, chống tạo `User` khi chưa duyệt. Chạy lại test bảo mật của 001.
  *Xong khi:* mục rà soát có kết quả từng dòng; toàn bộ test xanh.
- [x] **T915 Tài liệu.** Cập nhật `docs/huong-dan/01-dang-nhap-va-viec-cho-toi.md` (cách đăng ký, các trạng thái), `02-quan-tri-nguoi-dung.md` (duyệt, từ chối, gán vai trò sau khi duyệt), `03-cai-dat-may-chu.md` (3 biến mới), `README.md`, `CLAUDE.md` (trạng thái), `specs/README.md` (trạng thái 009), `specs/009-tu-dang-ky/spec.md` đổi trạng thái; `docs/quyet-dinh.md` đã có dòng quyết định thì chuyển sang trạng thái đã duyệt/đã làm.
  *Xong khi:* người đọc docs biết cách đăng ký và duyệt; không hai nơi nói ngược nhau.
- [x] **T916 Nghiệm thu.** Viết `specs/009-tu-dang-ky/nghiem-thu.md` đối chiếu TC1–TC9 với tên test và kết quả; chạy toàn bộ test lần cuối và ghi số test xanh. **Dừng chờ lão đại nghiệm thu** rồi mới gộp `main`.
  *Xong khi:* bảng nghiệm thu đủ 9 dòng, mọi dòng có test xanh hoặc ghi rõ lý do kiểm tay.

**Cổng C:** toàn bộ test xanh, lão đại nghiệm thu, commit giai đoạn C rồi gộp `main` bằng `commit-merge`.

## Việc không làm trong 009 (để đợt sau)
Xác minh email bằng thư (chờ Q11); "mở lại" yêu cầu bị từ chối; tự hết hạn yêu cầu chờ lâu (Q-B); gửi email báo QT (Q-C).
