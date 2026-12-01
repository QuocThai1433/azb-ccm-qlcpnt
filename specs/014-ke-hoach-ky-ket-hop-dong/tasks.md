# 014 – Tasks (01/12/2026)

Tiêu chí TC1–TC14 ở `spec.md` mục 6; mã test `tests/test_014_khkk.py` (TC13 giao diện ở `test_001_static_ui.py`).

- [x] T1 Migration 0017 + model `ContractPlan`, `ContractPlanLine`
- [x] T2 Quyền `khkk.view/edit/submit/attach` (spec 000 mục 7, test bảng quyền)
- [x] T3 `services/khkk.py`: hồ sơ, dòng, nhập Excel, gửi duyệt, cập nhật bản, bản đã ký, xuất Excel, `approved_lines`
- [x] T4 `routes/khkk.py` + khai nhật ký ở `tests/audited_routes.py`
- [x] T5 Test TC1–TC12, TC14 (đã bắt được một lỗi thiết kế: phòng CCM cần quyền xem)
- [x] T6 Giao diện: danh sách, hồ sơ (đầu hồ sơ 11 trường, đường duyệt, dòng, bản đã ký), hộp tạo/sửa, dòng, nhập Excel, gửi duyệt; dùng lại `ui/approval-timeline.js`
- [x] T7 Hướng dẫn 16, CLAUDE.md, README specs, quyết định có ngày

Đã xem bằng trình duyệt (tài khoản thử, CSDL tạm): danh sách, mở hồ sơ, thêm dòng (có dấu chấm ngăn nghìn), báo trùng STT, người không phải người lập chỉ xem, hộp gửi duyệt chọn người theo vai trò, gửi xong hồ sơ khoá và hiện đường duyệt.
**Chưa kiểm:** khổ 375px và giao diện tối của hai trang mới (khung trình duyệt bị ẩn nên không chụp được), hộp nhập Excel và đính kèm bản đã ký bằng mắt, vai trò phòng CCM trên giao diện, PostgreSQL.
