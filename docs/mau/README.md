# File Excel mẫu

Cập nhật: 26/11/2026. Lão đại sẽ gửi các file này để em đặt tên cột, kiểu dữ liệu và các trường hợp lỗi cho phần nhập Excel (spec 002, 003, 004, 005, 006).

## Cần những file nào
| Tên đề nghị | Dùng cho | Spec |
|---|---|---|
| `mau-ngan-sach-van-hanh.xlsx` | Mẫu ngân sách vận hành code 10–80 (cấu trúc cây mã và cột số tiền) | 002, 004 |
| `mau-cay-ma-chi-phi.xlsx` | Danh mục mã chuẩn nhiều cấp, và danh sách mã cũ cần ánh xạ nếu có | 002 |
| `mau-boq.xlsx` | BOQ hợp đồng | 003 |
| `mau-du-toan-du-thau.xlsx` | Dự toán dự thầu theo code (có "Bomsale" nếu là file riêng) | 003 |
| `mau-xuat-bravo.xlsx` | File kế toán xuất từ Bravo (chi phí, chứng từ) | 006 |
| `mau-cong-truong.xlsx` | File công trường đang dùng: sản lượng, chấm công, chi phí | 006 |
| `mau-bao-cao-kho-ngay.xlsx` | Báo cáo kho hàng ngày, phiếu nhập và xuất | 006 |

## File mẫu do em đề xuất (27/11/2026)
| File | Dùng cho | Trạng thái |
|---|---|---|
| `mau-nhap-ngan-sach-rev01.xlsx` | Nhập Rev01 (spec 004): một dòng lá một mã, cột `Mã chi phí` và `Số tiền` là bắt buộc, `Tên`, `Đơn vị`, `Khối lượng`, `Đơn giá`, `Ghi chú` để đối chiếu | **Đề xuất, chờ chị Thọ duyệt.** Số liệu giả. Đã thử đọc bằng bộ nhập Rev hiện có (đọc đủ 7 dòng, cột thừa bị bỏ qua) |

Lý do: file thật `VIHC0326-NET BUDGET` có 81 sheet, số lấy qua nhiều tầng công thức và tên vùng, không nhập thẳng được. Mẫu này là khuôn "cố định file" một sheet. Chưa thay thế file thật cho đến khi chị Thọ xác nhận sheet nguồn (câu hỏi Q4).

Không đủ hết cũng được; có file nào em đọc file đó và ghi vào spec phần cột chính xác.

## Phải ẩn số liệu thật trước khi đặt vào đây
Thư mục này nằm trong dự án nên **không để dữ liệu thật**:
- Đổi số tiền, khối lượng, đơn giá thật sang số giả nhưng **giữ nguyên cấu trúc**: tên cột, thứ tự cột, định dạng ngày và số, ô gộp, dòng tiêu đề, dòng tổng.
- Đổi tên nhà cung cấp, thầu phụ, chủ đầu tư, số hợp đồng, số chứng từ, tên người sang tên giả.
- Giữ lại vài dòng "khó": mã lạ, ngày sai định dạng, số âm, ô trống, dòng trùng. Em cần chúng để viết kiểm tra lỗi đúng thực tế.
- Không đưa số điện thoại, CCCD, lương cá nhân.

Lỡ đặt nhầm file chưa ẩn: báo em ngay để gỡ.
