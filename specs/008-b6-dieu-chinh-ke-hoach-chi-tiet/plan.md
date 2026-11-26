# Kế hoạch kỹ thuật 008 – B6 Điều chỉnh KH chi tiết (26/11/2026)

Dùng chung mô hình và dịch vụ với 005 (`services/b2.py`).
- `create_next`: chỉ khi dự án Thực hiện, không có phiên bản đang mở, lý do ≥ 20 ký tự; sao chép số và dòng mua sắm từ phiên bản hiệu lực. Số phiên bản = lớn nhất (kể cả thùng rác) + 1 để khôi phục không trùng.
- Tuần của kỳ đã chốt bị khoá, kể cả với quản trị viên. Từ v2, tổng các tuần của một lá không được vượt ngân sách lá (muốn đổi ngân sách phải qua B5); chia lại giữa các tuần trong một lần lưu thì được.
- `compare` hai phiên bản: ô đổi, chênh từng tuần, tổng mỗi lá phải bằng nhau.
- Duyệt: như 005 (người gửi không tự duyệt; PM/SM khác hoặc Tổng GĐ). Nhật ký ghi lý do chỉnh.
- Test: `tests/test_008_b6.py`. Giao diện: nút "Điều chỉnh kế hoạch" và "So với bản trước" ở trang B2.
