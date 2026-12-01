# 016 – Tasks (01/12/2026)

Tiêu chí TC1–TC14 ở `spec.md` mục 7; mã test `tests/test_016_subcontract.py` (TC14 giao diện ở `test_001_static_ui.py`).

- [x] T1 Migration 0018 + model `Subcontract`, `SubcontractLine`, `PaymentTerm`
- [x] T2 Quyền `contract.view/edit/submit/attach` (spec 000 mục 7, test bảng quyền)
- [x] T3 `services/subcontract.py`: hợp đồng, phụ lục, bảng đơn giá (nhóm, công thức, Excel), phương thức thanh toán, tài liệu, CCM, gửi duyệt, `effective_value`
- [x] T4 `routes/subcontract.py` + khai nhật ký ở `tests/audited_routes.py`
- [x] T5 Test TC1–TC13 (52 test)
- [x] T6 Giao diện: danh sách, hồ sơ (đầu hồ sơ, phương thức thanh toán, bảng đơn giá, tài liệu, CCM, đường duyệt), hộp lập/sửa hợp đồng và phụ lục
- [x] T7 Hướng dẫn 17, CLAUDE.md, README specs, quyết định có ngày

Đã xem bằng trình duyệt (tài khoản thử, CSDL tạm): danh sách, hồ sơ có bảng đơn giá nhóm và công thức (giá trị khớp tính tay: 444.496.500 chưa VAT, 488.946.150 gồm VAT), hộp sửa thông tin, công thức sai bị từ chối, gửi duyệt rồi duyệt đủ 3 cấp, hợp đồng đã duyệt chỉ còn nút Lập phụ lục, lập phụ lục điều chỉnh -5.000.000 (tổng 439.496.500; gồm VAT 483.446.150).
**Chưa kiểm:** khổ 375px và giao diện tối của các trang mới; hộp nhập Excel bảng đơn giá, đính kèm tài liệu và bản đã ký bằng mắt; hộp nhập liệu phòng CCM; vai trò khác ngoài QT/QS trên giao diện; PostgreSQL; bảng đơn giá rất lớn (hàng nghìn dòng) về hiệu năng.
