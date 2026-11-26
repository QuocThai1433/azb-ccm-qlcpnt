# Kế hoạch kỹ thuật 005 – B2 Kế hoạch chi tiết (26/11/2026)

- **Mô hình** (`backend/models/b2.py`): `PlanVersion` (số phiên bản, trạng thái NHAP → CHO_PM → DA_DUYET, lý do, ghi chú liên kết, `extra_weeks`), `PlanCell` (lá × tuần, số tiền VND nguyên, `version` khoá lạc quan), `SupplyLine` (dòng mua sắm), `PlanApproval` (lịch sử duyệt). Chỉ một phiên bản mở mỗi dự án (chỉ mục duy nhất từng phần). Migration `0009`.
- **Lịch** (`services/weeks.py`): tuần bắt đầu thứ Hai; kỳ = 14 ngày từ `period1_start`; tuần tính vào tháng của ngày thứ Hai. `services/periods.py`: suy kỳ, tuần bị khoá khi kỳ đã chốt.
- **Nghiệp vụ** (`services/b2.py`): `set_cells` (tất cả hoặc không, báo lỗi theo ô), công cụ chia đều / theo phần trăm / sao chép dòng / chia lại, `submit` (chặn khi lá chưa khớp ngân sách, cảnh báo thiếu dòng mua sắm không chặn), `approve` (người gửi không tự duyệt; v1 duyệt xong dự án sang Thực hiện), `reject` (lý do ≥ 10 ký tự), `discard_draft` (vào thùng rác), `compare`.
- **API** (`routes/b2.py`): `/api/projects/{id}/plan...`; nhập Excel qua khung `imports_common`.
- **Giao diện**: `frontend/static/js/pages/b2.js` (`/du-an/b2`): lưới lá × tuần/kỳ/tháng, sửa từng dòng bằng hộp thoại, công cụ, duyệt.
- **Test**: `tests/test_005_b2.py` (TC1–TC14), `tests/audited_routes.py` (B2).
