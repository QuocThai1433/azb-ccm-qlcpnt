# Hướng dẫn 15: Hợp đồng và thanh toán, phần nền (đối tác, danh mục, quy trình duyệt)

Ngày lập: 01/12/2026 · Spec 013 · Dành cho: mọi người dùng (xem); quản trị, phòng CCM, QS (sửa đối tác và danh mục); quản trị, phòng CCM (sửa quy trình duyệt).

Đây là **phần nền** của mô-đun hợp đồng thầu phụ và thanh toán. Các hồ sơ chính (kế hoạch ký kết, hợp đồng, thanh toán, quyết toán) làm ở spec 014–018 và sẽ dùng chính các danh sách và quy trình ở đây. Nhóm menu: **Hợp đồng và thanh toán**.

## 1. Đối tác
**Hợp đồng và thanh toán → Đối tác.** Danh sách đội thi công, nhà thầu phụ, nhà cung cấp.
- Thêm: nút **Thêm đối tác**, nhập mã (chữ, số, dấu `. _ -`, không khoảng trắng, tự viết hoa), tên, loại, mã số thuế, địa chỉ.
- Tài khoản ngân hàng: mở **Sửa** đối tác, kéo xuống mục **Tài khoản ngân hàng** rồi **Thêm tài khoản**. Tài khoản đầu tiên tự là **Mặc định**; đổi bằng nút **Đặt mặc định**. Xoá tài khoản mặc định thì tài khoản còn lại lên thay.
- Không dùng nữa: bỏ tích **Đang dùng** (đối tác vẫn hiện ở hồ sơ cũ). **Xoá** chỉ chuyển vào **Thùng rác**, khôi phục được; mã đã xoá có thể dùng lại, nhưng khôi phục bị chặn nếu mã đã có đối tác khác.
- Tìm theo mã, tên, mã số thuế; lọc theo loại.

## 2. Danh mục dùng chung
**Hợp đồng và thanh toán → Danh mục dùng chung.** Chọn loại danh mục ở ô trên cùng: Gói thầu, Lĩnh vực, Loại hợp đồng, Công việc, Loại thanh toán, Chức vụ, Phương thức thanh toán, Thuế, Mã tiền tệ, Giai đoạn. Đã nạp sẵn giá trị mẫu (ví dụ loại thanh toán "04: Thanh toán đơn hàng không có hợp đồng"); sửa, thêm hoặc ngừng dùng cho đúng thực tế AZB.
- **Mã không đổi** sau khi tạo (hồ sơ cũ có thể đang dùng). Thuế nhập theo %, ví dụ `10` hoặc `8,5`.
- Không dùng nữa thì bỏ tích **Đang dùng**, đừng xoá.

## 3. Quy trình duyệt
**Hợp đồng và thanh toán → Quy trình duyệt.** Mỗi quy trình gắn với **một loại hồ sơ** (kế hoạch ký kết, kế hoạch doanh thu chi phí, hợp đồng/phụ lục, thanh toán, quyết toán) và **một gói thầu**, gồm tối đa 10 bước nối tiếp. Mỗi bước có: bộ phận duyệt, cấp bậc duyệt, vai trò duyệt, số ngày xử lý, có được trả hồ sơ không và **trả về đâu** (người lập hoặc một bước đứng trước).
- Hệ thống nạp sẵn 18 quy trình **mẫu** (công trường → phòng CCM → Tổng giám đốc). Đây chỉ là gợi ý: quản trị hoặc phòng CCM sửa theo quy định thật của AZB.
- Người khác chỉ xem (nút **Xem**).
- Sửa quy trình **không ảnh hưởng hồ sơ đang duyệt**: mỗi hồ sơ giữ bản chụp các bước lúc gửi.
- Quy trình đã có hồ sơ dùng thì không đổi loại hồ sơ hoặc gói thầu; còn hồ sơ đang duyệt thì không xoá được (chọn ngừng dùng).

## 4. Hồ sơ cần xử lý
**Hợp đồng và thanh toán → Hồ sơ cần xử lý** (và mục **Việc chờ tôi**). Liệt kê hồ sơ đang chờ chính bạn duyệt.
- Bấm **Xem và duyệt**: xem **đường duyệt** (bước đang chờ có chấm cam), lịch sử xử lý; chọn **Duyệt** hoặc **Trả về** rồi **Gửi quyết định**.
- **Trả về** bắt buộc nhập ý kiến ít nhất 10 ký tự và chỉ khi bước đó cho phép. Nơi trả về do quy trình quy định, người duyệt không chọn. Trả về người lập thì hồ sơ mở khoá để sửa, gửi lại là một lần duyệt mới (lần gửi thứ 2, 3…).
- Ai duyệt được: người **được chọn** cho bước đó khi gửi; nếu không chọn người thì ai có đúng vai trò của bước ở dự án đó. **Người gửi không tự duyệt hồ sơ của mình** (quản trị là ngoại lệ, như mọi chỗ khác trong CCM).
- Nhãn **Quá hạn** tính từ lúc hồ sơ tới bước đó cộng số ngày xử lý của bước.

## 5. Vai trò mới
Quản trị gán theo từng dự án (Người dùng → vai trò): **Giám sát (GS)**, **Thư ký (TK)**, **Chủ trì dự án (CTDA)**. Quyền chi tiết trên từng loại hồ sơ ghi ở spec 014–018.

## Dành cho lập trình viên
- Bảng: `partners`, `partner_accounts`, `catalog_items`, `approval_processes`, `approval_process_steps` (bước thừa tắt bằng `active`, không xoá cứng), `approval_instances`, `approval_instance_steps` (ảnh chụp), `approval_actions` (migration `0016`).
- Hồ sơ mới gọi `services/approval.start(...)` khi gửi duyệt, `is_locked(...)` để khoá sửa, `status_of(...)` để biết trạng thái; duyệt hoặc trả về qua `POST /api/approval/instances/{id}/decide`. Hồ sơ phòng/ban không thuộc dự án thì `project_id = None` và phải chọn người duyệt từng bước.
- Công thức `=[1]*0.07+[A]*0.05`, kiểm số thứ tự: `services/formula.py` (không dùng `eval`).
- Test: `tests/test_013_formula.py`, `test_013_catalog.py`, `test_013_approval.py`.
