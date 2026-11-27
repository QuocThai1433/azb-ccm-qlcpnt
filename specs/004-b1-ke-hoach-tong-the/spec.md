# 004 – B1: Kế hoạch tổng thể (ngân sách Rev01)

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Phụ thuộc: 003
- Mục tiêu: có **Rev01**, ngân sách mục tiêu theo code, được các phòng xác nhận phần của mình, PM/SM và Tổng GĐ duyệt, rồi khoá làm baseline cho mọi so sánh sau này.

> **Đổi 27/11/2026:** B0 không còn nhập dự toán dự thầu (spec 003), nên giao diện Rev **bỏ lựa chọn "Lấy từ dự toán dự thầu"** (mặc định tạo trống) và bỏ cột Dự toán dự thầu / Chênh lệch. API và TC1 cũ vẫn còn nhưng giao diện không dùng.

## 1. Phạm vi
**Trong:** lập Rev01, lấy ý kiến các phòng, duyệt PM/SM, duyệt Tổng GĐ, khoá, lịch sử duyệt, so với dự toán dự thầu, xuất Excel.

**Ngoài:** Rev02 và các Rev sau (B5, đợt sau: code vượt hoặc VO từ chủ đầu tư). Mô hình dữ liệu đã chừa chỗ cho nhiều Rev.

## 2. Rev và dòng ngân sách
- Rev có số (01, 02…), trạng thái, người lập, thời điểm, tổng tiền, lãi dự kiến. Mỗi dự án chỉ có **một Rev chưa duyệt** tại một thời điểm; Rev duyệt gần nhất là Rev hiệu lực (baseline).
- Dòng ngân sách là (code của dự án, số tiền ≥ 0, ghi chú).
- **Mức lập tuỳ từng nhánh:** nhánh được lập đến cấp nào thì cấp đó là **lá**. Chỉ nhập số tiền ở lá; nút cha luôn bằng tổng lá con, tính khi hiển thị. Không cho một nút vừa có số vừa có con có số. Mức tối thiểu là mọi code cấp 1 đang dùng có một lá nằm dưới (số tiền có thể 0).
- Code ngừng dùng không nhận số tiền mới.
- **Khởi tạo Rev01** bằng một trong ba cách: lấy từ dự toán dự thầu theo code (sao chép số), nhập từ Excel mẫu ngân sách vận hành (cột chờ file mẫu, Q4, quy trình như 002 mục 6), hoặc tạo trống.
- Màn hình hiện song song cột **Dự toán dự thầu**, cột **Rev** và **chênh lệch**, để thấy QS đã đổi bao nhiêu so với lúc dự thầu.

## 3. Lãi dự kiến
Lãi = giá trị hợp đồng (chưa VAT) − tổng Rev; % = lãi / giá trị hợp đồng. Hiển thị theo quyền (000 mục 7). Người chỉ có quyền ở một vài code chỉ thấy ngân sách của các code đó.
Lãi âm không chặn gửi, nhưng hiện cảnh báo đỏ ở mọi bước, và các nút duyệt đổi thành "Duyệt dù lãi âm" kèm ô lý do bắt buộc.

## 4. Luồng và trạng thái
```
Nháp ──QS gửi lấy ý kiến──▶ Lấy ý kiến phòng ──mọi phòng đồng ý──▶ Chờ PM/SM ──duyệt──▶ Chờ Tổng GĐ ──duyệt──▶ Đã duyệt (khoá)
   ▲                              │ yêu cầu sửa            │ từ chối                  │ từ chối
   └──────────────────────────────┴────────────────────────┴──────────────────────────┘
```
- **Lấy ý kiến phòng:** với mỗi phòng có code số tiền > 0 trong Rev, phải có ít nhất một TP của phòng đó chọn "Đồng ý" hoặc "Yêu cầu sửa" (kèm ý kiến). Phòng thấy và xác nhận **phần code của phòng mình** (Q5 là điều em chọn mặc định; sửa nếu khác).
- **Yêu cầu sửa, từ chối ở bất kỳ bước nào:** Rev về `Nháp`, lý do bắt buộc ≥ 10 ký tự, QS xử lý. **Mọi xác nhận và duyệt trước đó mất hiệu lực** và phải làm lại từ đầu, vì người duyệt phải duyệt đúng bản cuối. Lịch sử vẫn giữ các xác nhận cũ, đánh dấu "ở bản trước".
- Rev đã gửi thì QS **không sửa được** cho tới khi bị trả về `Nháp`.
- Gửi lấy ý kiến bị chặn khi tổng Rev bằng 0.
- **Khi Tổng GĐ duyệt:** Rev thành **Đã duyệt**, khoá vĩnh viễn (R4), trở thành baseline; dự án chuyển `LAP_KE_HOACH`.

## 5. Lịch sử duyệt
Bảng gắn với từng phiên bản Rev lúc đó: bước, người, quyết định, ý kiến, thời điểm. Ai có quyền xem Rev thì thấy lịch sử, kể cả ý kiến từ chối.

## 6. Xuất Excel
Xuất Rev theo mẫu ngân sách vận hành (cột chờ file mẫu). Xuất kiểm quyền như xem (R12, TC-G3). Tệp xuất ghi dòng "Xuất bởi, lúc …" ở cuối để biết nguồn gốc.

## 7. Tiêu chí chấp nhận
- **TC1** "Lấy từ dự toán dự thầu" sao chép đúng số theo code; sửa dự toán sau đó không làm đổi Rev đang nháp (có cảnh báo ở 003 TC11).
- **TC2** Nhập số ở một nút vừa là cha vừa có con có số bị từ chối; nút cha hiển thị đúng tổng lá con; ba lá chia không đều vẫn cộng khớp tuyệt đối (TC-G6).
- **TC3** Số tiền âm bị từ chối; số tiền ở code ngừng dùng bị từ chối.
- **TC4** Mỗi dự án chỉ tạo được một Rev chưa duyệt; tạo Rev thứ hai khi còn Rev chưa duyệt bị từ chối.
- **TC5** Lãi: hợp đồng 10.000.000.000, Rev 9.200.000.000 cho 800.000.000 và 8,00%; Rev 10.300.000.000 cho −300.000.000 và −3,00% kèm cảnh báo đỏ và nút "Duyệt dù lãi âm" bắt nhập lý do.
- **TC6** Gửi lấy ý kiến khi tổng Rev bằng 0 bị chặn; sau khi gửi QS không sửa được dòng nào.
- **TC7** Rev có tiền ở code của P.VT và P.CCM: cần ít nhất một TP của P.VT và một TP của P.CCM xác nhận; một phòng chưa xác nhận thì không sang bước PM/SM. Phòng không có code có số tiền > 0 không bắt buộc.
- **TC8** TP của P.VT xác nhận được phần của mình nhưng không xác nhận hay thấy số của P.HSSE (kế thừa TC-G3).
- **TC9** Một phòng chọn "Yêu cầu sửa": Rev về `Nháp`, ý kiến lưu trong lịch sử, mọi xác nhận trước mất hiệu lực và đánh dấu "ở bản trước".
- **TC10** PM/SM duyệt xong, TGD từ chối không lý do (hoặc dưới 10 ký tự) bị từ chối; có lý do thì Rev về `Nháp` và PM/SM phải duyệt lại.
- **TC11** Thứ tự cứng: TGD không duyệt được khi PM/SM chưa duyệt; PM/SM không duyệt được khi còn phòng chưa xác nhận (kể cả gọi API trực tiếp).
- **TC12** TGD duyệt: Rev thành Đã duyệt, mọi sửa hoặc xoá bị từ chối (kể cả QT), dự án chuyển `LAP_KE_HOACH`, nhật ký ghi người duyệt và thời điểm.
- **TC13** Người không có quyền xem lãi không thấy lãi, giá trị hợp đồng hay tổng Rev trong giao diện và trong API (kế thừa TC-G3).
- **TC14** Xuất Excel chỉ chứa dữ liệu người xuất được xem; có dòng ghi người xuất và thời điểm.
- **TC15** Hai QS cùng sửa một dòng: người lưu sau nhận thông báo xung đột (kế thừa TC-G12).

## 8. Hướng dẫn cần viết
QS: lập Rev01, cách đọc cột chênh lệch với dự toán, xử lý ý kiến trả về. Trưởng phòng: xác nhận phần code của phòng. PM/SM và Tổng GĐ: duyệt, từ chối, lãi âm. Kỹ thuật: cách mở rộng sang Rev02.

## 9. Câu hỏi còn mở riêng của tính năng
Q4 (file mẫu), Q5 (ai xác nhận từng phòng), Q7 (VAT) ở 000 mục 14.
