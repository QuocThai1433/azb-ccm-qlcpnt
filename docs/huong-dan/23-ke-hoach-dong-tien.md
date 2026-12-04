# Hướng dẫn 23: Kế hoạch dòng tiền theo tiến độ

Ngày lập: 04/12/2026 · Spec 023 · Dành cho: QS, PM/SM (nhập); TGĐ, TP/NV phòng CCM (xem).

Vị trí: **cuối trang B1 – Kế hoạch tổng thể** của dự án đang chọn, mục **Dòng tiền theo tiến độ** (chỉ hiện với người có quyền xem). Địa chỉ cũ `/du-an/dong-tien` vẫn mở được, cùng nội dung.

## 1. Dùng để làm gì
Từ **một file Excel** gồm BOQ và tiến độ tổng, hệ thống cho biết **mỗi tuần thu bao nhiêu, chi bao nhiêu, dòng tiền thuần và luỹ kế**, và **dự án cần ứng trước tối đa bao nhiêu** (tuần luỹ kế thấp nhất). Chưa gồm điều kiện thanh toán: tiền trải theo thời gian thi công, không theo đợt nghiệm thu.

## 2. File mẫu (bấm **Tải file mẫu**)
- **Sheet BOQ**: Mã hạng mục, STT, Nội dung, ĐVT, Khối lượng, Đơn giá CĐT, Đơn giá ngân sách, Thành tiền CĐT, Thành tiền ngân sách. **Vùng CĐT** là kế hoạch thu, **vùng ngân sách** là kế hoạch chi. Thành tiền phải bằng khối lượng × đơn giá (làm tròn đồng).
- **Sheet Tiến độ tổng** (nhận cả "Tien do tong", "Tiến độ"): Mã hạng mục, Tên hạng mục, Bắt đầu, Kết thúc (dd/mm/yyyy).
- **Cột Mã định mức (tuỳ chọn)** ở sheet BOQ: điền mã `NORM_CODE` của Định mức nội bộ AZB (ví dụ `BT.CV.M300-B`). Mã có trong Định mức thì dòng BOQ hiện kèm tên công tác, bộ môn và nút **Xem** (cần quyền xem Định mức); mã không có trong Định mức chỉ bị **cảnh báo**, vẫn nhập được; gõ hoa hay thường đều khớp. **Kế thừa dữ liệu:** dòng nào có mã định mức hợp lệ thì có thể **bỏ trống Nội dung và ĐVT**, hệ thống tự lấy tên công tác và đơn vị từ Định mức (ô đã điền thì giữ nguyên). Mã chỉ để tra cứu và kế thừa, không đổi cách chia tiền (Định mức chưa có giá).
- **Mã hạng mục** nối hai sheet. Tối đa 500 hạng mục.
- **File điền sẵn số giả để thử:** `docs/mau/dong-tien-mau-vision.xlsx` (6 hạng mục, 15 dòng BOQ, tổng thu 330 tỷ, tổng chi 284 tỷ, từ 07/12/2026 đến 26/11/2027). Dùng để xem trang chạy ra sao; dùng thật thì xoá số giả.

## 3. Nhập
**Nhập file** → hệ thống đọc thử và báo **mọi lỗi theo dòng** ("Sheet · Cột"), chưa ghi gì. Hết lỗi mới bấm ghi; sai một dòng là không ghi dòng nào. Mỗi lần nhập là **một bản mới**, bản cũ vẫn còn (xem và **Bỏ bản** ở mục Các bản; bỏ vào Thùng rác, khôi phục được). Nhập lại đúng file cũ thì có cảnh báo.
Lỗi thường gặp: mã hạng mục có ở sheet này không có ở sheet kia, ngày trống hoặc kết thúc trước bắt đầu, thành tiền không khớp khối lượng × đơn giá, thiếu sheet.

## 4. Cách tiền được chia
Mỗi hạng mục chia theo **đường cong chữ S** trong khoảng ngày của nó (đầu chậm, giữa nhanh, cuối chậm), rồi cộng theo **tuần Thứ Hai–Chủ nhật**. Thu và chi của cùng hạng mục dùng **cùng tiến độ**. Tính bằng số nguyên: **tổng các tuần luôn bằng đúng tổng tiền**, phần dư đồng nằm ở tuần cuối. Tuần, kỳ, tháng không lưu, luôn tính lại khi mở trang.

## 5. Đọc trang
- **Số lớn**: vốn phải ứng trước cao nhất và tuần nào thấp nhất. **Bằng 0** nghĩa là luỹ kế không bao giờ âm (với cùng tiến độ cho thu và chi, thu ≥ chi thì thường ra 0; chỉ khác 0 khi chi đi trước thu).
- **Biểu đồ**: cột thu, cột chi, đường luỹ kế thuần, chấm đỏ ở điểm thấp nhất. Nút **Tuần | Kỳ | Tháng** đổi cách nhóm (nhớ lại lần sau; chế độ Kỳ cần dự án đã có kỳ, chưa có thì tự về Tuần).
- **Đối chiếu**: tổng thu so với giá trị hợp đồng, tổng chi so với Rev hiệu lực (kể cả Rev sinh từ B5). Chỉ **cảnh báo**, không chặn.
- **BOQ tổng hợp theo hạng mục**: mỗi hạng mục một dòng (số dòng BOQ, thu CĐT, chi ngân sách, thu trừ chi, tỉ suất) và dòng **Tổng cộng**.
- **Dòng BOQ và mã định mức**: từng dòng BOQ (20 dòng một trang) kèm mã định mức, tên công tác và bộ môn lấy từ Định mức; mã lạ có nhãn "Chưa có trong Định mức".
- **Tiến độ dự án theo hạng mục**: bắt đầu, kết thúc, số ngày và một thanh thời gian trên trục chung của dự án.
- **Xuất Excel**: bản đang xem.

## 6. Quyền
Nhập, bỏ bản: `cashflow.edit` (QS, PM, QT). Xem: `cashflow.view` (QS, PM, TGĐ, TP/NV phòng CCM, QT). Người chỉ thấy mã của phòng mình và DT không xem được; người ngoài dự án nhận 404.

## Dành cho lập trình viên
- Cột `cashflow_boq_lines.norm_code` (migration `0031`); `_match_norms` đối chiếu với bảng `norms` (spec 024); API đọc trả `boq_lines`; test `tests/test_023_norm_code.py`.
- Bảng `cashflow_plans` (cột `number` là số bản; `version` của BaseEntity là khoá lạc quan), `cashflow_items`, `cashflow_boq_lines` (migration `0029`).
- `backend/services/cashflow.py`: nửa đầu là hàm thuần (`cum`, `spread`, `build`, `series`, `peaks`), nửa sau là nhập, đọc, đối chiếu, xuất. Route `backend/routes/cashflow.py`.
- Giao diện `pages/cashflow.js`, `ui/cashflow-model.js`, `flowChart` ở `ui/charts.js`.
- Test: `tests/test_023_cashflow_calc.py`, `test_023_cashflow.py`, `test_023_import_sheets.py`, `test_023_static_ui.py`, `tests/js/cashflow.test.mjs`.
