# 022 – Thao tác ngay trên danh sách nhiều dự án (B1–B7)

- Ngày lập: 04/12/2026 · Trạng thái: **bản nháp, chờ lão đại duyệt** · Phụ thuộc: 021, 003–008, 010, 011
- Nguồn yêu cầu: lão đại (04/12/2026): "B0 tương tác được nhiều dự án rồi, B1 đến B7 thì không". Hiện 021 chỉ cho **xem gộp** (mọi bước) và **ghi/nhập chi phí** (chỉ B3). Lão đại chọn đủ bốn hướng: sửa/ghi trực tiếp, duyệt hàng loạt, chốt kỳ nhiều dự án, nhập Excel nhiều dự án. Spec này **đảo lại phần "ngoài phạm vi" của 021** (duyệt hàng loạt, chốt kỳ nhiều dự án).

## 1. Nguyên tắc (áp cho mọi việc dưới đây)
1. **Không có quyền mới.** Mỗi thao tác kiểm `can()` ở **từng dự án** và đi qua đúng hàm dịch vụ của bước đó; danh sách gộp chỉ là chỗ bấm. Dự án người dùng không thấy xử lý như không tồn tại.
2. **Hành động có hậu quả (duyệt, trả lại, chốt kỳ) không "tất cả hoặc không gì"** như nhập liệu: mỗi dự án là một giao dịch riêng; dự án nào đủ điều kiện thì làm, dự án nào không thì bỏ qua kèm lý do. Cuối cùng hiện **bảng kết quả từng dự án** (thành công / bỏ qua vì sao).
3. **Bước không đảo ngược hỏi trước:** hộp xác nhận nêu số dự án, liệt kê tên, nút đỏ ghi đúng động từ ("Duyệt 5 phiếu", "Chốt kỳ 4 của 3 dự án"); chốt kỳ bắt **gõ lại số dự án**. Không có nút "chọn tất cả rồi chốt" mặc định: phải tích từng dòng hoặc "chọn các dòng đủ điều kiện" rồi xác nhận.
4. **Người gửi không tự duyệt bản mình gửi** và mọi luật tách quyền hiện có giữ nguyên, kiểm từng dòng.
5. Nhật ký ghi **từng dự án**, kèm mã lô thao tác chung để truy vết.
6. Giao diện theo cổng `truoc-khi-code-giao-dien.md`: sáng/tối, 375px, không hộp thoại gốc.

## 2. Bốn việc
### A. Sửa/ghi trực tiếp ngay trên dòng (B1, B2, B5, B7)
Trong danh sách gộp, dòng con có nút hành động theo quyền của người dùng ở dự án đó, mở **hộp thoại của đúng dự án** (không rời trang gộp), xong thì làm tươi dòng:
| Bước | Việc làm được ngay trên dòng |
|---|---|
| B1 | sửa số tiền một mã của Rev nháp; xác nhận phần của phòng (TP) |
| B2 | sửa số tuần của kế hoạch nháp (ô lưới gọn) |
| B5 | tạo phiếu đổi ngân sách nháp cho một dự án chọn từ danh sách; sửa số tiền phiếu nháp |
| B7 | điền hồ sơ quyết toán nháp |
Dòng chỉ xem (không quyền) không có nút. Việc nhập số liệu hàng loạt kiểu bảng tính (nhiều dự án cùng lúc như lưới B3) **chỉ làm cho B3 đã có**; B1/B2 nhập nhiều dự án qua Excel (việc D).

### B. Duyệt/trả lại hàng loạt (B0, B1, B2, B5, B7)
- Tích nhiều dòng thuộc nhiều dự án rồi chọn **Duyệt** hoặc **Trả lại** (trả lại phải có lý do chung, tối thiểu 10 ký tự như hiện nay).
- Dòng đủ điều kiện = trạng thái đang chờ **đúng bước duyệt** của người dùng (ví dụ PM/SM duyệt Rev chờ PM; TGĐ duyệt cuối). Dòng khác hiện mờ, không tích được, rê chuột thấy lý do.
- B0: nhận/trả lại bàn giao; B1: xác nhận của phòng, duyệt PM, duyệt cuối; B2: duyệt kế hoạch; B5: duyệt PM và duyệt cuối phiếu; B7: duyệt PM và duyệt cuối (đóng dự án là **duyệt cuối của B7**, nên cần gõ lại số dự án).

### C. Chốt kỳ nhiều dự án (B3, B4)
- Ở danh sách gộp B3 (xem theo kỳ), chọn các kỳ **đủ điều kiện chốt** của nhiều dự án; mỗi dự án đi qua **bảng kiểm chốt kỳ riêng** (dòng chưa kiểm, cần xem lại, thiếu nguồn chính).
- Dự án có cảnh báo cần tick "tôi đã xem" thì phải xem cảnh báo của **từng dự án**; không có ô tick chung. Dự án nào bị chặn thì bỏ qua và nói rõ.
- Chỉ QS (theo `period.close`) ở từng dự án; hệ thống sinh báo cáo kỳ cho từng dự án như hiện nay.

### D. Nhập Excel nhiều dự án cho B1 và B2
Mở rộng cách làm của 021 (cột **Công trình**, xem trước nhóm theo dự án, "Bỏ các dự án có lỗi", một giao dịch, lô chung):
- B1: số tiền theo mã vào **Rev nháp** của từng dự án (dự án chưa có Rev nháp thì báo lỗi, không tự tạo).
- B2: số tiền theo mã và tuần vào **kế hoạch nháp** của từng dự án.
- Nhập chỉ vào bản **nháp**; không bao giờ ghi đè bản đã duyệt (nguyên tắc không sửa đè baseline).

## 3. Trường hợp phải kiểm (bảng theo `lam-ky-truoc-khi-chot.md`)
Vai trò (QT, QS, PM, TGĐ, TP theo phòng, người gửi tự duyệt) · trạng thái dự án và phiên bản · **Rev sinh từ B5 (không có bước phòng xác nhận)** · kế hoạch v1 và v2+ · kỳ đã chốt/đang mở · dòng trong Thùng rác · hai người cùng thao tác (xung đột phiên bản: bỏ qua dòng và báo) · phiên hết hạn giữa chừng · 0, 1, rất nhiều dòng được chọn · giao diện rỗng, đang tải, lỗi, 375px.

## 4. Tiêu chí nghiệm thu (đo được)
| Mã | Tiêu chí |
|---|---|
| TC1 | Hành động trên dòng chỉ hiện khi `can()` đúng ở dự án đó; gọi API giả mạo dự án không quyền bị từ chối và không lộ dự án |
| TC2 | Duyệt hàng loạt: dòng đủ điều kiện được duyệt, dòng không đủ bị bỏ qua kèm lý do; người gửi không tự duyệt bản mình gửi; nhật ký từng dự án |
| TC3 | Trả lại hàng loạt bắt buộc lý do ≥ 10 ký tự; mọi dòng nhận cùng lý do |
| TC4 | Một dự án lỗi hoặc xung đột phiên bản không làm hỏng các dự án khác; bảng kết quả đúng |
| TC5 | Chốt kỳ nhiều dự án đi qua bảng kiểm từng dự án; cảnh báo phải được xác nhận riêng; kỳ chưa kết thúc/kỳ trước chưa chốt bị chặn |
| TC6 | Hộp xác nhận bước không đảo ngược nêu số dự án và bắt gõ lại số (chốt kỳ, đóng dự án) |
| TC7 | Nhập Excel B1/B2 nhiều dự án: xem trước không ghi gì; chỉ vào bản nháp; dự án không có bản nháp báo lỗi; một giao dịch; lô chung |
| TC8 | Sửa trực tiếp trên dòng dùng đúng quy tắc của màn một dự án (khoá bản đã duyệt, kỳ chốt) |
| TC9 | Giao diện: sáng, tối, 375px, rỗng/đang tải/lỗi, không hộp thoại gốc; chữ tiếng Việt có trong `texts.js` |

## 5. Câu hỏi còn mở (có mặc định nếu lão đại bỏ qua)
| # | Câu hỏi | Mặc định |
|---|---|---|
| Q22-1 | Duyệt cuối của B7 (đóng dự án) có cho làm hàng loạt không? | Có, nhưng bắt gõ lại số dự án và hiện từng tên |
| Q22-2 | "Sửa trực tiếp" B1/B2 có cần không khi đã có nhập Excel nhiều dự án? | Làm B1 (một mã) và B5; B2 chỉ qua Excel (lưới tuần nhỏ khó dùng trong danh sách) |
| Q22-3 | Duyệt hàng loạt có tách theo vai (PM chỉ thấy dòng chờ PM)? | Có: dòng không phải lượt của mình hiện mờ |
| Q22-4 | File Excel B1/B2 nhiều dự án dùng cột nào để nhận dạng dự án? | Cột **Công trình** như B3 (Q21-2 vẫn chờ file Bravo thật) |
| Q22-5 | Làm theo thứ tự nào? | D (Excel B1/B2) và B (duyệt hàng loạt) trước vì dùng nhiều nhất; C (chốt kỳ) cuối vì rủi ro cao nhất |

## 6. Ngoài phạm vi
Xuất Excel danh sách gộp; đổi quyền; chốt kỳ không qua bảng kiểm; sửa bản đã duyệt (vẫn phải tạo phiên bản mới ở B5/B6).
