# Hướng dẫn 7: B0 hợp đồng và bàn giao

Dành cho **Phòng dự thầu (DT)** lập hồ sơ, **PM/SM** nhận hoặc trả lại, **QS, Tổng GĐ, P.CCM** chỉ xem. Phiên bản phần mềm: spec 003 (cập nhật 27/11/2026: bỏ nhập BOQ và dự toán, đính kèm nhiều tệp).
Trang: thanh bên trái, nhóm **Các bước quản lý chi phí**, mục **B0 Hợp đồng**.

## 1. DT lập hồ sơ (phiếu ở trạng thái Nháp)
| Phần | Làm gì | Quy tắc |
|---|---|---|
| Hợp đồng | Điền và bấm **Lưu hợp đồng** | Bắt buộc: số hợp đồng, tên, ngày ký, chủ đầu tư, giá trị (VND, chưa VAT, số nguyên ≥ 0). Mỗi dự án **một** hợp đồng. **Điều khoản tài chính** (không bắt buộc, theo mẫu Bravo, từ 04/12/2026): tỷ lệ hoàn ứng, tỷ lệ giữ lại, tỷ lệ giữ lại bảo hành, tỷ lệ thanh toán (mỗi ô 0 đến 100 %, tối đa hai số lẻ, gõ dấu phẩy hoặc chấm đều được) và **Tạm ứng** (số tiền VND, ≥ 0), cùng ba ngày: **Ngày kết thúc hợp đồng**, **Ngày thanh lý**, **Ngày kết thúc bảo lãnh** (cột j, k, l của Bravo). Để trống thì hệ thống hiểu là "chưa nhập". Các số này mới chỉ **lưu và hiển thị**, chưa tự tính vào thanh toán hay quyết toán |
| Lưu ý quan trọng | **Thêm lưu ý** (mức Thấp/Trung bình/Cao) hoặc tích **Không có lưu ý** | Bắt buộc chọn một trong hai |
| Tệp đính kèm | **Đính kèm tệp**, chọn hoặc **kéo thả nhiều tệp một lượt** (kéo thả vào khối Tệp đính kèm cũng được) | Khách gửi file nào thì đính kèm file đó: Hợp đồng, Bản vẽ, **BOQ hợp đồng**, Dự toán dự thầu, Khác. Mỗi tệp **tích một hoặc nhiều loại** bằng các ô tích (27/11/2026): file tổng hợp hợp đồng và BOQ thì tích cả **Hợp đồng** và **BOQ hợp đồng**, tệp được tính vào cả hai mục. Hệ thống đoán loại theo tên (tên có "HĐ" và "BOQ" thì tích sẵn cả hai), bạn sửa được; tệp chưa tích loại nào thì hệ thống báo đúng tên tệp đó. Sau khi PM/SM nhận chỉ tích được **Khác** Chỉ nhận pdf, xlsx, xls, docx, doc, dwg, png, jpg, jpeg; tối đa 50 MB mỗi tệp; hệ thống kiểm **nội dung**, đổi đuôi tệp không qua được. Tệp nào lỗi thì báo đúng tên tệp đó, các tệp còn lại vẫn đính kèm. **Bấm tên tệp** để xem: PDF và ảnh mở ở tab mới, loại khác bấm là tải về; nút **Tải về** luôn tải xuống |
| Đường link | **Thêm đường link**, dán link tới nơi chứa hồ sơ tổng hợp (Drive, SharePoint...), rồi **tích các loại tài liệu có trong đó** (Hợp đồng, Bản vẽ, BOQ hợp đồng, Dự toán dự thầu, Khác) | Một link đại diện cho nhiều loại cùng lúc. Chỉ nhận link bắt đầu bằng http:// hoặc https://. Bấm **Mở link** để xem (mở tab mới). Link có tích Hợp đồng hoặc Bản vẽ vẫn tính vào danh sách kiểm. Hệ thống không tải nội dung link, người xem cần có quyền truy cập ở nơi lưu. Sau khi PM/SM nhận chỉ thêm được link loại Khác |

**So với ngày ký (27/11/2026):** đầu khung Hợp đồng có dòng *"So với ngày ký hợp đồng"*: ngày cập nhật gần nhất, số ngày cách ngày ký, và còn bao nhiêu ngày hoặc **trễ bao nhiêu ngày** so với ngày hoàn thành (nếu chưa nhập ngày hoàn thành thì lấy ngày ký + thời hạn thi công). Đây chỉ là phép so để xem, sửa hợp đồng **không** đổi ngày ký hay các số liệu đã ký; mỗi lần sửa vẫn ghi nhật ký giá trị cũ/mới.

### Gửi bàn giao
Bấm **Gửi bàn giao** khi **cả 3 mục** trong danh sách kiểm đạt: (1) hợp đồng đủ trường và có tệp loại Hợp đồng; (2) có tệp loại Bản vẽ; (3) có lưu ý hoặc "Không có lưu ý". Thiếu mục nào, hệ thống liệt kê đúng mục đó. BOQ và dự toán không còn nhập tay hay bắt buộc, chỉ đính kèm file khách gửi. Phiếu đã gửi thì hồ sơ **khoá** với DT.

## 2. PM/SM nhận hoặc trả lại
- **Nhận bàn giao:** dự án chuyển sang **Lập ngân sách**; hồ sơ khoá với DT. Cần dự án đã có PM/SM phụ trách (quản trị viên đặt ở Thông tin dự án).
- **Trả lại:** bắt buộc lý do ít nhất 10 ký tự; phiếu về Nháp và DT sửa tiếp, lý do hiện cho DT.
- Mỗi dự án chỉ có **một** phiếu đang mở.

## 3. Đính chính (sau khi nhận, trước khi Rev01 được duyệt)
PM/SM sửa được hợp đồng, lưu ý, tệp. **Mỗi thay đổi hỏi lý do** (≥ 10 ký tự); nhật ký giữ giá trị **cũ và mới** cùng lý do. Sau khi **Rev01 được Tổng GĐ duyệt**, hồ sơ khoá hẳn; muốn đổi phải qua bước đổi ngân sách (B5, đợt sau). Từ khi nhận, chỉ thêm được tệp loại **Khác kèm ghi chú**.

## 4. Việc thường gặp
| Tình huống | Cách làm |
|---|---|
| Gửi bàn giao báo thiếu mục | Làm đủ mục được liệt kê rồi gửi lại |
| Cần sửa sau khi đã gửi | Nhờ PM/SM **Trả lại** |
| Sai số sau khi PM/SM nhận | PM/SM đính chính kèm lý do |
| Muốn xem ai sửa gì | Quản trị → Nhật ký hoạt động, lọc nhóm Hợp đồng… |
