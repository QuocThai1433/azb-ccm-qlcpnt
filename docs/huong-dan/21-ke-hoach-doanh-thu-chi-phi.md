# Hướng dẫn 21: Kế hoạch doanh thu chi phí (BCTC)

Ngày lập: 01/12/2026 · Spec 015 · Dành cho: QS, Chủ trì dự án, Chỉ huy trưởng (lập; CHT và Chủ trì dự án gửi duyệt); phòng CCM (đính kèm bản đã ký); các cấp duyệt.

Menu: **Hợp đồng và thanh toán → Kế hoạch doanh thu chi phí** (chọn dự án ở thanh trên cùng trước).

## 1. Lập kế hoạch
Bấm **Tạo kế hoạch**: ngày, gói thầu, **hạng mục**, quy trình duyệt (để trống thì tự chọn nếu gói chỉ có một quy trình). Hệ thống tự đặt số `BCTC-<mã dự án>-NNN`.
Thêm dòng bằng **Thêm dòng** hoặc **Nhập từ Excel** (tải tệp mẫu): STT, loại **DT (doanh thu)** hoặc **CP (chi phí)**, đối tác (tuỳ chọn, chỉ dòng chi phí), nội dung, giá trị.

## 2. Các giá trị tự tính
**Doanh thu** = tổng dòng DT; **chi phí** = tổng dòng CP; **lợi nhuận** = doanh thu − chi phí; **tỉ suất lợi nhuận** = lợi nhuận ÷ doanh thu (âm thì có nhãn "Lỗ"; chưa có doanh thu thì ghi "Chưa có doanh thu").

## 3. Gửi duyệt
CHT hoặc Chủ trì dự án gửi. Cần quy trình, ít nhất một dòng và **ít nhất một dòng doanh thu**. Gửi xong hồ sơ khoá; chỉ sửa hồ sơ do mình lập và chưa gửi; bị trả về thì sửa và gửi lại. Duyệt xong: phòng CCM đính kèm **bản đã ký**.

## 4. Cập nhật
Sau khi duyệt, bấm **Tạo bản cập nhật** để có bản mới (sao chép dòng) rồi sửa và gửi duyệt lại. Bản đã duyệt **mới nhất** có hiệu lực; bản cũ không cộng dồn.

## 5. Đối chiếu với B1 và thanh toán
- Ở đầu trang danh sách: tổng doanh thu, chi phí, lợi nhuận của các bản có hiệu lực, cạnh **giá trị hợp đồng** và **tổng ngân sách Rev** (B1), kèm chênh lệch. Chỉ để tham khảo, không chặn.
- Thanh toán (hướng dẫn 18): giá trị thực hiện không vượt dự trù của đối tác trong kế hoạch ký kết; nếu kế hoạch ký kết không có đối tác đó thì dùng tổng dòng chi phí gắn đối tác ở BCTC.

## Dành cho lập trình viên
- Bảng `profit_plans`, `profit_plan_lines` (migration `0021`); mọi tổng không lưu (`profit_plan.totals`). Hàm nối: `summary`, `approved_partner_budget`, `effective_plans`.
- Quyền dùng chung `khkk.*`; loại hồ sơ duyệt `BCTC`; route `/projects/{id}/profit-plans`.
- Test: `tests/test_015_profit_plan.py`; giao diện `pages/profit-plans.js`, `pages/profit-plan-detail.js`, `ui/profit-plan-form.js`.
