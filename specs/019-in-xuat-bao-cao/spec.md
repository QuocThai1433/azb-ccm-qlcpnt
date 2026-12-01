# 019 – In, xuất và báo cáo hợp đồng

Ngày lập: 01/12/2026 · Duyệt gộp theo lệnh "làm 019"; **đã code xong 01/12/2026** · Phụ thuộc: 014–018.

## 1. Mục tiêu
Cho người dùng in biểu mẫu Word và xuất Excel từ hồ sơ QLTC, và xem báo cáo tổng hợp hợp đồng của dự án.

## 2. Nội dung
| Việc | Nơi bấm | Tệp |
|---|---|---|
| Phiếu chấp thuận hợp đồng / phụ lục | trang hợp đồng, phụ lục | .docx |
| Thông báo thanh toán (QS in, Chỉ huy trưởng và Giám sát ký, QS đính kèm bản scan) | trang thanh toán thầu phụ/NCC/đội nhóm | .docx |
| Thông báo quyết toán, Biên bản quyết toán | trang quyết toán | .docx |
| Xuất Excel bảng đơn giá, bill thanh toán, chi tiết mua hàng/BCH, bill quyết toán | các trang tương ứng | .xlsx |
| Báo cáo hợp đồng của dự án: giá trị hiệu lực, đã thanh toán, còn lại, quyết toán, giữ lại bảo hành, ngày hết bảo hành, tổng cộng | Hợp đồng và thanh toán → Báo cáo hợp đồng | màn hình và .xlsx |
(Kế hoạch ký kết đã có xuất Excel từ spec 014.)

## 3. Quy tắc
1. In và xuất **chỉ đọc**, dùng quyền xem của hồ sơ gốc (`contract.view`, `payment.view`); không ghi nhật ký.
2. Thông báo thanh toán chỉ cho loại thầu phụ/NCC/đội nhóm; loại khác báo lỗi 409 và dùng Xuất Excel.
3. Báo cáo hợp đồng cần `profit.view` (menu chỉ hiện cho người có quyền ở ít nhất một dự án; không có quyền thì trang báo "chưa có quyền").
4. Số liệu trên tệp in trùng số hiển thị trên màn hình (cùng hàm tính, không tính lại).
5. Tệp Word tạo bằng thư viện chuẩn, không cài thêm gói; mẫu là bản trình bày chuẩn chờ mẫu chính thức của AZB.

## 4. Ngoài phạm vi
Mẫu Word y hệt biểu mẫu AZB (chưa có tệp mẫu); báo cáo tài chính công trình đầy đủ doanh thu chi phí lãi (cần spec 015); in hàng loạt.

## 5. Tiêu chí nghiệm thu
TC1 in và xuất hợp đồng · TC2 thông báo thanh toán và xuất bill · TC3 thông báo, biên bản quyết toán và xuất bill · TC4 báo cáo hợp đồng (số, tổng, trường hợp chưa quyết toán) · TC5 quyền báo cáo và cờ menu · TC6 tệp .docx/.xlsx hợp lệ · TC7 giao diện.
Mã test: `tests/test_019_print_export.py`.
