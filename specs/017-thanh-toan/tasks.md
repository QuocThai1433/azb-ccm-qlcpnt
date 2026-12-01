# 017 – Tasks (01/12/2026)

Tiêu chí TC1–TC15 ở `spec.md` mục 8; mã test `tests/test_017_payment.py` (TC14 giao diện ở `test_001_static_ui.py`).

- [x] T1 Migration 0019 + model `Payment`, `PaymentLine`
- [x] T2 Quyền `payment.view/edit/submit/mh` (spec 000 mục 7, test bảng quyền)
- [x] T3 `services/payment.py`: hồ sơ theo chuỗi các đợt, bill (tải, Excel, dòng tay, khoá dòng, không xoá), tạm ứng/hoàn ứng, hạn mức, mua hàng, BCH, không hợp đồng, bản scan Thông báo, gửi duyệt, `last_approved_total`
- [x] T4 `routes/payment.py` + khai nhật ký ở `tests/audited_routes.py`
- [x] T5 Test TC1–TC13, TC15 (33 test)
- [x] T6 Giao diện: danh sách, hồ sơ theo loại, hộp lập/sửa theo loại, bill, tài liệu, bản scan Thông báo, đường duyệt
- [x] T7 Hướng dẫn 18, CLAUDE.md, README specs, quyết định có ngày

Đã xem bằng trình duyệt (tài khoản thử, CSDL tạm): danh sách; hồ sơ có bill tải từ hợp đồng (số khớp tính tay: thực hiện 165.830.000 chưa VAT, 182.413.000 gồm VAT, tạm ứng 97.789.230, đề nghị 280.202.230); sửa dòng khoá chỉ cho khối lượng thi công và tổng tự cập nhật; điều kiện còn thiếu hiện sẵn và hết sau khi đính kèm bản scan; hộp gửi duyệt; hộp lập thanh toán (QS không thấy loại mua hàng, hợp đồng đang có đợt chưa duyệt bị khoá kèm lý do, chuyển sang BCH đổi đúng ô).
**Chưa kiểm:** khổ 375px và giao diện tối của các trang mới; hộp nhập Excel; đợt 2 và hoàn ứng trên giao diện (kiểm bằng test); mua hàng tập trung bằng tài khoản MH trên giao diện; PostgreSQL; bill rất lớn.
