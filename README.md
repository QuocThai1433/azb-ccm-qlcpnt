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
| B5 | Lệch lớn / phát sinh → phiếu đổi ngân sách, duyệt xong sinh Rev mới (đã có từ 27/11/2026) |
| B6 | Lệch nhỏ → điều chỉnh kế hoạch chi tiết (quay về B2) |
| B7 | Đóng dự án & quyết toán (đã có từ 27/11/2026) |

**Trạng thái (26/11/2026):** đặc tả đợt 1 đã duyệt (`specs/`). Spec 001 (nền tảng) và spec 009 (tự đăng ký, chờ Quản trị viên duyệt) đã gộp vào `main`. **Spec 002 đã gộp vào `main`**: tạo và sửa dự án, danh mục mã chi phí chuẩn, cây mã 4 cấp của từng dự án, ánh xạ mã nguồn khác và nhập từ Excel. Hợp đồng, ngân sách, kế hoạch, thực tế là việc của spec 003 trở đi. Đợt 1 gồm nền tảng, B0 đến B4 và B6 tối giản. **Spec 003–008 đã code xong trên nhánh `claude/003-008-b0-den-b6`, chờ xem lại và gộp**: hợp đồng và bàn giao, ngân sách Rev, kế hoạch chi tiết theo tuần, ghi nhận thực tế và chốt kỳ, báo cáo so sánh và NCR (hướng dẫn `docs/huong-dan/07` đến `11`).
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
| Nạp dữ liệu mẫu để xem bước B1 (chỉ máy phát triển, không dùng cho dữ liệu thật) | `scripts\du-lieu-mau.bat` |
| Quên mật khẩu, không ai đăng nhập được: đặt lại mật khẩu và mở khoá một tài khoản | `scripts\reset-password.bat --email ...` |
| Chạy trên máy này, mở `http://127.0.0.1:8100` | `scripts\run.bat` |
| Chạy cho cả mạng nội bộ cùng truy cập | `scripts\run-lan.bat` |
| Chạy toàn bộ test | `scripts\test.bat` |

Cấu hình (cổng, thời hạn phiên, số lần sai mật khẩu…) đặt trong file `.env`, mẫu ở `.env.example`. Không có tài khoản hay mật khẩu mặc định: quản trị viên đầu tiên tạo bằng `scripts\create-admin.bat`, người đó bị buộc đổi mật khẩu ở lần đăng nhập đầu, rồi tạo người dùng khác trong giao diện (đang làm).

## Hướng dẫn sử dụng (`docs/huong-dan/`)
| Dành cho | File |
|---|---|
| Mọi người dùng (đăng nhập, việc chờ tôi, thùng rác) | `01-dang-nhap-va-viec-cho-toi.md` |
| Quản trị viên (người dùng, phòng ban, vai trò, nhật ký) | `02-quan-tri-nguoi-dung.md` |
| Người quản lý máy chủ (cài đặt, sao lưu, cập nhật, sự cố) | `03-cai-dat-may-chu.md` |
| Lập trình viên (cách thêm quyền, bảng, trang…) | `04-lap-trinh-vien.md` |
| QT, PM/SM, QS, P.CCM (dự án, cây mã chi phí, ánh xạ mã) | `05-du-an-va-ma-chi-phi.md` |
| QT, QS, P.CCM (nhập cây mã và ánh xạ từ Excel; cột tạm) | `06-nhap-excel-ma-chi-phi.md` |
| Mọi người dùng xem file mẫu; QT, Phòng dự thầu, P.CCM thêm, sửa, xoá (thư viện mẫu theo bước B0–B7) | `14-thu-vien-mau.md` |

Kết quả kiểm: `specs/001-nen-tang/nghiem-thu.md` và `specs/002-du-an-ma-chi-phi/nghiem-thu.md` (đối chiếu tiêu chí), `docs/ra-soat-001.md` và `docs/ra-soat-002.md` (trợ năng, bảo mật), `docs/kiem-tra-375px.md` (khổ điện thoại).

## Cho người đóng góp mã
Làm theo `specs/README.md`: spec → plan → tasks → code, mỗi bước chờ duyệt. Quy ước và cấu trúc thư mục ở `CLAUDE.md`.
