# Kế hoạch kỹ thuật 010 – B5 (27/11/2026)

- **Bảng** (migration `0010`): `change_requests`, `change_lines` (duy nhất theo (phiếu, code) khi chưa xoá), `change_approvals` (lịch sử chỉ thêm); thêm cột `revs.contract_value` (BigInt, null) và `revs.change_id` (null).
- **Dịch vụ** `services/b5.py`: `create`, `update`, `set_line`, `remove_line`, `submit`, `approve_pm`, `approve_final`, `reject`, `view`, `apply` (dùng chung cho kiểm lúc gửi, kiểm lúc duyệt và sinh Rev), `compare_revs`. `b1.effective_contract_value()` và `profit_info(..., rev)` dùng `Rev.contract_value` nếu có.
- **Áp chênh lệch** (`apply`): copy dòng Rev hiệu lực vào dict theo code; với mỗi dòng phiếu kiểm nút lá như `b1.set_line` (tổ tiên có số ≠ 0 hoặc hậu duệ có dòng → `rev_leaf_conflict`; dòng 0 giữ chỗ của tổ tiên bị bỏ), cộng chênh lệch, kết quả < 0 → lỗi liệt kê. Chỉ ghi DB khi duyệt cuối.
- **Quyền**: `b5.draft` QS; `b5.approve_pm` PM; `b5.approve_final` TGD. Route `routes/b5.py` (`/projects/{id}/change-requests…`, `/projects/{id}/revs-compare`), khai báo ở `tests/audited_routes.py`.
- **Việc chờ tôi**: phiếu bị trả về (QS), chờ PM/SM, chờ Tổng GĐ.
- **Giao diện**: `pages/b5.js` (danh sách phiếu, chi tiết, danh sách Rev, so sánh); đường ray B5 trỏ `/du-an/b5`; B4 mức VƯỢT có nút "Đề xuất đổi ngân sách" mở trang B5.
- `b2.create_next` lấy `based_rev_id` từ Rev hiệu lực hiện tại.
- **Test**: `tests/test_010_b5.py` (TC1–TC14).
