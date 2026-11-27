# 010 – B5: đổi ngân sách (phiếu đổi ngân sách → Rev02, Rev03…)

- Ngày lập: 27/11/2026 · Trạng thái: **lão đại yêu cầu làm đầy đủ ngày 27/11/2026** (duyệt gộp spec, plan, tasks) · Phụ thuộc: 004, 005, 007, 008
- Mục tiêu: khi có **VO từ chủ đầu tư** hoặc một code **vượt ngân sách** cần bù từ code khác hoặc từ lãi, QS lập **phiếu đổi ngân sách**; PM/SM và Tổng GĐ duyệt thì hệ thống sinh **Rev mới** (Rev02, Rev03…) làm baseline mới. Rev cũ giữ nguyên (R4).

## 1. Phạm vi
**Trong:** lập phiếu, dòng thay đổi theo code, tính trước Rev mới và lãi sau đổi, duyệt 2 cấp, sinh Rev mới, cập nhật giá trị hợp đồng khi là VO, tắt cờ "VO chờ xử lý", so sánh hai Rev.
**Ngoài:** nhiều hợp đồng, ngoại tệ, đổi ngân sách khi dự án chưa sang `THUC_HIEN`, nhập phiếu từ Excel.

## 2. Phiếu đổi ngân sách
- Loại **VO** (phát sinh từ chủ đầu tư: giá trị hợp đồng tăng `contract_delta` ≥ 0, ngân sách các code đổi theo dòng) hoặc **VUOT** (code vượt: chuyển ngân sách giữa các code hoặc lấy từ lãi; giá trị hợp đồng không đổi, `contract_delta` phải bằng 0).
- Có số thứ tự trong dự án (PĐ-01, PĐ-02…), tiêu đề, **lý do ≥ 20 ký tự**, ghi chú liên kết (số văn bản chủ đầu tư, số NCR).
- Dòng là (code, **chênh lệch** ±, ghi chú). Chênh lệch khác 0, chỉ trên code lá (quy tắc lá như 004 mục 2). Ngân sách mới của code = ngân sách trong Rev hiệu lực + chênh lệch và **không được âm**.
- Cho phép nhiều phiếu mở cùng lúc; khi duyệt, mỗi phiếu áp lên Rev hiệu lực **tại thời điểm đó** và được kiểm lại.

## 3. Luồng
`Nháp → Chờ PM/SM → Chờ Tổng GĐ → Đã duyệt`. Từ chối ở bước nào cũng về `Nháp`, lý do ≥ 10 ký tự, `cycle` tăng, lịch sử giữ. Phiếu `Nháp` bỏ được (xoá mềm, vào thùng rác); phiếu đã gửi thì QS không sửa được; phiếu đã duyệt khoá vĩnh viễn (kể cả QT). Không có bước lấy ý kiến phòng như B1 (quyết định ghi ở `docs/quyet-dinh.md`; phòng thấy Rev mới sau khi duyệt). Điều kiện chung: dự án ở `THUC_HIEN`.

## 4. Lãi sau đổi
Lãi sau = (giá trị hợp đồng hiệu lực + `contract_delta`) − (tổng Rev hiệu lực + tổng chênh lệch). Hiện kèm lãi trước đổi. Lãi sau âm: không chặn nhưng PM/SM và Tổng GĐ bắt buộc nhập lý do "duyệt dù lãi âm" (≥ 10 ký tự). Chỉ người có `profit.view` thấy tiền hợp đồng và lãi.

## 5. Khi Tổng GĐ duyệt
1. Sinh **Rev(N+1)** `Đã duyệt`, nguồn `change`, lưu giá trị hợp đồng mới và phiếu gốc; Rev cũ không đổi.
2. Rev(N+1) thành Rev hiệu lực: B2 (ngân sách lá), B4 (BAC) và B6 dùng ngay; báo cáo kỳ đã chốt vẫn trỏ Rev cũ (007 TC10).
3. Phiếu VO: tắt cờ "VO chờ xử lý" của code cấp 1 có dòng trong phiếu.
4. KH chi tiết đang hiệu lực có thể không còn khớp ngân sách lá: giao diện nhắc cần chỉnh KH chi tiết (B6); phiên bản B6 mới dựa trên Rev mới và bắt tổng tuần của lá bằng ngân sách lá mới.

## 6. Quyền
Lập, sửa, gửi: QS (`b5.draft`). Duyệt: PM/SM (`b5.approve_pm`), Tổng GĐ (`b5.approve_final`). Xem: `reports.view`; người chỉ có phạm vi phòng chỉ thấy dòng của code phòng mình (TC-G3). Tiền hợp đồng, lãi, tổng chỉ với `profit.view`.

## 7. Tiêu chí chấp nhận
- **TC1** Chỉ QS lập phiếu, chỉ khi dự án `THUC_HIEN`; thiếu tiêu đề hoặc lý do < 20 ký tự bị từ chối; VUOT có `contract_delta` ≠ 0 bị từ chối; `contract_delta` âm bị từ chối.
- **TC2** Dòng: chênh lệch 0, code không có trong dự án, code ngừng dùng (chênh dương) bị từ chối; mỗi code một dòng (nhập lại thì cập nhật); nhập ở nút cha khi nút con đã có số (trong Rev hoặc trong phiếu) bị từ chối.
- **TC3** Gửi duyệt khi không có dòng nào và `contract_delta` = 0 bị chặn; khi có code sẽ âm sau đổi bị chặn kèm danh sách code và số tiền; sau khi gửi QS không sửa được dòng.
- **TC4** Thứ tự cứng PM/SM → Tổng GĐ (kể cả gọi API trực tiếp); người không có quyền nhận 403.
- **TC5** Từ chối thiếu lý do (< 10 ký tự) bị từ chối; có lý do thì phiếu về `Nháp`, `cycle` tăng, lịch sử ghi.
- **TC6** Tổng GĐ duyệt: sinh Rev(N+1) `Đã duyệt` đúng số (ngân sách cũ + chênh lệch); Rev cũ giữ nguyên; sửa Rev cũ vẫn bị từ chối; phiếu khoá.
- **TC7** VO: giá trị hợp đồng hiệu lực tăng đúng `contract_delta`, lãi ở B1 tính theo hợp đồng mới; VUOT: hợp đồng không đổi.
- **TC8** Lãi sau đổi âm: duyệt PM/SM hoặc Tổng GĐ thiếu `loss_reason` bị từ chối.
- **TC9** Sau khi Rev(N+1) hiệu lực: ngân sách lá của B2 và B4 phản ánh Rev mới; báo cáo kỳ đã chốt vẫn mở được với Rev cũ; B6 tạo phiên bản mới dựa trên Rev mới.
- **TC10** Hai phiếu mở cùng lúc: duyệt phiếu 1 xong, phiếu 2 khi duyệt được kiểm lại trên Rev mới (code âm thì bị từ chối kèm lý do).
- **TC11** VO duyệt xong tắt cờ VO của code cấp 1 liên quan.
- **TC12** Người chỉ có phạm vi phòng không thấy dòng phòng khác; người không có `profit.view` không thấy tiền hợp đồng, lãi, tổng (kể cả trong API).
- **TC13** Nhật ký ghi mọi thao tác (tạo, sửa dòng, gửi, duyệt, từ chối, sinh Rev) kèm lý do.
- **TC15** QS bỏ được phiếu Nháp (nhật ký ghi), không bỏ được phiếu đã gửi hoặc đã duyệt.
- **TC14** So sánh Rev: `GET /revs/compare?a=&b=` trả chênh lệch từng code; chỉ với Rev của dự án và theo phạm vi người xem.

## 8. Hướng dẫn cần viết
`docs/huong-dan/12-b5-doi-ngan-sach.md`: QS lập phiếu VO/VUOT, đọc lãi sau đổi; PM/SM và Tổng GĐ duyệt; việc sau đó (chỉnh B6).

## 9. Câu hỏi còn mở riêng
Có cần phòng xác nhận phần của mình ở B5 như B1 không (hiện bỏ qua)? Có cho VO giảm giá trị hợp đồng không (hiện cấm)?
