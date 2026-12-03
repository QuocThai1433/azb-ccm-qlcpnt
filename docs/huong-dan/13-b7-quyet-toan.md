# B7: quyết toán và đóng dự án

Ngày viết: 27/11/2026 · Căn cứ: `specs/011-b7-quyet-toan/spec.md`.

## Việc phải xong trước khi đóng dự án
Trang B7 liệt kê từng việc còn thiếu kèm cách xử lý:
1. Không còn **phiếu đổi ngân sách** chưa duyệt (B5): duyệt, hoặc QS bỏ phiếu nháp.
2. Không còn **phiên bản kế hoạch chi tiết** Nháp hoặc Chờ PM/SM (B2/B6).
3. Không còn **NCR** chưa đóng (phòng giải trình, PM/SM đóng).
4. **Mọi kỳ có dòng chi phí đã được chốt** (QS chốt ở B3) và có ít nhất một kỳ đã chốt.
5. Hồ sơ có **giá trị quyết toán** lớn hơn 0 và **bài học kinh nghiệm** (ít nhất 20 ký tự).

## QS hoặc kế toán lập hồ sơ
1. Vào **B7 Quyết toán**, bấm **Lập hồ sơ quyết toán**. Nhập giá trị quyết toán với chủ đầu tư (VND), ngày quyết toán, bài học kinh nghiệm, ghi chú. Có thể để trống rồi nhập sau bằng **Sửa hồ sơ**.
2. Hệ thống **tự lấy** giá trị hợp đồng hiệu lực (có VO nếu đã làm B5), ngân sách Rev hiệu lực, chi phí thực tế, số kỳ đã chốt, và tính:
   - **Lãi kế hoạch** = hợp đồng − ngân sách Rev.
   - **Lãi thực tế** = giá trị quyết toán − chi phí thực tế (kèm % trên giá trị quyết toán).
   - **Chênh** = lãi thực tế − lãi kế hoạch. Dương nghĩa là làm tốt hơn kế hoạch.
   - Bảng theo từng mã cấp 1: ngân sách, thực tế, còn lại.
   - **Cách nhìn (từ 03/12/2026):** đầu hồ sơ là khối **"Lãi thực tế có đạt kế hoạch không?"**: số lớn là lãi thực tế, câu kết luận nói lãi cao hơn hay thấp hơn kế hoạch bao nhiêu (số này chính là *Chênh* ở trên), và hai thanh so **lãi kế hoạch** với **lãi thực tế** trên cùng một trục. Lãi âm thì số lớn và thanh chuyển đỏ, thanh chạy sang trái của vạch 0 và có khung cảnh báo "Lãi âm". Bốn khoản gốc (giá trị hợp đồng, ngân sách Rev, chi phí thực tế, giá trị quyết toán) là một dải ngay dưới; rê chuột để xem số đầy đủ.
3. Khi đủ điều kiện, bấm **Gửi duyệt**. Số liệu được **chụp lại lúc gửi** và không đổi sau đó, kể cả khi có thêm dữ liệu.

Kế toán thấy giá trị quyết toán mình nhập nhưng không thấy lãi (theo quyền xem lãi).

## PM/SM và Tổng GĐ duyệt
Thứ tự cứng: **PM/SM → Tổng GĐ**. Lãi thực tế âm thì nút đổi thành **Duyệt dù lãi âm** và phải nhập lý do (ít nhất 10 ký tự). **Từ chối** cần lý do ít nhất 10 ký tự, hồ sơ về Nháp để sửa. Lúc Tổng GĐ duyệt cuối, hệ thống **kiểm lại điều kiện đóng**: nếu giữa chừng có NCR hoặc phiếu B5 mới thì chặn và nói rõ.

## Khi dự án đóng
- Trạng thái dự án thành **Đã đóng**, hồ sơ khoá vĩnh viễn (kể cả quản trị viên). **Không có đường mở lại.**
- Mọi nhập liệu bị chặn: chi phí (B3), chốt kỳ, phiếu B5, phiên bản B6.
- Vẫn xem được báo cáo, nhật ký, xuất Excel quyết toán (có dòng "Xuất bởi, lúc").

## Quyền
| Việc | Ai |
|---|---|
| Lập, sửa, gửi hồ sơ | QS, kế toán |
| Duyệt bước 1 | PM/SM |
| Duyệt cuối, đóng dự án | Tổng GĐ |
| Xem | QS, kế toán, PM/SM, chỉ huy trưởng, TP/NV (phần của phòng), Tổng GĐ |

## Dành cho lập trình viên
`backend/services/b7.py` (`blockers` kiểm điều kiện đóng, `numbers` lấy số liệu, `approve_final` gọi `projects.transition` sang `DONG`), `backend/routes/b7.py`, `backend/models/b7.py`, `frontend/static/js/pages/b7.js`. Bảng: `settlements` (cột `snap_*` là số đã chụp), `settlement_approvals`. Test: `tests/test_011_b7.py`.
