# 018 – Tasks (01/12/2026)

- [x] T1 Migration 0020 + model `ContractSettlement`, `ContractSettlementLine` (tên khác `Settlement` của B7)
- [x] T2 `services/contract_settlement.py`: điều kiện lập, bill từ đợt cuối, giá trị, bảo lãnh, ngày hết bảo hành, chặn gửi duyệt, bản đã ký
- [x] T3 `routes/contract_settlement.py` + khai nhật ký ở `tests/audited_routes.py` (dùng chung quyền thanh toán)
- [x] T4 Test TC1–TC8 (13 test)
- [x] T5 Giao diện: danh sách, hộp lập/sửa, hồ sơ, bill, tài liệu, bản đã ký, đường duyệt; liên kết từ "Hồ sơ cần xử lý"
- [x] T6 Hướng dẫn 19, CLAUDE.md, README specs, quyết định có ngày

Đã xem bằng trình duyệt (tài khoản thử, CSDL tạm): lập quyết toán chọn hợp đồng; tải bill từ đợt cuối; sửa khối lượng của dòng khoá; số khớp tính tay (giá trị quyết toán gồm VAT 488.946.150, đã thanh toán 280.202.230, giữ lại 5% = 24.447.308, phải thanh toán 184.296.612); điều kiện chặn hiện khi chưa đủ và hết sau khi đủ; hộp gửi duyệt; khoá sau khi gửi; khổ 375px và giao diện tối không tràn ngang.
**Chưa kiểm:** quyết toán khi hợp đồng có phụ lục đã duyệt (giá trị phụ lục) trên giao diện; bản đã ký bằng tài khoản CCM trên giao diện; hộp trả về rồi sửa lại; PostgreSQL.
