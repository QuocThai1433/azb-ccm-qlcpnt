# 24. Định mức nội bộ AZB

Cập nhật 04/12/2026 (spec 024). Tra cứu định mức của AZB: mã định mức, tài nguyên (vật tư, nhân công, máy) và công thức cho một đơn vị định mức. **Chỉ xem, chưa có đơn giá.**

## Người dùng
Menu **Hợp đồng & thanh toán → Thiết lập → Định mức** (ai xem được mô-đun hợp đồng thì xem được). Bên trái là cây bộ môn, phía trên có ô tìm theo mã hoặc tên công tác (không phân biệt hoa thường), lọc loại công tác và trạng thái (*Tính giá được* / *Thầu phụ trọn gói*). Bấm **Xem** ở một dòng để thấy công thức: tài nguyên, loại, định mức, hao hụt, hệ số (= định mức × (1 + hao hụt)).

## Quản trị: nạp hoặc cập nhật định mức
1. Chạy `scripts\migrate.bat` (hoặc khởi động lại máy chủ SQLite để tự nâng cấp) để có bảng mới (migration `0030`).
2. Nạp file:
```
.venv\Scripts\python -X utf8 -m backend.cli import-norms --file "đường dẫn\AZB_DINHMUC_MASTER_STRUCTURE_v4_20.10.2026.xlsx"
```
Chạy lại được nhiều lần: trùng mã thì cập nhật, không sinh bản sao, không xoá gì. Lệnh in số mới/cập nhật từng loại và số dòng công thức bị bỏ (mã lạ hoặc số lượng âm). Chỉ nạp 7 trang: 02, 03, 04, 05, 06, 09, 10. Dự án, nhà cung cấp, giá trong file là dữ liệu mẫu nên **không nạp**.

## Lập trình viên
- Mô hình `backend/models/norms.py` (`NormUnit`, `NormDiscipline`, `NormWorkType`, `NormWbs`, `Norm`, `NormResource`, `NormRecipe`), dịch vụ `backend/services/norms.py` (`import_workbook`, `tree`, `list_norms`, `norm_detail`), API `GET /api/norms/tree`, `GET /api/norms`, `GET /api/norms/{mã}` (quyền `qltc.view`), giao diện `frontend/static/js/pages/norms.js`.
- Khoá là mã gốc của file; `NormRecipe` khoá theo `RECIPE_ID`, cho phép hai dòng cùng cặp (định mức, tài nguyên) vì file có 6 cặp như vậy.
- Tìm kiếm lọc bằng Python (`casefold`) vì SQLite chỉ so hoa/thường với chữ không dấu.
- Số liệu file v4 (20/10/2026): 21 đơn vị, 34 bộ môn, 21 loại công tác, 72 WBS, 735 mã định mức, 782 tài nguyên, 1859 dòng công thức.
