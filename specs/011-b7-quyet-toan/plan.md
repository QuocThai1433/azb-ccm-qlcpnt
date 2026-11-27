# Kế hoạch kỹ thuật 011 – B7 (27/11/2026)

- **Bảng** (migration `0011`): `settlements` (duy nhất theo dự án; `status`, `cycle`, trường nhập, trường chụp `snap_*`, `snap_rows` JSON theo code cấp 1), `settlement_approvals` (lịch sử chỉ thêm). Hằng `STATUS_CLOSED = "DONG"`, thêm vào `PROJECT_STATUSES`, `STATUS_NAMES`, `_TRANSITIONS[THUC_HIEN] = DONG`.
- **Dịch vụ** `services/b7.py`: `blockers()` (5 điều kiện), `create`, `update`, `submit` (kiểm + chụp số), `approve_pm`, `approve_final` (kiểm lại + `projects.transition` sang DONG), `reject`, `view` (theo quyền), `export_xlsx`. Chi phí thực tế = tổng `b3.counted_sums`.
- **Quyền**: `b7.draft` QS, KT; `b7.approve_pm` PM; `b7.approve_final` TGD.
- **Route** `routes/b7.py`: `/projects/{id}/settlement` (GET, POST, PATCH), `/settlement/submit`, `/approve-pm`, `/approve-final`, `/reject`, `/export`. Khai báo ở `tests/audited_routes.py`.
- **Sau khi đóng**: B2–B6 đã kiểm `STATUS_RUNNING` nên tự chặn; B5 kiểm `THUC_HIEN`.
- **Giao diện**: `pages/b7.js`; trạng thái `DONG` thêm vào `projects.js`; đường ray: B5 → `/du-an/b5`, B6 → `/du-an/b2`, B7 → `/du-an/b7`; bỏ cờ "Sắp có".
- **Test**: `tests/test_011_b7.py` (TC1–TC12).
