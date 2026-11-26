# 009 – Plan: tự đăng ký, chờ Quản trị viên duyệt

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Theo `spec.md` (đã duyệt 26/11/2026). Kế thừa kiến trúc ở `specs/001-nen-tang/plan.md`; chỉ ghi phần mới.
- Không thêm thư viện nào: dùng lại scrypt (`security/passwords`), nhật ký (`services/audit`), phân trang, hộp thoại và ô chọn tuỳ biến đã có.

## 1. Quyết định thiết kế chính

| Quyết định | Lý do |
|---|---|
| **Yêu cầu đăng ký nằm ở bảng riêng `registration_requests`, chưa tạo dòng `users`.** Chỉ khi QT duyệt mới tạo `User` | Mọi chỗ đang đọc `users` (đăng nhập, danh sách, quyền, thùng rác, nhật ký) không phải biết thêm trạng thái "chờ"; không có đường nào để một yêu cầu chưa duyệt vô tình đăng nhập hay có quyền (TC1) |
| Mật khẩu người đăng ký **băm ngay (scrypt) lúc nộp**, bảng chỉ giữ mã băm; duyệt thì chép mã băm sang `users`, `must_change_password=False` | Không lưu mật khẩu rõ ở bất cứ đâu (000 mục bảo mật); người dùng tự đặt nên không cần buộc đổi (spec mục 2) |
| Phản hồi nộp form **luôn một câu trung tính** khi email đã có tài khoản hoặc đã có yêu cầu. Băm mật khẩu **trước** khi tra email | Không lộ email nào có trong hệ thống, kể cả qua độ trễ (cùng cách `verify_dummy` ở đăng nhập) (TC4) |
| Lỗi **chính sách** (sai tên miền, mật khẩu yếu, thiếu họ tên) vẫn báo rõ, kiểm **trước** khi tra email | Các lỗi này không nói gì về email có tồn tại hay không, nên báo rõ cho người dùng tự sửa được (TC2, TC3) |
| Đăng nhập khi đang chờ hoặc bị từ chối chỉ báo "đang chờ duyệt" / "chưa được chấp nhận" **sau khi mật khẩu đúng** với mã băm của yêu cầu; mật khẩu sai vẫn là câu chung "Email hoặc mật khẩu chưa đúng" và vẫn tính vào khoá tạm | Người ngoài đoán email không phân biệt được "email có yêu cầu" với "email lạ" (TC6) |
| Yêu cầu **bị từ chối** thì cùng email không tự đăng ký lại được; muốn thì QT tạo tài khoản tay ở trang Người dùng | Giữ đơn giản, tránh vòng gửi lặp. Nếu thực tế cần "mở lại yêu cầu" thì thêm sau (ghi ở câu hỏi mở) |
| Chặn lạm dụng bằng bảng `registration_attempts` (địa chỉ máy + thời điểm), đếm **mọi lần nộp**, kể cả lần lỗi; mặc định 5 lần/giờ | Dùng lại ý tưởng bộ đếm đăng nhập nhưng đếm theo IP, vì email đăng ký có thể bịa vô hạn |
| Chỉ tin `request.client.host` (như đăng nhập), không đọc `X-Forwarded-For` | Tránh kẻ tự khai IP giả để né giới hạn. Khi đặt sau proxy sẽ chỉnh ở giai đoạn triển khai |
| Danh sách phòng ban cho form đăng ký là **API công khai tối thiểu** (`id`, `name`, chỉ phòng đang hoạt động) | Form cần chọn phòng khi chưa đăng nhập; tên phòng không nhạy cảm. Không trả mã nội bộ khác hay số người |
| Có công tắc `CCM_SELF_REGISTER` (mặc định bật) | Muốn tắt đăng ký khi cần thì không phải sửa mã; tắt thì nút và API biến mất (404) |
| Duyệt làm trong **một giao dịch**: kiểm yêu cầu còn "chờ", kiểm email chưa bị tạo từ nơi khác, tạo `User` + gắn phòng, đánh dấu yêu cầu, ghi nhật ký | Hai QT bấm cùng lúc chỉ một người thắng (người sau nhận 409); không bao giờ có tài khoản dở dang |

## 2. Cấu trúc thêm vào

```
backend/
  models/registration.py        RegistrationRequest, RegistrationAttempt
  security/rate_limit.py        đếm số lần nộp theo IP trong cửa sổ giờ
  services/registration.py      submit(), list_requests(), approve(), reject(), pending_count()
  routes/registration.py        /auth/register/*  (công khai)  và  /registrations/*  (chỉ QT)
  config.py                     + register_enabled, register_email_domain, register_max_per_hour
  messages.py                   + mã lỗi mới (mục 5)
  services/auth.py              authenticate(): nhánh "không có user" tra yêu cầu đăng ký (mục 4)
  services/inbox.py (dùng)      đăng ký nhà cung cấp việc "registration" cho QT
migrations/versions/0005_yeu_cau_dang_ky.py
frontend/
  register.html                 trang công khai, cùng khung với login.html
  static/js/pages/register.js   form, hiện lỗi theo ô, màn "đã gửi"
  static/js/pages/registrations.js   danh sách yêu cầu cho QT (route /quan-tri/yeu-cau-dang-ky)
  static/js/texts.js            + chữ mới (không rải chuỗi trong JS)
  login.html                    + dòng "Chưa có tài khoản? Đăng ký"
tests/test_009_registration.py  (+ test_009_static_ui.py nếu tách)
.env.example                    + 3 biến mới
```

## 3. Mô hình dữ liệu (migration 0005, hỗ trợ cả SQLite và PostgreSQL)

**`registration_requests`**: `id`, `email` (chữ thường, **duy nhất**), `full_name`, `department_id` (khoá ngoại tới `departments`), `password_hash`, `status` (`pending` / `approved` / `rejected`), `created_at`, `ip`, `decided_by` (user, rỗng khi còn chờ), `decided_at`, `reject_reason` (≤ 300 ký tự, tuỳ chọn), `user_id` (người dùng được tạo khi duyệt). Chỉ mục theo `status`. Dòng không xoá: là bằng chứng ai đăng ký, ai duyệt (cùng nhật ký).

**`registration_attempts`**: `id`, `ip`, `at`. Chỉ mục theo (`ip`, `at`). Dòng cũ hơn 24 giờ bị dọn mỗi khi có lần nộp mới (không cần tác vụ nền).

Mật khẩu **không** vào nhật ký: dùng lại `audit.redact`, và dữ liệu `after` của nhật ký chỉ chứa email, họ tên, phòng, trạng thái.

## 4. Luồng chính

**Nộp đăng ký** `POST /api/auth/register` (công khai, không cần CSRF vì chưa có phiên, như `/auth/login`):
1. Công tắc tắt → 404. Vượt giới hạn IP → 429 kèm thời gian chờ; ghi lần nộp vào `registration_attempts` (cả lần lỗi).
2. Kiểm hợp lệ: họ tên không rỗng, email đúng dạng và **đúng tên miền** cho phép, phòng tồn tại và đang hoạt động, mật khẩu qua `passwords.validate_policy`, hai ô mật khẩu giống nhau (lỗi theo từng ô).
3. Băm mật khẩu (luôn làm, để thời gian không đổi).
4. Nếu email đã có trong `users` (kể cả vô hiệu) hoặc `registration_requests` → **không tạo gì**, ghi nhật ký `registration.duplicate` (kèm IP), trả **cùng** phản hồi thành công.
5. Ngược lại tạo yêu cầu `pending`, ghi nhật ký `registration.submit`, trả phản hồi thành công.

**Đăng nhập** (`services/auth.authenticate`): khi không thấy `User`, thay vì `verify_dummy` ngay, tra `registration_requests` theo email. Có yêu cầu → verify mật khẩu với mã băm của yêu cầu. Đúng và `pending` → lỗi `registration_pending`; đúng và `rejected` → `registration_rejected`; **không tính vào khoá tạm**, ghi nhật ký. Sai, hoặc không có yêu cầu, hoặc đã `approved` (khi đó `User` có thật và đi nhánh thường) → như hiện nay (câu chung, tính khoá tạm). Thời gian xử lý các nhánh tương đương (đều đúng một lần băm).

**Duyệt** `POST /api/registrations/{id}/approve` (QT): giao dịch như ở mục 1; ghi `registration.approve` (người duyệt, người được duyệt). **Từ chối** `POST /api/registrations/{id}/reject` với `reason` tuỳ chọn; ghi `registration.reject`. Yêu cầu không còn `pending` → 409 "Yêu cầu này đã được xử lý".

**Danh sách** `GET /api/registrations?status=pending|approved|rejected&q=` (QT), phân trang dùng chung, mặc định `pending`, cũ nhất lên đầu. Không trả `password_hash`.

**Việc chờ tôi** (Q-C): `services/registration.py` đăng ký nhà cung cấp `registration` vào sổ của `inbox`; chỉ QT nhận, mỗi yêu cầu chờ là một dòng "Duyệt đăng ký của <họ tên>", liên kết tới trang yêu cầu.

## 5. API và mã lỗi

| API | Ai gọi | Ghi chú |
|---|---|---|
| `GET /api/auth/register/options` | công khai | `{enabled, domain, password_min_length, departments:[{id,name}]}` |
| `POST /api/auth/register` | công khai | trả `{ok:true}` + câu trung tính |
| `GET /api/registrations` | QT | phân trang, lọc trạng thái, tìm theo tên/email |
| `POST /api/registrations/{id}/approve` | QT | tạo `User`, chưa có vai trò |
| `POST /api/registrations/{id}/reject` | QT | `reason` tuỳ chọn |

Thêm vào `messages.py` (tiếng Việt, mỗi câu kèm cách sửa): `register_domain` (tên miền không được nhận, nêu tên miền cho phép), `register_rate_limited`, `registration_pending`, `registration_rejected`, `registration_decided`, `register_disabled`. Lỗi mật khẩu yếu và email sai dạng dùng lại `password_policy`, `email_invalid`.

Cấu hình mới (đọc trong `config.load_settings`, có mặc định an toàn, ghi vào `.env.example`): `CCM_SELF_REGISTER=1`, `CCM_REGISTER_EMAIL_DOMAIN=azb.com.vn`, `CCM_REGISTER_MAX_PER_HOUR=5`.

## 6. Giao diện

- `login.html` thêm dòng "Chưa có tài khoản? **Đăng ký**" dưới nút đăng nhập (ẩn nếu `options.enabled=false`).
- `register.html`: họ tên, email công ty (gợi ý `ten@azb.com.vn`), phòng ban (ô chọn tuỳ biến `ui/select.js`, theo skill `ui-controls`), mật khẩu, nhập lại mật khẩu, nút **"Gửi yêu cầu đăng ký"**; lỗi hiện **ở từng ô** bằng `showFieldErrors`. Sau khi gửi: màn "Đã gửi yêu cầu" nói rõ "quản trị viên sẽ duyệt, bạn đăng nhập được sau khi được duyệt" và nút "Về trang đăng nhập". Viết chữ theo skill `design:ux-copy`.
- `registrations.js` (QT): bảng yêu cầu, nút **Duyệt**; **Từ chối** mở hộp `ask` nhập lý do (không dùng hộp gốc); sau khi duyệt toast gợi ý "Nhớ gán vai trò ở trang Người dùng" kèm liên kết. Mục menu "Yêu cầu đăng ký" chỉ hiện với QT.
- Sửa JS/CSS thì tăng `?v=`; kiểm khổ 375px bằng skill `mobile-check`; không `alert/confirm/prompt` (test quét sẵn của 001 phải vẫn xanh).

## 7. Đối chiếu tiêu chí → test (`tests/test_009_registration.py`)

| TC | Test | Kiểm gì |
|---|---|---|
| TC1 | `test_tc1_pending_cannot_login_no_role` | Nộp hợp lệ: có yêu cầu `pending`, không có `User`, đăng nhập không vào được, không vai trò, không thấy dự án |
| TC2 | `test_tc2_wrong_domain_rejected` | Email ngoài tên miền (kể cả `azb.com.vn.evil.com`, hoa/thường) bị từ chối, thông báo nêu tên miền |
| TC3 | `test_tc3_weak_password_rejected` | Mật khẩu ngắn, trùng email, trong danh sách phổ biến, hai ô không khớp |
| TC4 | `test_tc4_existing_email_same_response` | Email đã có user / đang chờ / bị từ chối cho cùng phản hồi và cùng mã trạng thái như email mới; số dòng không đổi |
| TC5 | `test_tc5_only_admin_reviews` | Chưa đăng nhập 401; NV/PM… 403; QT 200; không API nào trả `password_hash` |
| TC6 | `test_tc6_approve_then_login_reject_blocks` | Duyệt: đăng nhập được, chưa có vai trò, không bắt đổi mật khẩu; từ chối: báo đúng lý do; duyệt hai lần → 409; mật khẩu sai không lộ trạng thái |
| TC7 | `test_tc7_audit_entries_no_password` | Có `registration.submit/approve/reject/duplicate`; quét nhật ký không có mật khẩu |
| TC8 | `test_tc8_rate_limit_per_ip` | Lần thứ 6 trong giờ bị 429; qua giờ (đổi `clock`) lại nộp được; IP khác không bị ảnh hưởng |
| TC9 | `test_tc9_register_page_static_ui` + kiểm 375px | Có `register.html`, nhãn cho từng ô, không dùng hộp thoại gốc, nút ≥ 44px; kiểm tay 375px ghi vào `docs/` |

Bổ sung (không có mã TC trong spec): công tắc tắt → 404; hai QT duyệt đồng thời chỉ một thành công; migration 0005 lên và xuống được; `.env.example` có đủ biến mới. Test dùng CSDL tạm và `mock.patch.dict(os.environ, …)`, không chạm dữ liệu thật; chạy **toàn bộ** bộ test (cả 113 test của 001) trước khi báo xong.

## 8. Rủi ro và việc để mở

- **Không xác minh email:** ai biết một email công ty có thể nộp yêu cầu mang tên email đó với mật khẩu tự chọn. Hậu quả bị chặn vì vẫn cần QT duyệt, và QT nên đối chiếu họ tên/phòng với người thật. Xác minh bằng thư chờ Q11 (chưa có email hệ thống).
- Giới hạn theo IP có thể chặn nhầm nhiều người cùng một địa chỉ (cùng mạng nội bộ sau NAT): giá trị chỉnh được bằng `CCM_REGISTER_MAX_PER_HOUR`.
- Yêu cầu bị từ chối không đăng ký lại được (mục 1); cần "mở lại yêu cầu" thì làm ở một đợt sau.
- Q-A, Q-B, Q-C ở spec vẫn dùng giá trị mặc định đã nêu.

## 9. Tài liệu đi kèm (làm cùng mã)
`docs/huong-dan/01-dang-nhap-va-viec-cho-toi.md` (cách đăng ký, trạng thái chờ), `02-quan-tri-nguoi-dung.md` (duyệt/từ chối, nhớ gán vai trò), `03-cai-dat-may-chu.md` (ba biến cấu hình mới), `.claude/rules/security.md` dự án nếu có và `docs/ra-soat-001.md` thêm mục rà soát đăng ký công khai; `.env.example`; `docs/quyet-dinh.md` ghi các quyết định ở mục 1; `CLAUDE.md` và `specs/README.md` cập nhật trạng thái.
