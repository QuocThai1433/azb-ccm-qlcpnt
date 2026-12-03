# B5: đổi ngân sách (phiếu đổi ngân sách → Rev mới)

Ngày viết: 27/11/2026 · Căn cứ: `specs/010-b5-doi-ngan-sach/spec.md`.

## Khi nào dùng
Dự án đang **Thực hiện** và ngân sách đã duyệt (Rev) không còn đúng nữa:
- **VO**: chủ đầu tư giao thêm việc, giá trị hợp đồng tăng, ngân sách một số code tăng theo.
- **Code vượt**: một code sắp vượt ngân sách, cần chuyển ngân sách từ code khác sang hoặc lấy từ lãi. Hợp đồng không đổi.

Nếu chỉ lệch tiến độ (tổng ngân sách mỗi code vẫn đúng) thì dùng **B6**, không cần B5.

## QS lập phiếu
1. Vào **B5 Đổi ngân sách**, bấm **Lập phiếu mới**. Chọn loại, nhập tiêu đề, **lý do (ít nhất 20 ký tự)**, số văn bản của chủ đầu tư nếu có. Phiếu VO nhập thêm "Giá trị hợp đồng tăng thêm".
2. Mở phiếu, bấm **Thêm dòng**: chọn mã chi phí lá và nhập **chênh lệch** (số dương để tăng, số âm để giảm). Mỗi mã một dòng; ngân sách mới của mã không được âm. Mỗi nhánh chỉ đổi ở nút lá mà Rev đang dùng.
3. Khối **Tác động** (từ 03/12/2026 là một bảng ba hàng: giá trị hợp đồng, tổng Rev, lãi; ba cột Trước, Sau, Chênh) cho thấy ngay hợp đồng và tổng Rev trước và sau đổi, **lãi trước và sau** (kèm % lãi sau). Lãi sau âm thì hiện cảnh báo; vẫn gửi được nhưng người duyệt phải nhập lý do "duyệt dù lãi âm".
4. Bấm **Gửi duyệt**. Hệ thống kiểm lại (có code nào sẽ âm không, dòng nào trùng nhánh) và nói rõ cần sửa gì. Gửi xong QS không sửa được nữa.
5. Phiếu sai hướng thì **Bỏ phiếu** (chỉ khi còn Nháp; vào Thùng rác).

Có thể có nhiều phiếu mở cùng lúc. Khi duyệt, mỗi phiếu được kiểm lại trên Rev hiệu lực **lúc đó**.

## PM/SM và Tổng GĐ duyệt
Thứ tự cứng: **PM/SM → Tổng GĐ**. Mỗi người có hai nút: **Duyệt** (hoặc **Duyệt dù lãi âm**, kèm lý do) và **Từ chối** (lý do ít nhất 10 ký tự). Từ chối ở bước nào cũng đưa phiếu về Nháp để QS sửa; lịch sử duyệt giữ lại, các lần trước ghi "ở bản trước".

## Khi Tổng GĐ duyệt xong
- Hệ thống **sinh Rev mới** (Rev02, Rev03…), dùng ngay làm cơ sở so sánh ở B2, B4. **Rev cũ giữ nguyên**, không sửa được.
- Rev sinh từ B5 **không có bước phòng xác nhận** (chỉ PM/SM và Tổng GĐ duyệt), nên trang B1 không hiện danh sách "Phòng cần xác nhận" cho Rev này (sửa 27/11/2026, trước đó hiện nhầm "Chờ xác nhận").
- Phiếu VO: giá trị hợp đồng của dự án tăng đúng số đã ghi; lãi ở B1 và B7 tính theo hợp đồng mới. Cờ "VO chờ xử lý" của các code liên quan tự tắt.
- Báo cáo kỳ đã chốt vẫn trỏ Rev cũ; báo cáo từ kỳ sau dùng Rev mới.
- **Việc cần làm tiếp:** kế hoạch chi tiết đang dùng chưa khớp ngân sách mới. Vào **B6**, bấm "Điều chỉnh kế hoạch" và chia lại tiền theo tuần cho khớp (từng mã tổng các tuần phải bằng ngân sách mã).

## So sánh Rev
Cuối trang B5 có danh sách các Rev. Bấm **So với Rev trước** để thấy từng mã tăng giảm bao nhiêu. Người chỉ có quyền theo phòng thấy các mã của phòng mình; tiền hợp đồng và lãi chỉ hiện với người có quyền xem lãi.

## Quyền
| Việc | Ai |
|---|---|
| Lập, sửa, gửi, bỏ phiếu | QS |
| Duyệt bước 1 | PM/SM |
| Duyệt cuối | Tổng GĐ |
| Xem | QS, PM/SM, chỉ huy trưởng, TP/NV (phần của phòng), Tổng GĐ |

Quản trị viên làm được mọi việc ở mọi dự án nhưng dự án đã đóng thì không đổi ngân sách nữa.

## Việc chờ tôi
Phiếu bị trả về hiện cho QS; phiếu chờ duyệt hiện cho PM/SM hoặc Tổng GĐ.

## Dành cho lập trình viên
`backend/services/b5.py` (`apply` tính Rev mới, dùng chung cho kiểm lúc gửi, lúc duyệt và lúc sinh Rev), `backend/routes/b5.py`, `backend/models/b5.py`, `frontend/static/js/pages/b5.js`. Bảng: `change_requests`, `change_lines`, `change_approvals`; Rev có thêm `contract_value` và `change_id`. Test: `tests/test_010_b5.py`.
