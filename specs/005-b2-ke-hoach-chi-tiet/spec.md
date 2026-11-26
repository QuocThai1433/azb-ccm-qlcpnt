# 005 – B2: Kế hoạch chi tiết

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Phụ thuộc: 004
- Mục tiêu: chia ngân sách của Rev đang hiệu lực **theo từng code lá × từng tuần** để biết trước mỗi tuần, mỗi kỳ được tiêu bao nhiêu; kèm kế hoạch cung ứng. Đây là "kế hoạch" để B4 so sánh với "thực tế".

## 1. Phạm vi
**Trong:** KH chi tiết phiên bản v1, lưới phân bổ lá × tuần, công cụ phân bổ, nhập và dán từ Excel, kế hoạch cung ứng, duyệt PM/SM, xem theo tuần/kỳ/tháng, xuất Excel.

**Ngoài:** dòng tiền có độ trễ thanh toán (đợt 1 coi kế hoạch chi tiền chính là phân bổ ngân sách theo tuần). Sửa phiên bản đã duyệt thuộc spec 008.

## 2. Lịch
- **Tuần** từ thứ Hai đến Chủ nhật. **Kỳ** là 2 tuần liền nhau, kỳ 1 bắt đầu từ ngày bắt đầu kỳ 1 của dự án (002).
- Lịch kế hoạch chạy từ tuần chứa ngày khởi công đến tuần chứa ngày hoàn thành dự kiến; mở rộng thêm được bằng nút "Thêm tuần" (tối đa 10 tuần một lần, để không tạo lịch vô hạn).
- Xem gộp theo kỳ (2 tuần) hoặc theo tháng. Một tuần tính vào tháng chứa ngày thứ Hai của tuần đó.

## 3. Ô kế hoạch
- Mỗi ô là (code lá của Rev hiệu lực, tuần) → số tiền VND ≥ 0.
- **Quy tắc phân bổ đủ:** gửi duyệt chỉ được khi **mọi lá có tổng các tuần bằng đúng ngân sách lá** trong Rev (lệch 0 đồng). Lưu nháp thiếu thoải mái, giao diện luôn hiện "Chưa phân bổ" cho từng lá và tổng. Lý do: PV luỹ kế của kỳ cuối phải bằng BAC thì mới so sánh đúng ở B4.
- **Công cụ:**
  - Chia đều giữa hai tuần chọn (phần dư đồng dồn vào tuần cuối).
  - Chia theo phần trăm nhập tay (tổng phải 100%).
  - Sao chép hàng từ lá khác.
  - Dán nhiều ô từ Excel (dán một khối vào lưới, có xem trước và báo lỗi từng ô).
  - Nhập từ tệp Excel (cột chờ file mẫu, Q4; quy trình như 002 mục 6).
- Người lập nhìn thấy cùng lúc ngân sách lá, đã phân bổ, chưa phân bổ, và nhãn đỏ cho lá đang lệch.

## 4. Kế hoạch cung ứng
- Dòng: loại (Thầu phụ, Cơ giới, Thiết bị, Vật tư), code (lá hoặc cấp 3–4 thuộc code đó), mô tả, đơn vị, số lượng, tuần cần, bên cung cấp (văn bản tự do), ghi chú.
- Không có ràng buộc tiền ở đây và **không chặn duyệt**; nhưng khi gửi duyệt, hệ thống hiện cảnh báo "Chưa có dòng cung ứng cho code …" với các code có ngân sách > 0 thuộc 20, 30, 50, 60.
- Phòng thấy các dòng của code mình, phục vụ việc lập kế hoạch mua sắm của phòng.

## 5. Phiên bản và duyệt
- KH chi tiết có phiên bản v1 (spec này), v2… (do 008 tạo). Trạng thái: `Nháp` → `Chờ PM/SM` → `Đã duyệt` hoặc `Từ chối` (lý do ≥ 10 ký tự, về `Nháp`).
- Căn cứ vào **Rev hiệu lực**; phiên bản lưu số Rev nó dựa trên.
- QS, CHT, PM/SM lập; PM/SM duyệt. **Không để một người vừa lập vừa duyệt:** nếu PM/SM là người lập thì PM/SM khác hoặc Tổng GĐ duyệt thay.
- **Khi PM/SM duyệt v1:** phiên bản thành Đã duyệt và khoá (R5); dự án chuyển `THUC_HIEN`, mở B3.

## 6. Tiêu chí chấp nhận
- **TC1** Chỉ lập được KH chi tiết khi dự án ở `LAP_KE_HOACH` và Rev01 đã duyệt; nếu không bị từ chối với thông báo nêu lý do.
- **TC2** Lịch tuần bắt đầu thứ Hai; kỳ gồm đúng 2 tuần; tuần bắt đầu thứ Hai 30/11/2026 (đến Chủ nhật 06/12/2026) tính vào tháng 11 dù 6 ngày của tuần thuộc tháng 12 (kiểm quy tắc gộp tháng).
- **TC3** Chia đều 100.000.000 qua 3 tuần cho 33.333.333, 33.333.333, 33.333.334 (dư dồn tuần cuối); tổng luôn đúng bằng số gốc.
- **TC4** Chia theo phần trăm không đủ 100% bị từ chối; đủ 100% thì tổng ô bằng đúng số gốc không lệch đồng nào.
- **TC5** Gửi duyệt khi một lá còn lệch dù 1 đồng bị chặn và liệt kê đúng các lá lệch kèm số chênh; lưu nháp khi lệch vẫn được.
- **TC6** Số tiền âm bị từ chối; ô ngoài lịch bị từ chối.
- **TC7** Dán khối 5×4 ô từ Excel có 1 ô chữ: không ghi ô nào, báo đúng ô lỗi; sửa xong thì ghi đủ.
- **TC8** Đổi giữa xem tuần, kỳ, tháng cho cùng tổng; tổng theo tháng bằng tổng theo tuần (kế thừa TC-G6).
- **TC9** Kế hoạch cung ứng thiếu cho code 30 có ngân sách > 0: gửi duyệt hiện cảnh báo nhưng vẫn gửi được.
- **TC10** TP/NV của P.VT chỉ thấy lưới và dòng cung ứng của code thuộc P.VT (kế thừa TC-G3).
- **TC11** PM/SM duyệt: phiên bản thành Đã duyệt, khoá (mọi sửa bị từ chối kể cả QT), dự án chuyển `THUC_HIEN`, nhật ký ghi người duyệt.
- **TC12** Một PM/SM không duyệt được phiên bản do chính mình gửi; PM/SM khác hoặc Tổng GĐ duyệt thay được.
- **TC13** Từ chối không lý do (hoặc dưới 10 ký tự) bị từ chối; có lý do thì về `Nháp` và nhật ký có lý do.
- **TC14** Hai người cùng sửa một ô: người lưu sau nhận thông báo xung đột (kế thừa TC-G12).

## 7. Hướng dẫn cần viết
CHT và QS: cách lập lưới theo tuần, công cụ chia, dán từ Excel, đọc nhãn chưa phân bổ. Phòng: đọc kế hoạch cung ứng của mình. PM/SM: duyệt. Kỹ thuật: cách tính tuần/kỳ/tháng.

## 8. Câu hỏi còn mở riêng của tính năng
Q4 (file mẫu) ở 000 mục 14. Em đã chọn theo lão đại: nhập theo tuần, chốt 2 tuần, PM/SM duyệt.
