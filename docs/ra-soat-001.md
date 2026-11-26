# Rà soát trợ năng và bảo mật – spec 001 (nền tảng)

Ngày: 26/11/2026 · Người rà: Claude Code (không phải kiểm toán độc lập) · Phạm vi: toàn bộ mã của spec 001 ở nhánh `claude/001-nen-tang`.
Skill `security-review` không chạy được vì kho chưa có nhánh `origin`; phần bảo mật dưới đây là rà soát theo danh sách kiểm của em, không phải kết quả của công cụ quét tự động.

## 1. Trợ năng (WCAG 2.1 AA)

### Đã sửa trong lượt rà
| Vấn đề | Tiêu chí | Cách sửa |
|---|---|---|
| Chữ phụ `--muted` trên nền xám nhạt chỉ đạt 4,25:1 | 1.4.3 | Đổi `#6b7686` thành `#5d6876` (≥ 4,5:1) |
| Viền ô nhập, ô chọn chỉ đạt 1,62:1 trên nền trắng | 1.4.11 | Token mới `--control-border: #7f8b9c` (3,46:1) cho viền control; `--line-2` chỉ còn dùng cho đường kẻ trang trí |
| Không có liên kết "bỏ qua, đến nội dung chính" | 2.4.1 | Thêm liên kết chỉ hiện khi Tab tới |
| Đổi trang không đổi tiêu đề tab, tiêu điểm không chuyển | 2.4.2, 2.4.3 | Mỗi trang đặt `document.title` theo tiêu đề và đưa tiêu điểm vào `h1`; bỏ `aria-live` ở vùng nội dung (đọc lại cả trang mỗi lần đổi) |
| Bảng rộng và thanh bước B0–B7 cuộn ngang nhưng bàn phím không tới được | 2.1.1 | Vùng cuộn có `tabindex="0"`, `role="region"` và tên |
| Ô lỗi không báo cho trình đọc màn hình | 3.3.1 | Thêm `aria-invalid` và `aria-describedby` trỏ tới câu lỗi; tự gỡ khi người dùng sửa ô |
| Nút ô chọn chỉ đọc nhãn, không đọc giá trị đã chọn | 4.1.2 | Tên nút là "Nhãn: giá trị" |
| Nhóm radio trong `askChoice` không có tên | 4.1.2 | `aria-label` lấy theo tiêu đề hộp thoại |

### Đạt sẵn
Ngôn ngữ trang `lang="vi"`; ảnh logo có `alt`; mọi ô nhập nằm trong `label`; trạng thái luôn có chữ và biểu tượng, không chỉ màu; tiêu điểm bàn phím luôn nhìn thấy; hộp thoại dùng `<dialog>` (khoá phần còn lại, Esc đóng, trả tiêu điểm về chỗ mở); bảng có `caption`, `th scope`, `aria-sort`; thông báo nhanh đọc qua vùng `aria-live`; chạm ≥ 44px ở khổ điện thoại (xem `kiem-tra-375px.md`); `prefers-reduced-motion` được tôn trọng.

### Chưa kiểm
- Chưa thử với trình đọc màn hình thật (NVDA, VoiceOver). Bảng ARIA ở trên là rà theo mã nguồn và kiểm bằng trình duyệt, không thay được thử nghiệm với người dùng khiếm thị.
- Chưa kiểm phóng to 200% bằng tay (khổ hẹp đã kiểm ở 375px).
- Menu ô chọn tuỳ biến (`role="listbox"`) hỗ trợ ↑ ↓ Enter Esc nhưng chưa dùng kiểu "gõ ký tự để nhảy tới mục" của hộp chọn gốc.

## 2. Bảo mật

### Đã kiểm, không thấy vấn đề
- **XSS:** giao diện dựng bằng DOM và `textContent`; chỉ có 2 chỗ dùng `innerHTML` (biểu tượng SVG viết sẵn, danh sách ô chọn có `esc()` cho mọi giá trị). CSP chặn script và style nội tuyến, chặn mọi nguồn ngoài (`default-src 'self'`); có test quét tĩnh.
- **Chuyển hướng mở:** sau đăng nhập chỉ nhận `next` là đường dẫn nội bộ dạng `/abc` (từ chối `//host`, `/\`, `/api/`).
- **SQL:** mọi truy vấn qua SQLAlchemy có tham số; ký tự `%`, `_`, `\` trong ô tìm kiếm được escape (có test).
- **Phân quyền ở máy chủ:** mọi API trừ `health` và `login` đòi đăng nhập (test duyệt toàn bộ route); dự án ngoài phạm vi trả 404 y hệt dự án không tồn tại; quyền tính lại mỗi yêu cầu nên gỡ quyền có hiệu lực ngay.
- **Phiên:** mã phiên ngẫu nhiên 256 bit, DB chỉ giữ SHA-256; cookie `HttpOnly`, `SameSite=Lax`; mỗi lần đăng nhập đổi mã; đổi hoặc đặt lại mật khẩu thu hồi phiên khác; CSRF theo phiên cho mọi yêu cầu ghi.
- **Mật khẩu:** scrypt (N=2^15, r=8, p=3), so sánh thời gian không đổi, email lạ vẫn tốn thời gian băm, mọi lỗi đăng nhập cùng một câu, khoá sau 5 lần sai.
- **Dữ liệu nhạy cảm:** mật khẩu tạm không lưu bản gốc và không vào nhật ký (test quét nhật ký tìm mật khẩu); log máy chủ chỉ ghi lỗi chưa lường trước kèm mã tham chiếu, không ghi nội dung yêu cầu; nhật ký có trigger chặn sửa và xoá.
- **Bí mật trong kho:** không có khoá, mật khẩu hay tài khoản mặc định (test quét mã và tài liệu); `.env`, `data/`, `.venv/` nằm trong `.gitignore`.

### Đã sửa trong lượt rà
- Thêm tiêu đề `Strict-Transport-Security` khi chạy sau HTTPS (`CCM_COOKIE_SECURE=1`).

### Rủi ro còn lại (chấp nhận cho đợt 1, cần lão đại biết)
| # | Rủi ro | Mức | Ghi chú và cách giảm |
|---|---|---|---|
| 1 | Chạy HTTP trong LAN thì mật khẩu và **mật khẩu tạm** đi qua mạng không mã hoá | Trung bình | Đây là Q11 chưa trả lời. Nên đặt HTTPS (proxy ngược của IT) trước khi dùng thật nhiều người, rồi bật `CCM_COOKIE_SECURE=1` |
| 2 | Khoá đăng nhập tính theo email: người lạ cố tình nhập sai 5 lần có thể khoá tài khoản của người khác 15 phút | Thấp | Đánh đổi quen thuộc giữa chống đoán mật khẩu và chống phá khoá; chưa có nút "mở khoá sớm" cho QT |
| 3 | Nhật ký ghi IP là địa chỉ của máy gọi trực tiếp; sau proxy ngược sẽ là IP của proxy | Thấp | Khi có proxy phải cấu hình tin cậy `X-Forwarded-For` (việc của giai đoạn triển khai) |
| 4 | Nhật ký truy cập của uvicorn ghi cả chuỗi truy vấn (ví dụ `?q=email`) | Thấp | Có thể tắt bằng `--no-access-log` hoặc cấu hình log khi triển khai |
| 5 | Phiên hết hạn vẫn nằm trong bảng `sessions`, chưa có việc dọn định kỳ | Thấp | Bảng sẽ lớn dần; viết việc dọn (bảng kỹ thuật được phép xoá) ở giai đoạn triển khai |
| 6 | Kiểm "luôn còn một QT" là kiểm rồi mới ghi; hai QT bấm vô hiệu nhau cùng lúc trên PostgreSQL có thể cùng qua | Thấp | SQLite ghi tuần tự nên không xảy ra; thêm khoá hàng khi chuyển PostgreSQL |
| 7 | Trigger chặn sửa nhật ký cho PostgreSQL **chưa chạy thử** (chưa có PostgreSQL) | Trung bình khi triển khai | Phải chạy migration và kiểm trên PostgreSQL trước khi dùng thật; TRUNCATE không bị trigger chặn, nên thu hồi quyền của tài khoản ứng dụng |
| 8 | Không giới hạn tốc độ cho các API ngoài đăng nhập | Thấp | Mạng nội bộ, người dùng đã xác thực; xem lại nếu mở ra internet |
| 9 | Chưa quét virus cho tệp tải lên | Tạm thời không áp dụng | Đợt 001 chưa có tải tệp; Q11 và spec 003 xử lý |
