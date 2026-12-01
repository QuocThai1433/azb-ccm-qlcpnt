# 019 – Tasks (01/12/2026)

- [x] T1 `services/docx_min.py` (Word tối giản bằng zipfile)
- [x] T2 `services/qltc_print.py`: phiếu chấp thuận, thông báo thanh toán, thông báo và biên bản quyết toán, Excel các loại, báo cáo hợp đồng
- [x] T3 `routes/qltc_print.py` (chỉ đọc) + cờ `can_view_report` ở `/auth/me`
- [x] T4 Test TC1–TC6 (8 test)
- [x] T5 Giao diện: nút In/Xuất Excel ở trang hợp đồng, thanh toán, quyết toán; trang Báo cáo hợp đồng, menu theo quyền
- [x] T6 Hướng dẫn 20, CLAUDE.md, README specs, quyết định có ngày

Đã xem bằng trình duyệt (tài khoản thử, CSDL tạm): trang báo cáo (tổng khớp), các đường tải .docx/.xlsx trả đúng loại tệp, nút In/Xuất trên trang thanh toán.
**Chưa kiểm:** mở tệp .docx bằng Microsoft Word thật (đã kiểm cấu trúc XML); nút trên trang hợp đồng và quyết toán bằng mắt; báo cáo ở khổ 375px và giao diện tối; báo cáo khi hợp đồng có phụ lục.
