# Kế hoạch kỹ thuật 006 – B3 Ghi nhận thực tế (26/11/2026)

- **Mô hình** (`backend/models/b3.py`, migration `0009`): `Period`, `CostSourceRule`, `CostLine`, `StockMove`, `OutputLine`. Tiền VND nguyên; khối lượng phần nghìn.
- **Dịch vụ** (`services/b3.py`): dòng chi phí (mã phải là lá Rev hiệu lực hoặc con của lá), kỳ suy từ ngày, nguồn tính chi phí (mặc định mã 30: Xuất kho + Nhập tay; còn lại Bravo + Nhập tay; điều chỉnh luôn tính), bảng đối chiếu, kho (phiếu xuất sinh dòng chi phí, cảnh báo xuất vượt tồn và lệch giá > 20%), sản lượng, kiểm tra phòng (không tự kiểm, "cần xem lại" cần lý do), bút toán điều chỉnh (cặp khi chuyển mã), chốt kỳ.
- **Chốt kỳ**: một giao dịch; gọi `CLOSE_HOOKS` (spec 007 đăng ký hàm sinh báo cáo). Hook lỗi thì rollback, kỳ vẫn Mở (`close_failed`).
- **Nhập Excel** (`routes/b3.py`): nguồn Bravo hoặc Công trường, ≤ 10 MB, ≤ 20.000 dòng, giữ tệp gốc; mã chưa có thì tra bảng ánh xạ; cột tạm (Q4).
- **Số cho B4**: `counted_sums(db, project)` trả {(nút, kỳ): [được tính, trong đó chưa kiểm]}.
- **Giao diện**: `pages/b3.js` (`/du-an/b3`) có 5 tab: Chi phí, Kho, Sản lượng, Đối chiếu nguồn, Kỳ.
- **Giới hạn đã biết**: đổi bảng nguồn tính chỉ có hiệu lực cho tính toán sau đó; số của kỳ đã chốt giữ trong báo cáo kỳ (007), không tính lại. Phiếu kho xoá mềm nhưng chưa có đường khôi phục từ Thùng rác (dòng chi phí tay thì có).
- **Test**: `tests/test_006_b3.py` (TC1–TC22; TC23 hiệu năng 20.000 dòng chưa đo).
