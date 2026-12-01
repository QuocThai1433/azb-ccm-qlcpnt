# Hướng dẫn 16: Kế hoạch ký kết hợp đồng (KHKK)

Ngày lập: 01/12/2026 · Spec 014 · Dành cho: QS, Chủ trì dự án, Chỉ huy trưởng (lập và gửi duyệt); cấp duyệt; phòng CCM (đính kèm bản đã ký); Giám sát, Thư ký, PM/SM, Tổng GĐ (xem).

**Kế hoạch ký kết** là danh sách đối tác dự kiến ký hợp đồng của **một dự án**, kèm giá trị dự kiến ký và **dự trù thanh toán**. Hợp đồng (spec 016) chỉ lập được với đối tác có trong kế hoạch đã duyệt; thanh toán (017) không vượt dự trù ở đây.

Menu: **Hợp đồng và thanh toán → Kế hoạch ký kết** (chọn dự án ở thanh trên cùng trước).

## 1. Tạo kế hoạch
Nút **Tạo kế hoạch**: chọn **ngày** (mặc định hôm nay), **gói thầu**, **giai đoạn** (không bắt buộc), **quy trình duyệt** (không chọn thì hệ thống tự lấy nếu gói chỉ có một quy trình), ghi chú.
Hệ thống tự điền: **số kế hoạch** (`KHKK-<mã dự án>-<nnn>`), **chủ đầu tư** (lấy từ hợp đồng B0, không có thì từ thông tin dự án), **địa chỉ** (địa điểm dự án), **tổng giá trị ký kết dự kiến** và **tổng giá trị thanh toán dự kiến** (cộng các dòng). Các ô tự điền có nhãn "Tự động".

## 2. Dòng chi tiết
Mỗi dòng: **STT**, **đối tác** (chọn trong danh sách đối tác đang dùng), **nội dung**, **giá trị ký kết dự kiến**, **giá trị dự trù thanh toán**, ghi chú. Hai cách nhập (như sổ tay):
- **Từng dòng:** **Thêm dòng**, hoặc **Sửa**/**Xoá** ở cuối mỗi dòng.
- **Từ Excel:** **Nhập từ Excel**, tải **tệp mẫu**, điền rồi chọn tệp. Hệ thống **xem trước** và báo lỗi từng dòng (STT trùng, mã đối tác sai, số sai); không có lỗi mới nhập được và **nhập tất cả hoặc không gì**. Dòng nhập **cộng thêm** vào các dòng đang có.
- STT chỉ gồm chữ và số, các cấp cách nhau **một dấu chấm** (`1`, `1.2`, `A`); không trùng nhau. Danh sách tự xếp theo số (1.2 trước 1.10).
- Tệp Excel mẫu: giữ nguyên dòng tiêu đề, không thêm/xoá/đổi chỗ cột, không để dòng trống, giá trị là số nguyên đồng.

## 3. Ai sửa được
- **QS, Chủ trì dự án, Chỉ huy trưởng** được lập và sửa; nhưng **chỉ sửa hồ sơ do chính mình lập** và **chưa gửi duyệt** (quản trị là ngoại lệ về người lập).
- **Gửi duyệt:** Chỉ huy trưởng hoặc Chủ trì dự án (CHT kiểm tra lại rồi gửi).
- Dự án **đã đóng**: chỉ xem.

## 4. Gửi duyệt
Nút **Gửi duyệt** → chọn **người duyệt cho từng bước** (danh sách là những người có đúng vai trò của bước ở dự án; không chọn thì ai có vai trò đó cũng duyệt được) → **Gửi duyệt**. Cần có quy trình và ít nhất một dòng.
- Gửi xong hồ sơ **bị khoá** (cờ "Đã gởi duyệt" bật): không sửa dòng, không sửa thông tin, không xoá, kể cả người lập.
- Duyệt ở **Hồ sơ cần xử lý** (hoặc mở hồ sơ qua nút **Mở hồ sơ gốc**). Mỗi cấp **Duyệt** hoặc **Trả về** (xem hướng dẫn 15).
- **Bị trả về người lập:** hồ sơ về **Nháp (Bị trả về)**, sửa được, gửi lại là một lần duyệt mới.
- **Đã duyệt xong:** không sửa, không xoá.

## 5. Cập nhật (bản mới)
Muốn đổi sau khi duyệt: bấm **Tạo bản cập nhật** ở bản mới nhất đã duyệt. Bản mới **sao chép toàn bộ dòng**, giữ nguyên số kế hoạch, tăng **số bản**. Sửa giá trị dự trù của đơn vị đã có hoặc thêm dòng ở cuối (đúng STT), rồi gửi duyệt lại. Mỗi kế hoạch chỉ có **một bản nháp** tại một thời điểm; bản cũ giữ nguyên. **Bản có hiệu lực** là bản đã duyệt mới nhất.

## 6. Bản đã ký, xuất Excel, xoá
- **Bản đã ký:** sau khi duyệt xong, người thuộc **phòng CCM** (hoặc quản trị) bấm **Đính kèm bản đã ký** (PDF hoặc ảnh), có thể gỡ.
- **Xuất Excel:** tải bảng đủ dòng, tổng và dòng "Xuất bởi, lúc".
- **Xoá nháp:** chuyển vào **Thùng rác**, khôi phục được; bản đã duyệt không xoá được.

## Dành cho lập trình viên
- Bảng `contract_plans`, `contract_plan_lines` (migration `0017`); **trạng thái không lưu mà suy từ lần duyệt** của `services/approval` (`khkk.status_of`). Tệp bản đã ký dùng bảng `attachments` (`owner_type = 'khkk'`).
- Dịch vụ `services/khkk.py`; route `routes/khkk.py` (`/api/projects/{id}/khkk...`). Hàm cho hợp đồng/thanh toán: `khkk.approved_lines(db, project_id)` (dòng của bản đã duyệt mới nhất mỗi chuỗi).
- Quyền: `khkk.view` (có cả TP/NV phòng CCM), `khkk.edit`, `khkk.submit`, `khkk.attach`.
- Test: `tests/test_014_khkk.py` (TC1–TC12, TC14); giao diện `pages/khkk.js`, `pages/khkk-detail.js`.
