# 007 – B4: So sánh, đánh giá

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Phụ thuộc: 006
- Mục tiêu: sau mỗi kỳ, biết **code nào đang lệch kế hoạch**, **dự trù cuối công trình có vượt ngân sách không**, ai phải giải trình, và nên đi nhánh ⑤ (đổi ngân sách) hay ⑥ (chỉnh kế hoạch chi tiết).

## 1. Phạm vi
**Trong:** báo cáo kỳ (lưu khi chốt, không đổi), báo cáo tạm tính cho kỳ đang mở, dự trù, mức cảnh báo, đề xuất nhánh ⑤/⑥, cờ VO chờ xử lý, NCR (tự mở, giải trình, duyệt đóng), bảng điều khiển, xem dòng cấu thành, xuất Excel.

**Ngoài:** EVM (giá trị đạt được EV, CPI, SPI) vì cần khối lượng thực hiện so với khối lượng ngân sách; Rev02 (B5, đợt sau). Với mức ⑤ hiện nút "Cập nhật ngân sách (sắp có)".

## 2. Đại lượng
Tại một code X, tính đến hết kỳ k. Tất cả bằng VND nguyên, tính chính xác, không làm tròn giữa chừng.

| Ký hiệu | Tên | Cách tính |
|---|---|---|
| BAC | Ngân sách | Số tiền của X trong Rev hiệu lực (004) |
| PV | Kế hoạch luỹ kế | Tổng ô kế hoạch của X từ tuần đầu đến hết kỳ k, theo KH chi tiết hiệu lực (005, 008) |
| AC | Thực tế luỹ kế | Tổng dòng **được tính** (006 mục 4) của X có ngày ≤ hết kỳ k; tách riêng phần "chưa kiểm tra" |
| CV | Chênh lệch luỹ kế | AC − PV (dương = đã chi nhiều hơn kế hoạch) |
| CV% | Tỷ lệ lệch | CV / PV khi PV > 0 |
| FC | Dự trù cuối | AC + (BAC − PV), tức BAC + CV |
| OV% | Mức vượt dự trù | (FC − BAC) / BAC = CV / BAC khi BAC > 0 |

Nút cha cộng từ nút con (TC-G6). Đợt 1 mức cảnh báo và NCR tính ở **code cấp 1**; các cấp dưới hiển thị các đại lượng và mức để xem, không tự mở NCR (Q16, 000 mục 14).

**Giả định của FC (ghi ở chân mọi báo cáo):** phần còn lại làm đúng kế hoạch còn lại và khoản chênh đang có không tự bù. Nếu chi ít chỉ vì công việc chậm thì FC thấp hơn thực tế sẽ xảy ra. EVM ở đợt sau xử lý được điều này.

## 3. Mức cảnh báo và đề xuất nhánh
Ngưỡng ⑤ và ngưỡng ⑥ lấy từ dự án (mặc định mỗi cái 5,00%, 002). So sánh dùng số chính xác, **không dùng số đã làm tròn để hiển thị**, và dùng "lớn hơn" chặt.

| Mức | Điều kiện | Đề xuất |
|---|---|---|
| **VƯỢT** | OV% > ngưỡng ⑤, **hoặc** BAC = 0 mà AC > 0, **hoặc** code có cờ "VO chờ xử lý" | ⑤: cập nhật ngân sách (B5, sắp có) |
| **CHÚ Ý** | Không VƯỢT, và (OV% > 0 **hoặc** \|CV%\| > ngưỡng ⑥) | ⑥: chỉnh kế hoạch chi tiết (nút mở spec 008) |
| **ỔN** | Còn lại | Sang kỳ tiếp |

- PV = 0 và AC > 0: hiển thị "vượt kế hoạch", không chia cho 0, mức tối thiểu CHÚ Ý. PV = 0 và AC = 0: CV% bằng 0.
- Màu và chữ luôn đi cùng nhau (ổn xanh lá, chú ý vàng, vượt đỏ) và có biểu tượng, không chỉ dựa vào màu (000 mục 10).
- **Cờ "VO chờ xử lý":** QS bật hoặc tắt trên code cấp 1 kèm ghi chú, có nhật ký. Khi bật, mức là VƯỢT từ lần chốt kế tiếp. Đây là lối vào nhánh ⑤ cho phát sinh từ chủ đầu tư trước khi có B5.

## 4. Báo cáo kỳ
- **Sinh khi chốt kỳ** (006 mục 10) và **lưu bất biến**: mỗi code (mọi cấp) có BAC, PV kỳ, PV luỹ kế, AC kỳ, AC luỹ kế (tách chưa kiểm tra), CV, CV%, FC, OV%, mức, ngưỡng áp dụng, số phiên bản Rev và KH chi tiết đã dùng. Mở lại báo cáo kỳ cũ luôn cho đúng số lúc chốt dù về sau có bút toán điều chỉnh hay KH chi tiết v2.
- **Báo cáo tạm tính** của kỳ đang mở: tính từ dữ liệu hiện tại, luôn có nhãn **"Tạm tính, chưa chốt"**, không lưu thành báo cáo kỳ.
- **Xem dòng cấu thành:** bấm vào số PV hay AC mở danh sách ô kế hoạch hoặc dòng thực tế tạo ra số đó; tổng khớp. Chỉ thấy trong phạm vi quyền.
- **Xuất Excel** khớp số trên màn hình, kiểm quyền (R12), có dòng "Xuất bởi, lúc …".

## 5. Bảng điều khiển
- **Trang chủ dự án:** thẻ đếm số code ỔN, CHÚ Ý, VƯỢT; tổng BAC, PV, AC, FC (theo quyền xem); đường PV luỹ kế và AC luỹ kế theo kỳ; cột chênh lệch theo code cấp 1; bảng code với mức; danh sách NCR đang mở. Vẽ bằng SVG hoặc canvas tự viết, không thư viện ngoài (000 mục 11), đọc được ở 375px.
- **Trang chủ toàn hệ thống** (QS, PM/SM, TGD): gom cảnh báo và NCR của mọi dự án người đó có quyền (Q14).

## 6. NCR (phiếu báo cáo không phù hợp)
- **Tự mở khi chốt kỳ**, cho mỗi code cấp 1 ở mức VƯỢT chưa có NCR đang mở. Số NCR `NCR-<mã dự án>-<số tự tăng 3 chữ số>`.
- Đã có NCR mở cho code đó: không mở thêm, ghi thêm dòng "kỳ k vẫn VƯỢT, OV% = …" vào NCR.
- **Nội dung:** mã, code, kỳ phát hiện, BAC, AC, FC, OV%, nguyên nhân, hành động khắc phục, hạn giải trình (ngày mở + số ngày hạn của dự án, mặc định 7), phòng phụ trách (từ phòng của code), kết luận, lịch sử.
- **Trạng thái:** `Mở` → `Đã giải trình` → `Đóng`; PM/SM có thể `Trả lại` về `Mở` (lý do ≥ 10 ký tự).
- **Giải trình:** TP/NV của phòng phụ trách nhập nguyên nhân (≥ 20 ký tự) và hành động khắc phục (≥ 20 ký tự), đính kèm tệp được; xong thì `Đã giải trình`.
- **Đóng:** chỉ PM/SM, chỉ khi đã giải trình, bắt buộc chọn **kết luận**: *Đã khắc phục*, *Chấp nhận vượt* hoặc *Sẽ cập nhật ngân sách (B5)*. Kết luận cuối để B5 đợt sau lấy làm đầu vào.
- **Quá hạn:** NCR quá hạn giải trình hiện nhãn đỏ "Quá hạn N ngày" ở trang NCR và "Việc chờ tôi" (001 mục 7). Đợt 1 không gửi email.
- NCR đã đóng nhưng code vẫn VƯỢT ở kỳ chốt sau → mở **NCR mới** tham chiếu NCR cũ.
- NCR **không** tự thay đổi Rev hay KH chi tiết.

## 7. Phân quyền
Theo 000 mục 7. Phòng chỉ thấy báo cáo, dòng cấu thành và NCR của code mình; P.CCM thấy tất cả; giá trị hợp đồng và lãi chỉ hiện cho vai trò được xem, kể cả trong bản xuất.

## 8. Tiêu chí chấp nhận
Ví dụ chung: BAC = 1.000.000.000, PV = 400.000.000, ngưỡng ⑤ = ngưỡng ⑥ = 5%.
- **TC1** AC 395.000.000 → CV −5.000.000 (−1,25%), FC 995.000.000, OV% −0,50% → **ỔN**.
- **TC2** AC 410.000.000 → CV 10.000.000 (2,50%), FC 1.010.000.000, OV% 1,00% → **CHÚ Ý**.
- **TC3** AC 430.000.000 → CV 30.000.000 (7,50%), FC 1.030.000.000, OV% 3,00% → **CHÚ Ý**, đề xuất ⑥ và nút mở 008.
- **TC4** AC 460.000.000 → CV 60.000.000 (15,00%), FC 1.060.000.000, OV% 6,00% → **VƯỢT**, đề xuất ⑤.
- **TC5** AC 300.000.000 → CV −100.000.000 (−25,00%), FC 900.000.000, OV% −10,00% → **CHÚ Ý** (lệch tiến độ, ⑥).
- **TC6** Biên: AC 450.000.000 cho OV% đúng 5,00% → **CHÚ Ý** (không VƯỢT vì phải lớn hơn chặt); AC 450.000.001 → **VƯỢT**; so sánh dùng số chính xác chứ không dùng số làm tròn hiển thị.
- **TC7** PV = 0 và AC > 0 hiện "vượt kế hoạch", không lỗi chia cho 0, mức tối thiểu CHÚ Ý; BAC = 0 và AC > 0 → VƯỢT.
- **TC8** Đổi ngưỡng ⑤ lên 10%: kỳ chưa chốt dùng ngưỡng mới, báo cáo kỳ đã chốt giữ ngưỡng cũ (kế thừa 002 TC12).
- **TC9** Bật cờ "VO chờ xử lý" cho code có OV% nhỏ → mức VƯỢT ở lần chốt kế tiếp; nhật ký ghi người bật và ghi chú.
- **TC10** Sau khi chốt kỳ, thêm bút toán điều chỉnh ở kỳ sau và tạo KH chi tiết v2: mở lại báo cáo kỳ cũ cho đúng số đã chốt, kèm số phiên bản Rev và KH chi tiết đã dùng.
- **TC11** Báo cáo kỳ đang mở có nhãn "Tạm tính, chưa chốt", đổi theo dữ liệu và không được lưu thành báo cáo kỳ.
- **TC12** Dòng "chưa kiểm tra" nằm trong AC và hiện ở cột riêng; dòng "đối chiếu" không nằm trong AC (kế thừa 006 TC7).
- **TC13** Tổng cha bằng tổng con ở mọi cột (TC-G6); cấp 2 trở xuống có mức hiển thị nhưng không mở NCR.
- **TC14** Chốt kỳ mở NCR cho mỗi code cấp 1 VƯỢT chưa có NCR mở với số đúng định dạng và tăng dần; code đã có NCR mở không mở thêm mà ghi thêm dòng kỳ mới.
- **TC15** Giải trình bởi TP/NV của phòng phụ trách; nguyên nhân hay hành động dưới 20 ký tự bị từ chối; người phòng khác không giải trình được (TC-G3).
- **TC16** Chỉ PM/SM đóng NCR; không đóng khi chưa giải trình; đóng bắt buộc chọn kết luận; trả lại bắt buộc lý do ≥ 10 ký tự và NCR về `Mở`.
- **TC17** NCR quá hạn có nhãn đỏ "Quá hạn N ngày" ở trang NCR và "Việc chờ tôi".
- **TC18** NCR đã đóng, code vẫn VƯỢT ở kỳ chốt sau → mở NCR mới tham chiếu NCR cũ.
- **TC19** Bấm AC hoặc PV của một code xem đúng danh sách dòng cấu thành, tổng khớp con số, trong phạm vi quyền.
- **TC20** Trang chủ dự án: thẻ đếm đúng số code theo mức; biểu đồ dùng đúng số của báo cáo kỳ; không tràn ngang ở 375px.
- **TC21** Xuất Excel báo cáo kỳ khớp số trên màn hình, chỉ chứa code người xuất được xem, có dòng "Xuất bởi, lúc …".
- **TC22** Chân báo cáo luôn ghi giả định của dự trù và việc EVM làm ở đợt sau.
- **TC23** Trang chủ toàn hệ thống chỉ gom dự án và NCR người đó có quyền (kế thừa TC-G3).
- **TC24** Báo cáo của kỳ có 2.000 dòng thực tế và 120 code sinh trong ≤ 10 giây (đề xuất, Q13).

## 9. Hướng dẫn cần viết
QS: đọc báo cáo kỳ, ý nghĩa ỔN/CHÚ Ý/VƯỢT, cờ VO, xuất Excel. Phòng: giải trình NCR. PM/SM: đóng hoặc trả lại NCR. Tổng GĐ: trang chủ tổng hợp. Giải thích công thức bằng ví dụ số như mục 8, không dùng thuật ngữ EVM.

## 10. Câu hỏi còn mở riêng của tính năng
Q8 (dòng chưa kiểm tra), Q9 (ngưỡng ⑥ riêng), Q14 (trang chủ toàn hệ thống), Q16 (cấp code tính ngưỡng) ở 000 mục 14.
