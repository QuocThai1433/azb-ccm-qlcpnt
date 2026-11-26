# Kế hoạch kỹ thuật 007 – B4 So sánh, đánh giá (26/11/2026)

- **Mô hình** (`models/b4.py`, migration `0009`): `PeriodReport` + `ReportRow` (bất biến, không có đường sửa), `VoFlag`, `Ncr`, `NcrEvent`.
- **Tính toán** (`services/b4.py`): `compute` gom BAC, PV, AC theo kỳ cho mọi nút từ Rev hiệu lực, KH chi tiết hiệu lực và `b3.counted_sums`; cha cộng từ con. `level_of` so sánh bằng số nguyên chính xác (nhân chéo), "lớn hơn" chặt. `derived` tính CV, FC, phần trăm hiển thị.
- **Chốt kỳ**: `on_close` đăng ký vào `b3.CLOSE_HOOKS`, chạy trong cùng giao dịch: lưu báo cáo (kèm ngưỡng, số Rev và phiên bản KH), mở NCR cho mã cấp 1 VƯỢT (số `NCR-<mã dự án>-NNN`), ghi thêm dòng vào NCR đang mở, tham chiếu NCR cũ đã đóng. Thiếu Rev hoặc KH thì lỗi `report_inputs`, kỳ vẫn Mở.
- **Đọc**: báo cáo đã chốt đọc từ bản lưu; kỳ đang mở tính tạm (nhãn "Tạm tính, chưa chốt", không lưu). Phạm vi theo `reports.view` có giới hạn code. Dòng cấu thành (`drill`), xuất Excel, bảng điều khiển, trang chủ tổng quan `/api/dashboard/overview`.
- **NCR**: giải trình (≥ 20 ký tự mỗi mục, phòng phụ trách), đóng và trả lại (chỉ PM/SM), việc chờ tôi qua `inbox`.
- **Giao diện**: `pages/b4.js`, `pages/ncr.js`, `ui/charts.js` (SVG tự viết), phần tổng quan ở `home.js`.
- **Giới hạn**: NCR chưa đính kèm tệp; bảng đếm ở bảng điều khiển tính theo mã cấp 1; chưa có EVM, Rev02 (B5).
- **Test**: `tests/test_007_b4.py` (TC1–TC23; TC24 hiệu năng chưa đo).
