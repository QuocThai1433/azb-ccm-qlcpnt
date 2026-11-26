# Nhật ký quyết định CCM

Mỗi dòng là một quyết định có ngày, người quyết và lý do. Hành vi phần mềm đổi thì sửa spec trước, rồi ghi một dòng vào đây.

## 26/11/2026: lão đại quyết khi duyệt hướng làm đặc tả
| Quyết định | Lý do | Spec |
|---|---|---|
| Đợt 1 làm nền tảng + B0 → B4 | Đúng giai đoạn 1 trong lộ trình; B5, B7 để sau vì team chưa chốt hết nghiệp vụ | 000 |
| Đưa **B6 bản tối giản** vào đợt 1 (spec 008) | KH chi tiết đã duyệt bị khoá, không có B6 thì người dùng không sửa được khi tiến độ lệch | 008 |
| Chạy trên máy chủ nội bộ AZB; Python FastAPI; giao diện HTML/JS thuần; SQLite khi phát triển, PostgreSQL khi chạy thật | Dữ liệu ngân sách không ra ngoài công ty; đúng quy ước frontend không framework | 000 |
| Tài khoản riêng, phân quyền theo vai trò, dự án và nhóm code | Phòng nào chỉ thấy và sửa code của phòng đó | 001 |
| Dữ liệu Bravo nhập bằng file Excel xuất ra | An toàn, không đụng CSDL kế toán, dễ làm | 006 |
| Ngưỡng ⑤/⑥ mặc định 5%, chỉnh được theo dự án | Team chưa trả lời; số này cấu hình được nên đổi sau không phải sửa mã | 002, 007 |
| NCR tự mở khi code vượt ngưỡng, PM/SM duyệt đóng | Khớp việc "mở và đóng NCR các chi phí vượt" trong tài liệu team | 007 |
| 1 dự án = 1 hợp đồng, chỉ VND | Đơn giản nhất cho đợt 1; VO là phụ lục xử lý ở B5 | 003 |
| Lão đại sẽ gửi file mẫu đã ẩn số liệu thật vào `docs/mau/` | Cột Excel phải theo mẫu thật, không đoán | 003, 004, 006 |
| Chi phí vật tư (code 30) tính **khi xuất kho** dùng cho công trình | Sát mức tiêu hao thật, tránh tính sớm khi mua dự trữ | 006 |
| B1: phòng có code xác nhận phần mình → PM/SM → Tổng GĐ. B2 và B6: PM/SM duyệt | Khớp chuỗi duyệt team ghi: QS lập, PM/SM và trưởng phòng duyệt, Tổng GĐ duyệt cuối | 004, 005, 008 |
| KH chi tiết nhập theo **tuần**, chốt và so sánh **2 tuần một kỳ**, xem gộp theo tháng | Team ghi "tuần/tháng" cho kế hoạch và "2 tuần/lần" cho kỳ; tuần là đơn vị nhỏ nhất ghép được cả hai | 005 |

## 26/11/2026: giao diện theo azb.vn
Lấy từ trang azb.vn ngày 26/11/2026: xanh `#004c97`, cam `#f47a20`, xanh nhạt `#44a0dd`, chữ `#393939`, Roboto, tiêu đề in hoa đậm màu xanh, menu in hoa có chấm cam ở mục đang chọn, dải gradient xanh, chân trang nền tối. Lão đại yêu cầu "giao diện theo azb.vn". Chi tiết ở `specs/000-tong-quan/spec.md` mục 10 và `.claude/rules/giao-dien-azb.md`.

## 26/11/2026: lão đại duyệt spec đợt 1
Duyệt `spec.md` của 000–008. Các câu hỏi Q1–Q16 chưa trả lời được duyệt kèm giá trị mặc định ghi ở spec 000 mục 14; lão đại trả lời khác thì sửa spec trước.

## 26/11/2026: quyết định công nghệ khi lập plan 001
| Quyết định | Lý do | Ai quyết |
|---|---|---|
| Truy cập dữ liệu bằng **SQLAlchemy 2.0 + Alembic** | Một mã chạy cả SQLite và PostgreSQL; nâng cấp cấu trúc bảng có kiểm soát | Lão đại |
| PostgreSQL **chưa quyết** đặt ở đâu; làm SQLite trước, chuyển PostgreSQL ở giai đoạn triển khai | Chưa biết máy chủ nào; tránh chờ hạ tầng | Lão đại |
| Logo sao chép cục bộ từ `azb-brain/frontend/logo.png` và `logo-white.png` | Đã có sẵn trên máy, không tải internet | Lão đại |
| Font Roboto tải một lần từ Google Fonts rồi lưu trong dự án; em hỏi lại tên tệp, nguồn, dung lượng ngay trước khi tải | Chạy không cần internet, đúng font azb.vn | Lão đại |
| Băm mật khẩu bằng **scrypt của thư viện chuẩn** (N=2^15, r=8, p=3), không thêm thư viện | Cùng cách azb-brain đang dùng, tham số mạnh hơn, không thêm phụ thuộc | Em (chờ duyệt plan) |
| Bổ sung spec 001: lệnh tạo QT đầu tiên, luôn còn ít nhất một QT (TC17, TC18) | Không để tài khoản mặc định; không tự khoá mình khỏi hệ thống | Em (chờ duyệt plan) |
| Cổng chạy 8100 (azb-brain đang dùng 8000) | Chạy song song được | Em |

## 26/11/2026: lão đại duyệt plan 001
Duyệt `specs/001-nen-tang/plan.md`, gồm băm mật khẩu bằng scrypt chuẩn, bổ sung TC17 và TC18 vào spec 001, cổng 8100. Em viết `tasks.md` 001, chờ duyệt rồi mới code.

## Giả định em chọn, **chưa được lão đại xác nhận**
Danh sách Q1–Q16 và giá trị mặc định ở `specs/000-tong-quan/spec.md` mục 14. Ví dụ: chỉ tiếng Việt, ngưỡng ⑥ riêng cùng mặc định 5%, ngưỡng tính ở code cấp 1, nguồn chi phí chính là Bravo, không mở lại kỳ đã chốt, dòng chưa kiểm tra vẫn tính vào báo cáo. Lão đại trả lời xong thì sửa spec và chuyển dòng tương ứng lên bảng trên.
