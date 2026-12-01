# 015 – Tasks (01/12/2026)

- [x] T1 Migration 0021 + model `ProfitPlan`, `ProfitPlanLine`
- [x] T2 `services/profit_plan.py`: hồ sơ, dòng DT/CP, nhập Excel, gửi duyệt, bản cập nhật, bản đã ký, bản có hiệu lực, tóm tắt đối chiếu Rev, dự trù đối tác, xuất Excel
- [x] T3 `routes/profit_plan.py` (dùng chung quyền `khkk.*`) + khai nhật ký ở `tests/audited_routes.py`
- [x] T4 Nối thanh toán: `payment.violations` lấy dự trù BCTC khi kế hoạch ký kết không có
- [x] T5 Test TC1–TC9 (14 test)
- [x] T6 Giao diện: danh sách kèm đối chiếu Rev, hộp lập/sửa, hồ sơ, dòng, bản đã ký, đường duyệt; liên kết từ "Hồ sơ cần xử lý"
- [x] T7 Hướng dẫn 21, CLAUDE.md, README specs, quyết định có ngày

Đã xem bằng trình duyệt (tài khoản thử, CSDL tạm): hồ sơ có doanh thu 900.000.000, chi phí 750.000.000, lợi nhuận 150.000.000, tỉ suất 16,67% (khớp tính tay); danh sách; gửi duyệt và duyệt xong thì phần đối chiếu hiện số; khổ 375px giao diện tối không tràn ngang.
**Chưa kiểm:** phần đối chiếu khi có Rev đã duyệt (đã kiểm bằng test, chưa bằng mắt); hộp lập và hộp dòng bằng mắt; nhập Excel bằng hộp thoại; nối dự trù thanh toán ở mức giao diện (đã kiểm hàm, chưa kiểm một thanh toán thật bị chặn theo BCTC); PostgreSQL.
