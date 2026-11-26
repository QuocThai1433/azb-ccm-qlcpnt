# 004 – Kế hoạch triển khai: B1 ngân sách Rev

Căn cứ `spec.md` (đã duyệt). Quy trình rút gọn như `003/plan.md` (lão đại yêu cầu làm hết các tính năng còn lại).

## Thiết kế
- **Bảng** (migration `0008`): `revs` (chỉ mục từng phần: **một Rev chưa duyệt** mỗi dự án; `cycle` tăng mỗi lần về Nháp), `rev_lines` (duy nhất theo (Rev, nút)), `rev_approvals` (lịch sử chỉ thêm, gắn `cycle` để đánh dấu "ở bản trước").
- **Lá và cộng dồn:** số tiền chỉ nhập ở nút lá; nhập ở nút con thì dòng 0 giữ chỗ của nút cha tự bỏ; nhập ở cha khi con đã có dòng bị từ chối. Tổng cha tính bằng `rollup()` của 002. Khi tạo và khi gửi, mỗi code cấp 1 đang dùng có ít nhất một dòng (0 đồng).
- **Luồng:** `NHAP → LAY_Y_KIEN → CHO_PM → CHO_TGD → DA_DUYET`; mọi từ chối đưa về `NHAP` và tăng `cycle`. Thứ tự cứng kiểm ở máy chủ. Duyệt cuối gọi `projects.transition` sang `LAP_KE_HOACH`; Rev đã duyệt không có đường sửa nào (kể cả QT).
- **Phòng cần xác nhận (Q5):** phòng hiệu lực của các dòng có tiền > 0; cần ít nhất một **TP** của phòng đó (đúng phòng của người xác nhận) chọn Đồng ý; Yêu cầu sửa cần ý kiến ≥ 10 ký tự.
- **Lãi âm:** không chặn; duyệt PM/SM hoặc Tổng GĐ bắt buộc `loss_reason` ≥ 10 ký tự.
- **Quyền xem:** `reports.view`; người có phạm vi theo phòng chỉ nhận các nút của phòng mình, không có `total`, `profit`; chỉ `profit.view` nhận tổng, hợp đồng, lãi; cột dự toán dự thầu chỉ cho `contract_value.view`.
- **Xuất Excel** dùng đúng bộ lọc của `view()`, có dòng "Xuất bởi, lúc". **Nhập Excel** (`Mã chi phí, Số tiền, Ghi chú`) qua `imports_common`. **Việc chờ tôi:** Rev bị trả về, phòng cần xác nhận, chờ PM/SM, chờ Tổng GĐ.

## Giả định
Cột Excel tạm (Q4); chỉ TP (không phải NV) xác nhận (theo bảng quyền 000); QT không xem Rev (không có trong `reports.view`).
