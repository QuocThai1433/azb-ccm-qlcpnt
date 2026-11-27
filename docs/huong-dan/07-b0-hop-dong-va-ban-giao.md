# Hướng dẫn 7: B0 hợp đồng và bàn giao

Dành cho **Phòng dự thầu (DT)** lập hồ sơ, **PM/SM** nhận hoặc trả lại, **QS, Tổng GĐ, P.CCM** chỉ xem. Phiên bản phần mềm: spec 003 (26/11/2026).
Trang: thanh bên trái, nhóm **Các bước quản lý chi phí**, mục **B0 Hợp đồng**.

## 1. DT lập hồ sơ (phiếu ở trạng thái Nháp)
| Phần | Làm gì | Quy tắc |
|---|---|---|
| Hợp đồng | Điền và bấm **Lưu hợp đồng** | Bắt buộc: số hợp đồng, tên, ngày ký, chủ đầu tư, giá trị (VND, chưa VAT, số nguyên ≥ 0). Mỗi dự án **một** hợp đồng |
| BOQ | **Thêm nhóm**, **Thêm dòng** hoặc **Nhập BOQ từ Excel** | Nhóm tối đa 3 cấp. Thành tiền = khối lượng × đơn giá, **hệ thống tính** (làm tròn đồng). Tổng BOQ khác giá trị hợp đồng thì hiện **cảnh báo nêu số chênh**, vẫn lưu được |
| Dự toán dự thầu theo code | **Thêm dòng dự toán** hoặc nhập Excel | Mỗi nhánh mã chỉ nhập số ở **một cấp** (cha và con không cùng có số, để khỏi cộng đôi). Số tiền ≥ 0 |
| Lãi dự kiến sơ bộ | Chỉ xem | = giá trị hợp đồng − tổng dự toán. Âm thì cảnh báo đỏ. **Chỉ QS, PM/SM, Tổng GĐ, P.CCM thấy**; DT không thấy dòng này |
| Lưu ý quan trọng | **Thêm lưu ý** (mức Thấp/Trung bình/Cao) hoặc tích **Không có lưu ý** | Bắt buộc chọn một trong hai |
| Tệp đính kèm | **Đính kèm tệp** | Hợp đồng, Bản vẽ, Dự toán dự thầu, Khác. Chỉ nhận pdf, xlsx, xls, docx, doc, dwg, png, jpg; tối đa 50 MB; hệ thống kiểm **nội dung**, đổi đuôi tệp không qua được |

**So với ngày ký (27/11/2026):** đầu khung Hợp đồng có dòng *"So với ngày ký hợp đồng"*: ngày cập nhật gần nhất, số ngày cách ngày ký, và còn bao nhiêu ngày hoặc **trễ bao nhiêu ngày** so với ngày hoàn thành (nếu chưa nhập ngày hoàn thành thì lấy ngày ký + thời hạn thi công). Đây chỉ là phép so để xem, sửa hợp đồng **không** đổi ngày ký hay các số liệu đã ký; mỗi lần sửa vẫn ghi nhật ký giá trị cũ/mới.

### Gửi bàn giao
Bấm **Gửi bàn giao** khi **cả 5 mục** trong danh sách kiểm đạt: (1) hợp đồng đủ trường và có tệp Hợp đồng; (2) BOQ có dòng; (3) dự toán có dòng, tổng > 0; (4) có tệp Bản vẽ; (5) có lưu ý hoặc "Không có lưu ý". Thiếu mục nào, hệ thống liệt kê đúng mục đó. Phiếu đã gửi thì hồ sơ **khoá** với DT.

## 2. PM/SM nhận hoặc trả lại
- **Nhận bàn giao:** dự án chuyển sang **Lập ngân sách**; hồ sơ khoá với DT. Cần dự án đã có PM/SM phụ trách (quản trị viên đặt ở Thông tin dự án).
- **Trả lại:** bắt buộc lý do ít nhất 10 ký tự; phiếu về Nháp và DT sửa tiếp, lý do hiện cho DT.
- Mỗi dự án chỉ có **một** phiếu đang mở.

## 3. Đính chính (sau khi nhận, trước khi Rev01 được duyệt)
PM/SM sửa được hợp đồng, BOQ, dự toán, lưu ý, tệp. **Mỗi thay đổi hỏi lý do** (≥ 10 ký tự); nhật ký giữ giá trị **cũ và mới** cùng lý do. Sửa dự toán dự thầu **không** tự đổi Rev01 đang nháp (màn hình Rev sẽ cảnh báo). Sau khi **Rev01 được Tổng GĐ duyệt**, hồ sơ khoá hẳn; muốn đổi phải qua bước đổi ngân sách (B5, đợt sau). Từ khi nhận, chỉ thêm được tệp loại **Khác kèm ghi chú**.

## 4. Nhập Excel (cột tạm)
Cách làm như Hướng dẫn 6 (xem trước → nhập). **Cột tạm** vì công ty chưa gửi file mẫu: BOQ gồm `STT, Hạng mục, Đơn vị, Khối lượng, Đơn giá, Thành tiền`; dự toán gồm `Mã chi phí, Số tiền, Ghi chú`. Bấm **Tải tệp mẫu** trong hộp thoại. Lỗi hay gặp: thành tiền lệch quá 1 đồng, thiếu khối lượng hoặc đơn giá, mã chưa có trong cây mã (thêm mã hoặc ánh xạ nguồn Khác), STT trùng, nhóm cha không có. Nhập lại **cùng tệp** (cùng mã băm) thì có cảnh báo "Tệp này đã nhập ngày …".

## 5. Việc thường gặp
| Tình huống | Cách làm |
|---|---|
| Gửi bàn giao báo thiếu mục | Làm đủ mục được liệt kê rồi gửi lại |
| Cần sửa sau khi đã gửi | Nhờ PM/SM **Trả lại** |
| Sai số sau khi PM/SM nhận | PM/SM đính chính kèm lý do |
| Muốn xem ai sửa gì | Quản trị → Nhật ký hoạt động, lọc nhóm Hợp đồng/BOQ… |
