# 011 – B7: đóng dự án và quyết toán

- Ngày lập: 27/11/2026 · Trạng thái: **lão đại yêu cầu làm đầy đủ ngày 27/11/2026** (duyệt gộp spec, plan, tasks) · Phụ thuộc: 006, 007, 008, 010
- Mục tiêu: kết thúc dự án có kiểm soát: chốt số liệu cuối, ghi **quyết toán** với chủ đầu tư, tính **lãi/lỗ thực tế so với kế hoạch**, ghi **bài học**, rồi PM/SM và Tổng GĐ duyệt thì dự án sang `DONG` và khoá.

## 1. Phạm vi
**Trong:** hồ sơ quyết toán (một hồ sơ mỗi dự án), kiểm điều kiện đóng, luồng duyệt 2 cấp, báo cáo lãi/lỗ cuối, đóng dự án, khoá ghi, xuất Excel.
**Ngoài:** quyết toán từng thầu phụ, thu tiền và công nợ, mở lại dự án đã đóng (không có đường lùi, 000 mục 8), EVM.

## 2. Điều kiện đóng (kiểm khi gửi duyệt và khi duyệt cuối)
1. Dự án đang `THUC_HIEN`.
2. Không còn **phiếu đổi ngân sách** nào chưa `Đã duyệt` (B5).
3. Không còn **phiên bản KH chi tiết** `Nháp` hoặc `Chờ PM/SM` (B6).
4. Không còn **NCR** ở trạng thái `Mở` hoặc `Đã giải trình` (007).
5. **Mọi kỳ có dòng chi phí đều đã chốt**; có ít nhất một kỳ đã chốt.
Thiếu điều kiện nào thì chặn và liệt kê từng điều kiện còn thiếu kèm cách xử lý.

## 3. Hồ sơ quyết toán
- Người nhập: **giá trị quyết toán với chủ đầu tư** (VND, ≥ 0), **bài học kinh nghiệm** (≥ 20 ký tự), ghi chú, ngày quyết toán.
- Hệ thống **tự lấy** (chụp lúc gửi duyệt, bất biến sau đó): giá trị hợp đồng hiệu lực (có VO), tổng ngân sách và số của Rev hiệu lực, **chi phí thực tế tổng** (AC theo nguồn tính của 006), số kỳ đã chốt, số NCR đã đóng; theo từng code cấp 1: ngân sách, thực tế, chênh.
- **Lãi kế hoạch** = hợp đồng hiệu lực − ngân sách Rev; **lãi thực tế** = giá trị quyết toán − chi phí thực tế (% trên giá trị quyết toán); **chênh** = lãi thực tế − lãi kế hoạch. Chỉ `profit.view` thấy các số tiền này.

## 4. Luồng
`Nháp → Chờ PM/SM → Chờ Tổng GĐ → Đã duyệt (dự án DONG)`. Từ chối về `Nháp` (lý do ≥ 10 ký tự, `cycle` tăng). Lãi thực tế âm: không chặn nhưng duyệt phải có lý do ≥ 10 ký tự. Lập, sửa, gửi: QS hoặc KT (`b7.draft`); duyệt: PM/SM (`b7.approve_pm`), Tổng GĐ (`b7.approve_final`).

## 5. Khi dự án đóng
Trạng thái `DONG` ("Đã đóng"), không lùi. Mọi thao tác ghi của B2 đến B6 bị chặn vì dự án không còn `THUC_HIEN`; nhật ký, xem báo cáo, xuất Excel vẫn dùng được. Hồ sơ quyết toán khoá vĩnh viễn.

## 6. Tiêu chí chấp nhận
- **TC1** Chỉ QS hoặc KT lập hồ sơ, chỉ khi dự án `THUC_HIEN`; mỗi dự án một hồ sơ (tạo lần hai bị từ chối).
- **TC2** Gửi duyệt khi còn điều kiện thiếu (phiếu B5, phiên bản B6, NCR, kỳ có dòng chưa chốt) bị chặn và liệt kê từng điều kiện.
- **TC3** Giá trị quyết toán âm hoặc bài học (nếu nhập) dưới 20 ký tự bị từ chối; gửi duyệt khi giá trị quyết toán bằng 0 hoặc chưa có bài học bị chặn.
- **TC4** Số tự lấy đúng (hợp đồng kể cả VO sau B5, Rev hiệu lực, chi phí thực tế); lãi kế hoạch, lãi thực tế, % đúng công thức; chụp lúc gửi và không đổi sau đó.
- **TC5** Thứ tự cứng PM/SM → Tổng GĐ; từ chối thiếu lý do bị từ chối; có lý do thì về `Nháp`, `cycle` tăng.
- **TC6** Lãi thực tế âm: duyệt thiếu lý do bị từ chối.
- **TC7** Tổng GĐ duyệt: hồ sơ `Đã duyệt`, dự án `DONG` (nhật ký ghi chuyển trạng thái), hồ sơ không sửa được kể cả QT.
- **TC8** Sau khi `DONG`: nhập chi phí, chốt kỳ, tạo phiếu B5, tạo phiên bản B6 đều bị từ chối.
- **TC9** Người không có `profit.view` không thấy giá trị quyết toán, lãi, hợp đồng (kể cả trong API); báo cáo theo từng code theo `reports.view` và phạm vi phòng.
- **TC10** Điều kiện kiểm lại lúc duyệt cuối: nếu giữa chừng mở NCR hoặc phiếu B5 mới thì duyệt cuối bị chặn.
- **TC11** Xuất Excel có dòng "Xuất bởi, lúc" và chỉ chứa số người xuất được xem.
- **TC12** Nhật ký ghi tạo, sửa, gửi, duyệt, từ chối, đóng dự án; quyền sai nhận 403.

## 7. Hướng dẫn cần viết
`docs/huong-dan/13-b7-quyet-toan.md`: việc phải xong trước khi đóng, lập hồ sơ, đọc lãi thực tế so với kế hoạch, duyệt.

## 8. Câu hỏi còn mở riêng
Có cho quản trị mở lại dự án đã đóng không (hiện không)? Có cần đính kèm biên bản quyết toán của chủ đầu tư không (hiện chỉ ghi số tiền và ghi chú)?
