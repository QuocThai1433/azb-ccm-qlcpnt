# 014 – Kế hoạch ký kết hợp đồng (KHKK)

- Ngày lập: 01/12/2026 · Duyệt gộp spec, plan, tasks theo lệnh "làm 014 tiếp"; **đã code xong 01/12/2026** · Phụ thuộc: 013 · Nguồn: sổ tay QLTC mục 1, 11, 12, 13; đối chiếu từng trường ở `specs/013-.../doi-chieu-so-tay.md` mục B.
- Mục tiêu: khai **danh sách đối tác dự kiến ký hợp đồng** của một dự án kèm giá trị dự kiến ký và **dự trù thanh toán**, qua duyệt nhiều cấp. Hợp đồng (016) chỉ lập được với đối tác đã có trong KHKK đã duyệt; thanh toán (017) không vượt dự trù ở đây.

## 1. Phạm vi
**Trong:** tạo, sửa, xoá nháp; dòng chi tiết nhập tay hoặc từ Excel; gửi duyệt qua quy trình của 013; cập nhật (bản mới có số bản tăng); đính kèm bản đã ký (phòng CCM); xuất Excel; khoá sau khi gửi.
**Ngoài:** in Word (019), lập hợp đồng từ KHKK (016).

## 2. Hồ sơ (11 trường theo sổ tay, STT giữ nguyên)
01 Ngày (nhập, mặc định hôm nay) · 02 Số kế hoạch (tự: `KHKK-<mã dự án>-<nnn>`, các bản cập nhật giữ cùng số, tăng **số bản**) · 03 Gói thầu (chọn từ danh mục) · 04 Chủ đầu tư (tự: lấy từ hợp đồng B0, không có thì từ thông tin dự án) · 05 Giai đoạn (chọn từ danh mục) · 06 Địa chỉ (tự: địa điểm dự án) · 07 Quy trình duyệt (chọn quy trình loại KHKK đúng gói) · 08 Tổng giá trị ký kết dự kiến (tự: tổng dòng) · 09 Tổng giá trị thanh toán dự kiến (tự: tổng dòng) · 10 Đính kèm KHKK đã ký (phòng CCM, sau khi duyệt xong) · 11 Đã gởi duyệt (tự đánh dấu khi gửi).
**Bước duyệt:** hiện các bước của quy trình; người gửi chọn **người duyệt** từng bước (Mã nhân viên, Tên nhân viên chọn từ danh sách người có đúng vai trò ở dự án); các cột Bộ phận, Cấp bậc, Số ngày xử lý, Được trả hồ sơ, Trả về cấp bậc tự theo quy trình.
**Dòng chi tiết:** STT (chỉ chữ/số cách nhau dấu chấm), Đối tác (chọn từ danh mục đối tác đang dùng), Nội dung/công việc, Giá trị ký kết dự kiến, Giá trị dự trù thanh toán, Ghi chú. STT không trùng trong cùng bản.

## 3. Luồng
`Nháp → Chờ duyệt → Đã duyệt`; bị trả về người lập thì quay lại nháp (nhãn "Bị trả về"), sửa rồi gửi lại. **CHT kiểm tra và gửi duyệt**; QS, Chủ trì dự án, CHT lập và sửa. Sau khi duyệt xong, phòng CCM **scan và đính kèm bản đã ký**.
**Cập nhật (sổ tay 1.3):** chỉ khi bản mới nhất đã duyệt xong; tạo bản mới sao chép toàn bộ dòng của bản trước, sửa giá trị dự trù của đơn vị đã có hoặc thêm dòng ở cuối, rồi gửi duyệt lại. Mỗi chuỗi chỉ có **một bản nháp** tại một thời điểm. Bản có hiệu lực = bản đã duyệt mới nhất của chuỗi.

## 4. Quy tắc
1. Chỉ sửa hồ sơ **do mình lập** và **chưa gửi duyệt** (QT ngoại lệ); gửi xong là khoá, kể cả với người lập.
2. Gửi duyệt cần: có quy trình, ít nhất một dòng, dự án chưa đóng.
3. Đã duyệt thì không sửa, không xoá; muốn đổi thì tạo bản cập nhật.
4. Xoá nháp chỉ chuyển Thùng rác.
5. Dự án đã đóng (B7): không tạo, sửa, gửi.
6. Giá trị VND là số nguyên ≥ 0 (tối đa 10^15).
7. Đối tác bị ngừng dùng không chọn được cho dòng mới; dòng cũ vẫn giữ.

## 5. Quyền (spec 000 mục 7)
| Hành động | Vai trò |
|---|---|
| Xem | QS, CHT, PM/SM, TGĐ, Giám sát, Thư ký, Chủ trì dự án, TP/NV của phòng CCM (để đính kèm bản đã ký) |
| Thêm mới, sửa | Chủ trì dự án, QS, CHT |
| Gửi duyệt | CHT, Chủ trì dự án |
| Đính kèm bản đã ký | TP/NV của phòng CCM |
QT làm mọi việc. Duyệt theo quyền bước của quy trình (013).

## 6. Tiêu chí chấp nhận
- **TC1** Tạo hồ sơ: số kế hoạch tự sinh đúng và tăng; Chủ đầu tư, Địa chỉ tự điền; mặc định ngày hôm nay; gói/giai đoạn/quy trình sai bị từ chối; quy trình tự chọn khi gói chỉ có một.
- **TC2** Dòng chi tiết: thêm, sửa, xoá; STT sai định dạng hoặc trùng bị từ chối; đối tác không có/ngừng dùng bị từ chối; số âm hoặc không phải số bị từ chối; tổng ký kết và tổng dự trù đúng.
- **TC3** Nhập Excel: tệp mẫu tải được; xem trước báo lỗi từng dòng (STT trùng, mã đối tác sai, số sai); nhập thì ghi tất cả hoặc không gì; cộng thêm vào dòng đang có.
- **TC4** Gửi duyệt: thiếu quy trình/dòng bị chặn; gửi xong hồ sơ khoá (sửa dòng, sửa đầu, xoá đều bị từ chối) kể cả với người lập; trạng thái "Chờ duyệt", cờ "Đã gởi duyệt" bật.
- **TC5** Chọn người duyệt: người sai vai trò bị từ chối; danh sách người duyệt theo bước đúng; duyệt xong các cấp thì "Đã duyệt".
- **TC6** Trả về người lập: hồ sơ về "Nháp (bị trả về)", sửa được, gửi lại tạo lần duyệt mới.
- **TC7** Chỉ người lập (hoặc QT) sửa nháp; người khác dù có quyền sửa cũng bị từ chối.
- **TC8** Cập nhật: chỉ khi bản mới nhất đã duyệt; bản mới sao chép đủ dòng, cùng số kế hoạch, số bản tăng; không tạo được khi đã có bản nháp; bản cũ giữ nguyên.
- **TC9** Quyền: mỗi vai trò đúng bảng mục 5; người ngoài dự án không thấy hồ sơ (404), kể cả danh sách và tải tệp.
- **TC10** Bản đã ký: chỉ phòng CCM (hoặc QT), chỉ khi đã duyệt xong; tải về được; gỡ được; loại tệp sai bị từ chối.
- **TC11** Xuất Excel: có đủ dòng, tổng, và "Xuất bởi, lúc"; người không có quyền xem không xuất được.
- **TC12** Dự án đã đóng: tạo, sửa, gửi bị từ chối. Xoá nháp vào Thùng rác và khôi phục được; bản đã duyệt không xoá được.
- **TC13** Mọi route ghi có nhật ký; giao diện không hộp thoại gốc, không `style=`.
- **TC14** `approved_lines()` (cho 016) chỉ trả dòng của bản đã duyệt mới nhất mỗi chuỗi.

## 7. Thiết kế (plan)
Bảng `contract_plans` (đầu hồ sơ; `root_id` + `revision`, không có cột trạng thái vì **trạng thái suy từ lần duyệt của 013**), `contract_plan_lines`; tệp bản đã ký dùng bảng `attachments` (`owner_type = 'khkk'`). Migration 0017. Dịch vụ `services/khkk.py`, route `routes/khkk.py` (`/api/projects/{id}/khkk...`), trang `pages/khkk.js` (danh sách) và `pages/khkk-detail.js` (hồ sơ). Cải tiến được phép so với sổ tay: tệp mẫu Excel dùng một dòng tiêu đề (khung nhập dùng chung của CCM), báo lỗi từng dòng, tự tính tổng.
