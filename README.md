# CCM – Quản lý chi phí nhà thầu

> Biết trước sẽ tiêu bao nhiêu – biết ngay đang tiêu bao nhiêu – cảnh báo sớm khi sắp lỗ.

Phần mềm giúp nhà thầu theo dõi chi phí công trình từ lúc nhận hợp đồng đến lúc quyết toán, theo 8 bước:

| Bước | Việc làm |
|---|---|
| B0 | Nhận hợp đồng, bàn giao từ dự thầu sang dự án |
| B1 | Lập kế hoạch tổng thể – ngân sách tổng, lãi dự kiến |
| B2 | Lập kế hoạch chi tiết – chia ngân sách theo tuần, hạng mục |
| B3 | Ghi nhận chi phí thực tế |
| B4 | So sánh, đánh giá kế hoạch với thực tế |
| B5 | Lệch lớn / phát sinh → kiểm soát thay đổi ngân sách (quay về B1) |
| B6 | Lệch nhỏ → điều chỉnh kế hoạch chi tiết (quay về B2) |
| B7 | Đóng dự án & quyết toán |

**Trạng thái (26/11/2026):** đặc tả đợt 1 đã duyệt (`specs/`). Đang làm spec 001 (nền tảng): đã có đăng nhập, đổi mật khẩu, phân quyền, quản lý người dùng, phòng ban và vai trò, nhật ký, thùng rác, việc chờ tôi, kèm giao diện theo azb.vn. Còn kiểm tra khổ điện thoại tự động, rà soát trợ năng và bộ hướng dẫn trước khi sang spec 002. Đợt 1 gồm nền tảng, B0 đến B4 và B6 tối giản.
Xem sơ đồ: mở `docs/so-do-ccm.html` bằng trình duyệt, hoặc đọc `docs/so-do-nguoi-dung.md`.

## Cài đặt và chạy (Windows, PowerShell)
Cần Python 3.12. Trong thư mục dự án:

```powershell
python -X utf8 -m venv .venv
.\.venv\Scripts\python -X utf8 -m pip install -r requirements-dev.txt
```

| Việc | Lệnh |
|---|---|
| Nâng cấp cơ sở dữ liệu lên bản mới nhất (lần đầu cũng chạy lệnh này) | `scripts\migrate.bat` |
| Tạo quản trị viên đầu tiên (chạy một lần sau `migrate.bat`; hỏi email, họ tên, mật khẩu tạm) | `scripts\create-admin.bat` |
| Chạy trên máy này, mở `http://127.0.0.1:8100` | `scripts\run.bat` |
| Chạy cho cả mạng nội bộ cùng truy cập | `scripts\run-lan.bat` |
| Chạy toàn bộ test | `scripts\test.bat` |

Cấu hình (cổng, thời hạn phiên, số lần sai mật khẩu…) đặt trong file `.env`, mẫu ở `.env.example`. Không có tài khoản hay mật khẩu mặc định: quản trị viên đầu tiên tạo bằng `scripts\create-admin.bat`, người đó bị buộc đổi mật khẩu ở lần đăng nhập đầu, rồi tạo người dùng khác trong giao diện (đang làm).

## Cho người đóng góp mã
Làm theo `specs/README.md`: spec → plan → tasks → code, mỗi bước chờ duyệt. Quy ước và cấu trúc thư mục ở `CLAUDE.md`.
