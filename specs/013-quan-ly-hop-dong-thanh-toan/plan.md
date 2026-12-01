# 013 – Plan: nền của mô-đun QLTC

Ngày lập: 01/12/2026 · Lão đại ra lệnh "làm 013 luôn" nên spec, plan, tasks duyệt gộp (như 011).

## 1. Phạm vi 013 (so với spec gốc)
Làm: (a) danh mục **đối tác** + tài khoản ngân hàng; (b) **danh mục dùng chung** (gói thầu, lĩnh vực, loại hợp đồng, công việc, loại thanh toán, chức vụ, phương thức thanh toán, thuế, tiền tệ, giai đoạn) có nạp sẵn; (c) **bộ máy quy trình duyệt** dùng chung cho mọi hồ sơ ở 014–018; (d) **vai trò mới** GS, TK, CTDA; (e) **bộ tính công thức** `=[1]*0.07` và kiểm số thứ tự (STT).
Dời sang 016: nhập Excel bảng khối lượng (cần cột cụ thể của bảng đơn giá). 013 chỉ giao bộ công thức và kiểm STT để 016 dùng.

## 2. Mô hình dữ liệu (migration 0016, nạp sẵn danh mục trong migration)
- `partners`: mã, tên, loại (`DTC` đội thi công, `NTP` nhà thầu phụ, `NCC` nhà cung cấp, `KHAC`), địa chỉ, mã số thuế, ghi chú, `active`. Duy nhất theo mã (bản chưa xoá).
- `partner_accounts`: đối tác, số tài khoản, ngân hàng, mặc định. Mỗi đối tác tối đa một tài khoản mặc định.
- `catalog_items`: `kind`, mã, tên, `value` (số, ví dụ thuế phần vạn, hoặc null), `note` (diễn giải), `sort_order`, `active`. Duy nhất theo (kind, mã).
- `approval_processes`: mã, tên, `doc_type` (`KHKK`, `BCTC`, `HD`, `TT`, `QT`), `package` (`XD`, `ME`, `TK`, `PB`), `active`.
- `approval_process_steps`: quy trình, `seq` (1..n), bộ phận, cấp bậc, `role` (vai trò được duyệt), số ngày xử lý, `can_return`, `return_to_seq` (0 = về người lập).
- `approval_instances`: loại hồ sơ, id hồ sơ, dự án (null cho hồ sơ phòng/ban), quy trình, người gửi, `status` (`DANG_DUYET`, `DA_DUYET`, `TRA_VE`), `current_seq`, `cycle`, `step_started_at`. Chỉ mục duy nhất: một hồ sơ chỉ có **một** lần duyệt đang chạy hoặc đã duyệt (`DANG_DUYET`, `DA_DUYET`).
- `approval_instance_steps`: **ảnh chụp** các bước lúc gửi (bộ phận, cấp bậc, vai trò, số ngày, quyền trả, trả về đâu) + `user_id` người được chọn (có thể null). Sửa quy trình sau đó không ảnh hưởng hồ sơ đang chạy.
- `approval_actions`: nhật ký từng quyết định (bước, người, `DUYET`/`TRA_VE`, ý kiến, lúc, `cycle`).

## 3. Dịch vụ
- `services/qltc_catalog.py`: đối tác, tài khoản, danh mục (kiểm trùng mã, ngừng dùng thay vì xoá khi đã có chỗ dùng, xoá mềm khi chưa).
- `services/approval.py`: `start`, `decide`, `pending_for`, `timeline`, `is_locked`, `status_of`; quản lý quy trình (`save_process` thay toàn bộ các bước, kiểm hợp lệ).
- `services/formula.py`: bộ phân tích cú pháp riêng (không `eval`), `Decimal`, phát hiện tham chiếu vòng và chỉ tiêu không có; `validate_seq`, `seq_key`.
- Quy tắc duyệt: bước hiện tại chỉ **người được chọn** (hoặc, nếu không chọn người, người có vai trò của bước ở dự án) quyết định; người gửi không tự duyệt hồ sơ của mình (QT ngoại lệ); trả về cần ý kiến ≥ 10 ký tự và chỉ khi bước cho phép, chỉ về bước trước hoặc người lập; duyệt bước cuối → `DA_DUYET`; trả về người lập → `TRA_VE` (hồ sơ mở khoá, gửi lại thì `cycle` tăng); quá hạn tính từ `step_started_at` + số ngày.

## 4. API (`/api`, file `routes/qltc.py` và `routes/approval.py`)
`GET/POST /qltc/partners`, `PATCH /qltc/partners/{id}`, `POST /qltc/partners/{id}/remove`, tài khoản `POST /qltc/partners/{id}/accounts`, `PATCH /qltc/partner-accounts/{id}`, `POST /qltc/partner-accounts/{id}/remove`; `GET /qltc/catalogs`, `POST/PATCH /qltc/catalogs`, `POST /qltc/catalogs/{id}/remove`; `GET/POST /approval/processes`, `GET/PUT /approval/processes/{id}`, `POST /approval/processes/{id}/remove`; `GET /approval/pending`, `GET /approval/instances/{id}`, `POST /approval/instances/{id}/decide`.
Quyền mới: `qltc.view` (QT, mọi người có vai trò, phòng CCM), `qltc.edit` (QT, phòng CCM, QS ở ít nhất một dự án), `approval.config` (QT, phòng CCM). Ghi nhật ký mọi route ghi (khai ở `tests/audited_routes.py`).

## 5. Giao diện
Nhóm "Hợp đồng và thanh toán" ở thanh bên: **Đối tác**, **Danh mục**, **Quy trình duyệt**, **Hồ sơ cần xử lý**. Dùng lại khung trang, bảng, hộp thoại, `moneyInput`, `confirmBox`, thẻ trạng thái; sáng/tối/375px. Điểm nhấn: dòng thời gian bước duyệt trong chi tiết quy trình.

## 6. Rủi ro và quyết định
- Quy trình mẫu nạp sẵn chỉ là gợi ý (Q20), QT sửa được.
- Hồ sơ phòng/ban không thuộc dự án: `project_id` null, người duyệt phải chọn tay.
- Công thức: chỉ `+ - * /`, ngoặc đơn, số, `[chỉ tiêu]`; nhiều hơn là không làm (an toàn).
