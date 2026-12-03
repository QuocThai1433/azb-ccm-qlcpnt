# 003 – B0: Hợp đồng và bàn giao dự án

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Phụ thuộc: 002
- Mục tiêu: hồ sơ trúng thầu chuyển từ Phòng dự thầu sang Ban quản lý dự án **một lần, đủ hồ sơ, không gửi file qua lại**. Kết quả của B0 là đầu vào của B1.

> **Đổi 27/11/2026 (lão đại quyết, khách gửi file đính kèm chứ không nhập tay):** bỏ nhập **BOQ** và **dự toán dự thầu theo code** khỏi B0 (giao diện lẫn điều kiện gửi), kéo theo bỏ cảnh báo tổng BOQ lệch hợp đồng, bỏ "lãi dự kiến sơ bộ" ở B0, bỏ nhập Excel BOQ/dự toán trên giao diện, và Rev01 ở B1 chỉ còn cách tạo trống hoặc nhập Excel. **Tệp đính kèm** thành phần chính: đính kèm **nhiều tệp một lượt**, có loại mới **BOQ hợp đồng**. Các mục 3, 4, 6 dưới đây giữ lại để tra lịch sử; bảng dữ liệu và API cũ (`/boq-lines`, `/bid-estimates`, nhập Excel) vẫn còn, giao diện không gọi. Danh sách kiểm còn 3 mục (mục 7). TC3, TC4, TC5, TC11, TC12 không còn áp dụng trên giao diện.

## 1. Phạm vi
**Trong:** hợp đồng (1 dự án = 1 hợp đồng), BOQ, dự toán dự thầu theo code, tệp đính kèm (hợp đồng, bản vẽ…), danh sách lưu ý quan trọng, phiếu bàn giao (gửi, nhận, trả lại), đính chính trước khi Rev01 được duyệt, nhập Excel.

**Ngoài:** phụ lục hợp đồng và VO (B5, đợt sau), nhiều hợp đồng một dự án, ngoại tệ.

## 2. Hợp đồng
| Trường | Quy tắc |
|---|---|
| Số hợp đồng, tên hợp đồng | Bắt buộc |
| Ngày ký | Bắt buộc |
| Chủ đầu tư | Bắt buộc |
| Giá trị hợp đồng (VND) | Số nguyên ≥ 0. Giả định là **giá chưa VAT** (Q7) |
| VAT (%) | Tuỳ chọn, không đặt mặc định (người nhập tự điền theo hợp đồng). Chỉ để tham khảo, mọi phép so sánh dùng giá chưa VAT |
| Thời hạn thi công | Số ngày, hoặc ngày hoàn thành |
| ~~Điều khoản thanh toán~~ | Đã bỏ khỏi giao diện 04/12/2026 (lão đại: "bỏ luôn"). Cột `payment_terms` giữ trong CSDL để không mất dữ liệu cũ, API vẫn nhận nhưng form không còn gửi |
| Ghi chú | Văn bản tự do |

## 3. BOQ hợp đồng (đã bỏ khỏi giao diện 27/11/2026)
- Dòng gồm số thứ tự, hạng mục, đơn vị, khối lượng, đơn giá, thành tiền = khối lượng × đơn giá (làm tròn đến đồng, hệ thống tính, người dùng không gõ). Cho phép nhóm hạng mục tối đa 3 cấp; tổng nhóm bằng tổng con.
- Tổng BOQ khác giá trị hợp đồng thì **cảnh báo, không chặn** (có thể do giảm giá hay làm tròn), ghi rõ chênh bao nhiêu.
- Nhập tay hoặc nhập từ Excel (mục 6).

## 4. Dự toán dự thầu theo code (đã bỏ khỏi giao diện 27/11/2026)
- Bảng (code, số tiền, ghi chú) theo **cấu trúc mẫu ngân sách vận hành của công ty, code 10–70**. Đây là chỗ team ghi "Bomsale theo mẫu ngân sách vận hành"; em hiểu là BOQ đã được quy về cấu trúc code để làm điểm xuất phát cho Rev01 (Q2). Nếu Q2 trả lời khác, mục này sửa lại.
- Nhập ở cấp code nào tuỳ file bàn giao (cấp 1 trở xuống). Số tiền ≥ 0.
- **Lãi dự kiến sơ bộ** = giá trị hợp đồng − tổng dự toán dự thầu theo code; % = lãi / giá trị hợp đồng. Âm thì hiện cảnh báo đỏ, không chặn. Chỉ các vai trò được xem lãi mới thấy (000 mục 7).

## 5. Tệp đính kèm, lưu ý quan trọng
- Tệp gắn loại: Hợp đồng, Bản vẽ, **BOQ hợp đồng**, Dự toán dự thầu, Khác. Quy tắc tệp theo R10 (000). **Đính kèm được nhiều tệp một lượt** (chọn hoặc kéo thả; mỗi tệp **tích một hoặc nhiều loại** (27/11/2026; ví dụ một PDF tổng hợp tích cả Hợp đồng và BOQ hợp đồng), đoán theo tên và sửa được; tệp lỗi báo đúng tên, tệp còn lại vẫn lưu).
- **Đính kèm bằng đường link** (28/11/2026): link tới nơi đã chứa hồ sơ tổng hợp (Drive, SharePoint...); người dùng **tích các loại tài liệu có trong link** (Hợp đồng, Bản vẽ, BOQ hợp đồng, Dự toán dự thầu, Khác), không có ô tên hay ghi chú. Chỉ nhận http/https, bấm mở tab mới, gỡ như tệp. Link có tích Hợp đồng/Bản vẽ tính vào danh sách kiểm. Sau khi PM/SM nhận chỉ thêm được link loại Khác.
- Lưu ý quan trọng là danh sách mục (nội dung, mức Thấp/Trung bình/Cao, người nhập, ngày). Nếu không có thì bấm "Không có lưu ý" (bắt buộc chọn một trong hai, để không ai quên mà cũng không bị ép bịa).

## 6. Nhập BOQ và dự toán từ Excel (đã bỏ khỏi giao diện 27/11/2026)
Cột chi tiết **chờ file mẫu (Q4)**. Quy trình như 002 mục 6 (đọc không ghi, xem trước, báo lỗi theo dòng, chỉ xác nhận khi hết lỗi, ghi tất cả hoặc không ghi). Kiểm bắt buộc:
- Mã code không có trong cây và không có trong ánh xạ → lỗi kèm "Thêm vào ánh xạ".
- Thành tiền lệch quá 1 đồng so với khối lượng × đơn giá → lỗi.
- Số âm, ô trống ở cột bắt buộc, đơn vị lạ, dòng trùng hoàn toàn → lỗi hoặc cảnh báo ghi rõ ở từng dòng.
- Nhập lại một tệp có cùng mã băm đã nhập → cảnh báo "Tệp này đã nhập ngày …", cho phép huỷ.

## 7. Phiếu bàn giao
**Danh sách kiểm bắt buộc trước khi gửi (3 mục từ 27/11/2026):**
1. Hợp đồng: đủ trường bắt buộc và có ít nhất một tệp loại Hợp đồng.
2. Bản vẽ: ít nhất một tệp loại Bản vẽ.
3. Lưu ý quan trọng: có mục hoặc đã chọn "Không có lưu ý".

**Trạng thái:** `Nháp` → `Đã gửi` → `Đã nhận` hoặc `Trả lại` (kèm lý do ≥ 10 ký tự, về `Nháp`). Chỉ có một phiếu đang mở mỗi dự án. DT lập và gửi; PM/SM nhận hoặc trả.

**Khi PM/SM nhận:** dự án chuyển `LAP_NGAN_SACH`; hồ sơ khoá, DT chỉ còn xem. Chỉ thêm được tệp loại Khác kèm ghi chú.

**Đính chính:** từ lúc nhận cho tới khi **Rev01 được TGD duyệt**, PM/SM được sửa hợp đồng, BOQ, dự toán khi có lý do (bắt buộc). Nhật ký giữ giá trị cũ và mới. Sửa dự toán dự thầu **không** tự đổi Rev01 đang nháp; màn hình Rev hiện cảnh báo "Dự toán dự thầu đã đổi sau khi tạo Rev01". Sau khi Rev01 được duyệt, hồ sơ khoá hẳn; thay đổi phải qua B5 (đợt sau).

## 8. Tiêu chí chấp nhận
- **TC1** Một dự án chỉ tạo được một hợp đồng; tạo hợp đồng thứ hai bị từ chối.
- **TC2** Thiếu số hợp đồng, ngày ký, chủ đầu tư hoặc giá trị bị từ chối, nêu đúng trường thiếu.
- **TC3** Thành tiền dòng BOQ = khối lượng × đơn giá làm tròn đồng; tổng nhóm bằng tổng con; ba dòng có số lẻ vẫn cộng khớp tuyệt đối (kế thừa TC-G6).
- **TC4** Tổng BOQ khác giá trị hợp đồng hiện cảnh báo nêu số chênh nhưng vẫn lưu được.
- **TC5** Lãi dự kiến sơ bộ với hợp đồng 10.000.000.000 và dự toán 9.200.000.000 là 800.000.000, 8,00%; dự toán 10.500.000.000 hiện cảnh báo lãi âm; người không có quyền xem lãi không thấy dòng này trong giao diện và trong API (kế thừa TC-G3).
- **TC6** Gửi bàn giao khi thiếu một trong 3 mục kiểm bị chặn và liệt kê đúng mục thiếu.
- **TC7** Gửi đủ, PM/SM nhận: dự án chuyển `LAP_NGAN_SACH`, hồ sơ khoá với DT, nhật ký ghi người nhận và thời điểm.
- **TC8** PM/SM trả lại không nhập lý do (hoặc dưới 10 ký tự) bị từ chối; trả lại có lý do thì phiếu về `Nháp` và DT sửa được.
- **TC9** Không thể có hai phiếu bàn giao đang mở cùng lúc trên một dự án.
- **TC10** Trong lúc Rev01 chưa được duyệt, PM/SM đính chính được kèm lý do; nhật ký có giá trị cũ và mới; sau khi Rev01 được duyệt mọi chỉnh sửa hồ sơ B0 bị từ chối.
- **TC11** Sau đính chính dự toán, Rev01 nháp không đổi số và có cảnh báo như mục 7.
- **TC12** Nhập Excel BOQ có dòng sai thành tiền, mã lạ, ô trống: không ghi gì, báo đủ lỗi theo dòng, sửa hết thì ghi đủ tất cả.
- **TC13** Nhập lại tệp có cùng mã băm: cảnh báo và cho huỷ.
- **TC14** Tệp tải lên sai loại (đổi đuôi `.exe` thành `.pdf`), quá 50 MB hoặc tên chứa ký tự đường dẫn bị từ chối; tệp hợp lệ chỉ tải được bởi người có quyền (kế thừa R10, TC-G3).
- **TC15** DT chỉ thấy phần B0 của dự án được gán, không thấy Rev hay thực tế.

- **TC16** (27/11/2026) Đính kèm nhiều tệp một lượt, kể cả loại BOQ hợp đồng và Dự toán dự thầu, đều lưu được mà không cần nhập BOQ tay (`test_many_attachments_and_boq_kind_without_manual_boq`; giao diện: `test_b0_ui_multi_file_and_no_boq_bid_panels`).
- **TC17** (28/11/2026) Đính kèm bằng link tích nhiều loại: nhận http/https, từ chối javascript:/ftp/chuỗi bừa/không tích loại, một link đủ Hợp đồng và Bản vẽ qua cả hai mục kiểm, không tải về được, gỡ được (`test_tc17_attach_by_link`).
- **TC18** (27/11/2026) Một tệp tích nhiều loại (ví dụ Hợp đồng + BOQ hợp đồng) tính vào đủ các mục kiểm tương ứng và hiện đủ tên các loại; loại không hợp lệ hoặc danh sách rỗng bị từ chối (422); sau khi PM/SM nhận chỉ nhận tệp chỉ tích Khác; vẫn gửi một loại đơn như cũ được (`test_tc18_file_multiple_kinds`; giao diện: `test_b0_ui_file_kind_checkboxes`).

## 9. Hướng dẫn cần viết
Phòng dự thầu: cách lập hồ sơ bàn giao, bảng cột Excel mẫu, danh sách kiểm. PM/SM: nhận hoặc trả bàn giao, đính chính. Kỹ thuật: cách thêm loại tệp.

## 10. Câu hỏi còn mở riêng của tính năng
Q2 ("Bomsale"), Q4 (file mẫu), Q7 (VAT), Q11 (diệt virus quét tệp tải lên) ở 000 mục 14.
