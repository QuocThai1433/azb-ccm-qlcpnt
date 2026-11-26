# 003 – Kế hoạch triển khai: B0 hợp đồng và bàn giao

- Ngày lập: 26/11/2026 · Căn cứ: `spec.md` (đã duyệt), kiến trúc chung ở `specs/001-nen-tang/plan.md`.
- **Ghi chú quy trình:** lão đại yêu cầu "viết hết tất cả các tính năng còn lại" (26/11/2026), nên plan và tasks của 003–008 viết ngắn, **không dừng chờ duyệt từng bước**; mọi điểm em phải giả định đều ghi ở mục "Giả định" của file này và ở `docs/quyet-dinh.md`.

## Thiết kế
- **Bảng mới** (migration `0007`): `contracts` (duy nhất theo dự án), `boq_lines` (nhóm tối đa 3 cấp, thành tiền = khối lượng × đơn giá làm tròn đồng, nhóm tính từ con khi hiển thị), `bid_estimates` (mỗi nhánh chỉ một cấp có số, chặn cộng đôi), `attachments` (R10), `handover_notes`, `handovers` (chỉ mục duy nhất từng phần: một phiếu mở mỗi dự án), `import_batches` (mã băm để cảnh báo nhập lại).
- **Quy tắc sửa** (`services/b0.py::edit_mode`): `BAN_GIAO` + DT + phiếu Nháp → `draft`; `LAP_NGAN_SACH` + PM/SM → `fix` (bắt buộc lý do ≥ 10 ký tự, nhật ký giữ cũ/mới); còn lại khoá. Khi Rev01 được duyệt dự án sang `LAP_KE_HOACH` nên khoá hẳn.
- **Tệp:** kiểm chữ ký nội dung, đuôi cho phép, ≤ 50 MB, tên không chứa ký tự đường dẫn, lưu `data/files` (cấu hình `CCM_FILES_DIR`) tên ngẫu nhiên, SHA-256; tải qua API kiểm quyền.
- **Nhập Excel:** khung chung `services/imports_common.py` (xem trước, mã băm, ghi một lượt, cảnh báo cùng mã băm, `import_batches`).
- **Quyền:** xem B0 = `contract_value.view` (DT, QS, PM/SM, TGĐ, TP/NV của P.CCM); lãi chỉ khi `profit.view`; trường `profit` không có trong phản hồi nếu không có quyền.
- **API:** `GET /projects/{id}/b0`, `POST|PATCH /contract`, `/boq-lines`, `PUT /bid-estimates`, `/handover-notes`, `/attachments`, `/handover/{submit,accept,return}`, nhập `/boq/import`, `/bid-estimates/import`.

## Giả định (chưa được lão đại xác nhận)
- Cột Excel BOQ: `STT, Hạng mục, Đơn vị, Khối lượng, Đơn giá, Thành tiền`; dự toán: `Mã chi phí, Số tiền, Ghi chú` (cột tạm, Q4).
- Nhập Excel **thêm vào** dữ liệu hiện có (không thay thế); mã đã có dự toán thì báo lỗi.
- Nhận bàn giao yêu cầu dự án đã có PM/SM phụ trách.
- Sau khi nhận, DT và PM/SM chỉ thêm được tệp loại Khác kèm ghi chú.
