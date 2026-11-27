# Hướng dẫn 8: B1 ngân sách (Rev)

Dành cho **QS** (lập), **trưởng phòng** (xác nhận phần của phòng), **PM/SM** và **Tổng GĐ** (duyệt). Phiên bản phần mềm: spec 004.
Trang: thanh bên trái, nhóm **Các bước quản lý chi phí**, mục **B1 Ngân sách**. Cần dự án ở bước **Lập ngân sách** (PM/SM đã nhận bàn giao ở B0).

## 1. QS lập Rev01
1. Bấm **Lập Rev** và chọn một trong ba cách: **Lấy từ dự toán dự thầu** (sao chép số theo code), **Tạo trống**, hoặc tạo trống rồi **Nhập từ Excel** (cột tạm: Mã chi phí, Số tiền, Ghi chú). Muốn tải Excel ngay, bấm **Tải ngân sách từ Excel** dưới nút Lập Rev: hệ thống lập Rev trống rồi mở luôn hộp chọn file (27/11/2026). Sau khi có Rev, nút **Nhập Excel** nằm ở đầu Rev khi Rev còn Nháp.
   - Không thấy các nút này? Trang tự ghi lý do ngay dưới "Dự án chưa có Rev": dự án còn ở bước Bàn giao (PM/SM chưa nhận bàn giao ở B0), đã qua bước Lập ngân sách, hoặc tài khoản không phải QS.
2. Bấm **Sửa số** ở từng nút **lá** để nhập số tiền (VND nguyên đồng, ≥ 0). **Nút cha luôn bằng tổng các nút con**, tự tính, không nhập tay. Mỗi nhánh chỉ nhập số ở một cấp; nhập ở nút con thì dòng 0 của nút cha tự bỏ.
3. Cột **Dự toán dự thầu** và **Chênh lệch** cho thấy bạn đã đổi bao nhiêu so với lúc dự thầu (chỉ người được xem hợp đồng thấy).
4. Mỗi dự án chỉ có **một Rev chưa duyệt** tại một thời điểm. Mã đã ngừng dùng không nhận số tiền mới.
5. Nếu dự toán dự thầu đổi sau khi tạo Rev, trang hiện cảnh báo "Dự toán dự thầu đã đổi sau khi tạo Rev"; số trong Rev không tự đổi.

**Lãi dự kiến** = giá trị hợp đồng − tổng Rev (hiện cho QS, PM/SM, Tổng GĐ, P.CCM). Lãi âm hiện nhãn đỏ ở mọi bước nhưng **không chặn gửi**.

## 2. Gửi lấy ý kiến
Bấm **Gửi lấy ý kiến** (chặn nếu tổng Rev bằng 0). Sau khi gửi QS **không sửa được** cho tới khi Rev bị trả về Nháp.

## 3. Trưởng phòng xác nhận
Mỗi phòng có code mang số tiền > 0 phải có **ít nhất một trưởng phòng** của phòng đó bấm **Đồng ý** hoặc **Yêu cầu sửa** (kèm ý kiến ≥ 10 ký tự). Bạn chỉ thấy các code của phòng mình, không thấy tổng Rev hay lãi. Phòng không có tiền thì không phải xác nhận.

## 4. Duyệt
| Bước | Ai | Điều kiện |
|---|---|---|
| PM/SM duyệt | PM/SM của dự án | Mọi phòng đã đồng ý |
| Tổng GĐ duyệt | Tổng GĐ | PM/SM đã duyệt |
Thứ tự được máy chủ kiểm: không bỏ bước dù gọi trực tiếp. **Lãi âm:** nút duyệt đổi thành **Duyệt dù lãi âm**, bắt buộc nhập lý do (≥ 10 ký tự).
**Từ chối ở bất kỳ bước nào** (hoặc phòng yêu cầu sửa): Rev về **Nháp**, bắt buộc lý do ≥ 10 ký tự. **Mọi xác nhận và duyệt trước đó mất hiệu lực** và phải làm lại, vì người duyệt phải duyệt đúng bản cuối. Lịch sử vẫn giữ các xác nhận cũ, ghi "ở bản trước".

## 5. Khi Tổng GĐ duyệt
Rev thành **Đã duyệt**, **khoá vĩnh viễn** (kể cả quản trị viên), trở thành **baseline**; dự án chuyển sang **Lập kế hoạch** (B2). Muốn đổi ngân sách sau này phải qua bước đổi ngân sách (B5, đợt sau).

## 6. Xuất Excel
Nút **Xuất Excel** chỉ chứa các dòng bạn được xem, có dòng "Xuất bởi …, lúc …" ở cuối.

## 7. Việc chờ tôi
Trang **Việc chờ tôi** hiện: Rev bị trả về (QS), phần phòng cần xác nhận (trưởng phòng), Rev chờ PM/SM, Rev chờ Tổng GĐ.
