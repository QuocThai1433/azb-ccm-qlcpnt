# 10. B3 Ghi nhận thực tế

Vào **Các bước quản lý chi phí → B3 Thực tế** (`/du-an/b3`), chỉ dùng khi dự án đã sang bước Thực hiện.

**Chi phí.** "Thêm chi phí": ngày (không ở tương lai), mã (lá của Rev hoặc mã con của lá), loại chứng từ, số tiền. Kỳ tự suy từ ngày. Hoá đơn, nghiệm thu cần số chứng từ; chấm công chỉ nhập số công và số tiền theo đội và ngày, không nhập tên công nhân. Công trường chỉ nhập được mã được giao.
**Nhập Excel** (KT, QS): chọn nguồn Bravo hoặc Công trường. Có lỗi thì không ghi gì và báo từng dòng (mã chưa ánh xạ, ngày thuộc kỳ đã chốt, ngày tương lai, số âm, dòng trùng). Cột Excel hiện là tạm (Q4).
**Nguồn tính chi phí.** Mỗi mã cấp 1 có nguồn được cộng vào chi phí. Mặc định mã 30: Xuất kho và Nhập tay; còn lại: Bravo và Nhập tay. Dòng nguồn khác có nhãn "đối chiếu" và không cộng. Tab "Đối chiếu nguồn" cho thấy tổng từng nguồn. PM/SM và quản trị viên đổi được bảng.
**Kho.** Phiếu xuất sinh tự động một dòng chi phí (số lượng × đơn giá). Phiếu nhập không sinh chi phí. Xuất vượt tồn hoặc đơn giá lệch hơn 20% so với lần nhập gần nhất chỉ cảnh báo.
**Kiểm tra.** Trưởng phòng/nhân viên phòng bấm "Đã kiểm tra" hoặc "Cần xem lại" (ghi lý do) cho dòng thuộc mã của phòng; không kiểm dòng do chính mình nhập. Dòng chưa kiểm vẫn được tính nhưng báo riêng.
**Điều chỉnh.** Dòng của kỳ đã chốt không sửa được. Dùng "Tạo bút toán điều chỉnh": dòng mới nằm ở kỳ đang mở, có lý do, liên kết dòng gốc; "chuyển sang mã khác" sinh cặp âm và dương.
**Chốt kỳ** (chỉ QS): kỳ phải kết thúc và kỳ trước đã chốt. Bảng kiểm hiện dòng chưa kiểm tra, cần xem lại và mã thiếu dữ liệu nguồn chính; có cảnh báo thì tick "Tôi đã xem các cảnh báo". Chốt xong không mở lại. Báo cáo kỳ được sinh cùng giao dịch; lỗi thì kỳ vẫn mở.

**Nhiều dự án một lần (03/12/2026).** Nút "Ghi nhiều dự án" và "Nhập Excel nhiều dự án" ở tab Chi phí, và chế độ "Tất cả dự án" ở đầu trang: xem [hướng dẫn 22](22-nhieu-du-an.md).
