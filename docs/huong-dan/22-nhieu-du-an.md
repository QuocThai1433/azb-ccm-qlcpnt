# 22. Thao tác nhiều dự án một lần (B0–B7)

Dành cho người làm ở nhiều dự án cùng lúc (kế toán, QS, phòng CCM, Tổng Giám đốc). Có ba việc, làm theo kiểu Bravo: một màn hình, nhiều dự án.

## 1. Xem gộp theo bước (A)
- Mỗi trang B0, B1, B2, B3, B4, NCR, B5, B6, B7 có hai nút ở đầu trang: **Dự án này** | **Tất cả dự án**. Lựa chọn được nhớ riêng cho từng bước.
- Chế độ **Tất cả dự án** là danh sách **nhóm theo dự án**, mỗi nhóm thu gọn được, có tổng ở dòng nhóm (ví dụ chi phí thực tế ở B3, ngân sách Rev hiệu lực ở B1). Chỉ **xem**: bấm một dòng để vào đúng dự án và đúng bước đó.
- Lọc: tìm theo mã hoặc tên dự án, chọn dự án, trạng thái, khoảng ngày, "Gồm dự án đã đóng". B3 có thêm cách xem **Theo kỳ** và **Từng dòng chi phí**.
- Chỉ hiện dự án bạn **được xem** và có quyền xem bước đó; số tiền chỉ hiện khi bạn được phép xem (người chỉ có phạm vi một phòng không thấy tổng toàn dự án). Danh sách tải theo trang (nút "Xem thêm dự án"); một dự án lỗi không làm hỏng cả trang, trang báo "N dự án chưa tải được".

## 2. Ghi nhận thủ công nhiều dự án (C)
B3, tab **Chi phí** (hoặc chế độ Tất cả dự án), nút **Ghi nhiều dự án**:
1. Mỗi dòng chọn **dự án**, ngày, mã chi phí (danh sách mã đổi theo dự án đã chọn), loại chứng từ, số chứng từ, đối tượng, số tiền (chấm công thì thêm số công). Nút **Thêm dòng** chép dự án, ngày và mã của dòng trên.
2. Bấm **Ghi tất cả**. Tối đa 200 dòng một lượt.
3. Có dòng lỗi thì **chưa ghi dòng nào**; dòng lỗi được tô đỏ kèm lý do ngay dưới dòng. Sửa rồi ghi lại.
4. Dòng có vẻ trùng chứng từ đã có (cùng ngày, số chứng từ, số tiền) làm hộp hỏi "Có dòng giống chứng từ đã có?": chọn **Vẫn ghi** nếu đúng là chứng từ khác.
Quyền kiểm lại ở máy chủ cho từng dòng: dự án bạn không thấy được xử lý như không tồn tại; dự án chưa sang bước Thực hiện hoặc đã đóng, kỳ đã chốt, mã không thuộc phần được giao đều bị từ chối ở đúng dòng đó.

## 3. Nhập Excel nhiều dự án (B)
B3, tab **Chi phí**, nút **Nhập Excel nhiều dự án**:
1. Chọn nguồn (Bravo hoặc Công trường), tải **tệp mẫu** (cột đầu là **Công trình**), điền rồi chọn tệp.
2. Cột **Công trình** ghi **mã dự án** (ví dụ P-001) hoặc đúng **tên dự án**; không phân biệt hoa thường và dấu. Tên trùng nhiều dự án thì báo kèm các mã, hãy ghi mã.
3. **Xem trước** (chưa ghi gì): bảng tóm tắt từng dự án (số dòng, tổng, số lỗi) và danh sách lỗi có cột Dự án. Mỗi dòng được kiểm theo luật của **chính dự án đó**, y như nhập một dự án.
4. Còn lỗi ở bất kỳ dự án nào thì không nhập được. Sửa tệp rồi chọn lại, hoặc bấm **Bỏ N dự án có lỗi** (chỉ hiện khi mọi lỗi gắn được dự án và còn dự án sạch) rồi **Nhập vào N dự án**. **Khôi phục các dự án đã bỏ** để quay lại. Dòng không khớp dự án nào không bỏ qua được, phải sửa tệp.
5. Nhập thật ghi **trong một giao dịch**: hoặc mọi dự án xong, hoặc không dự án nào. Mỗi dự án có một lô nhập riêng (xem ở nhật ký của dự án), cùng gắn vào một **lô chung**; tệp gốc lưu một lần. Nhập lại cùng tệp thì được cảnh báo "đã nhập vào dự án X ngày …".

### 3b. Nhập Excel Rev (B1) và kế hoạch (B2) nhiều dự án (04/12/2026, spec 022 việc D)
Ở danh sách gộp **B1** và **B2** có nút **Nhập Excel nhiều dự án**. Cách làm giống mục 3 (cột **Công trình**, xem trước theo dự án, bỏ dự án có lỗi, một giao dịch, lô chung) nhưng:
- B1: cột Công trình, Mã chi phí, Số tiền, Ghi chú. B2: cột Công trình, Mã chi phí, Tuần (ngày thứ Hai, dd/mm/yyyy), Số tiền. Tệp mẫu tải ngay trong hộp.
- **Chỉ ghi vào bản nháp có sẵn** của từng dự án (Rev nháp, kế hoạch nháp). Dự án chưa có bản nháp, bản đã gửi duyệt hoặc đã duyệt thì báo lỗi dự án đó; hệ thống **không tự tạo bản mới và không ghi đè bản đã duyệt**.
- Người nhập phải có quyền sửa bản nháp ở **từng** dự án (QS lập Rev; QS, chỉ huy trưởng, PM lập kế hoạch); dự án không có quyền báo lỗi, dự án không thấy giống như không tồn tại.

## 4. Không nằm trong phạm vi
Duyệt hàng loạt, chốt kỳ nhiều dự án, xuất Excel danh sách gộp. Các việc này vẫn làm từng dự án.

## 5. Cho người cài đặt
Migration `0027` thêm bảng `import_groups` và cột `import_batches.group_id`. Máy chủ SQLite tự nâng cấp khi khởi động; PostgreSQL chạy `scripts\migrate.bat` trước. Không có biến môi trường mới.
