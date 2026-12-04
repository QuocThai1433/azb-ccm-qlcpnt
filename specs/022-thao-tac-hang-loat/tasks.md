# 022 – Tasks: thao tác ngay trên danh sách nhiều dự án (B0–B7)

- Ngày lập: 04/12/2026 · Trạng thái: **bản nháp, chờ lão đại duyệt** (spec và plan đã duyệt 04/12/2026)
- Chỉ code theo danh sách này. Làm tuần tự theo mốc (D → B → A → C); mỗi mốc xong thì chạy toàn bộ test (`scripts\test.bat`) trước khi sang mốc sau. Mỗi task ghi tiêu chí `TC` nó phục vụ; mỗi `TC` có ít nhất một test mang mã đó.
- Mốc có việc giao diện thì qua cổng `.claude/rules/truoc-khi-code-giao-dien.md` (tra skill, đọc mẫu, kế hoạch 6 ý, tự soi sáng/tối/375px) và tăng `?v=` trong html.
- Việc không đảo ngược (duyệt cuối, chốt kỳ, đóng dự án), nạp dữ liệu mẫu vào CSDL thật, tạo tài khoản thật: **hỏi lão đại trước**. Thử các bước đó chỉ trên CSDL thử.

## Mốc 0 – Chuẩn bị
- [x] **T0.1** Chạy `scripts\test.bat`, ghi số test xanh làm mốc so sánh.
- [x] **T0.2** (phần dùng cho mốc D: fixture `bworld`; mở rộng ở mốc 1) Mở rộng `tests/world.py`: `make_bulk_world()` tạo ≥ 3 dự án đủ trạng thái chờ duyệt (Rev `CHO_PM`, `CHO_TGD`, `LAY_Y_KIEN`; Rev sinh từ B5; kế hoạch `CHO_DUYET` v1 và v2; phiếu B5 và quyết toán B7 chờ duyệt; bàn giao `DA_GUI`; kỳ đủ điều kiện chốt, kỳ chưa kết thúc, kỳ trước chưa chốt) và người dùng: QT, QS, PM, TGĐ, TP theo phòng (một phòng và hai phòng), người chỉ xem, người gửi (tự duyệt). Dùng chung cho mọi test 022.

## Mốc D – Nhập Excel nhiều dự án cho B1 và B2 (TC7)
- [x] **TD.1** `backend/services/cross_plan_import.py`: hàm chung `cross_import(kind, ...)` theo mẫu `cross_cost.import_costs` (cột Công trình, nhóm theo dự án, `skip_projects`, một giao dịch, `ImportGroup`, `MAX_ROWS`). Dự án không có bản nháp hoặc bản không sửa được thành `RowError` ở các dòng của dự án đó; không tự tạo Rev/phiên bản; không ghi đè bản đã duyệt.
- [x] **TD.2** `backend/routes/cross.py`: `POST /api/cross/rev/import`, `POST /api/cross/plan/import`, `GET /api/cross/rev/import-template`, `GET /api/cross/plan/import-template` (nhiều đoạn, không bị `/cross/{step}` nuốt). Route dựng `spec_for(project, batch_id)` từ `b1_extra.rev_spec` và `b2.plan_spec`, lấy bản nháp bằng `svc.open_rev` / `open_version`.
- [x] **TD.3** `tests/test_022_import.py` (TC7): xem trước không ghi gì; chỉ vào bản nháp; dự án không có bản nháp báo lỗi; một giao dịch (một dòng lỗi thì không ghi dòng nào); "bỏ dự án có lỗi" ghi phần còn lại; lô chung; không ghi đè bản đã duyệt/chờ duyệt; Rev sinh từ B5; kế hoạch v1 và v2+; tuần thuộc kỳ đã chốt bị từ chối; người không có quyền sửa ở một dự án bị từ chối dự án đó và không lộ dự án không thấy; file quá lớn; dự án Thùng rác.
- [x] **TD.4** Giao diện: nút "Nhập Excel nhiều dự án" ở đầu trang gộp B1 và B2 mở `ui/import-dialog.js` (`groups: true`) với địa chỉ API, mẫu và nhãn theo bước; chữ ở `texts.js` nhóm `cross.imp`. (TC7, TC9)
- [ ] **TD.5** Thử trên app (CSDL thử): nhập thành công, nhập có lỗi, bỏ dự án lỗi, dự án thiếu bản nháp; sáng/tối/375px. Cập nhật `docs/huong-dan/06` và `22`.

## Mốc 1 – Migration và nền duyệt hàng loạt (TC1–TC4, TC6)
- [x] **T1.1** `migrations/versions/0028_lo_thao_tac_hang_loat.py`: bảng `bulk_operations` (id, step, action, user_id, reason, total, ok_count, skipped_count, created_at) và `bulk_operation_items` (id, bulk_id, project_id, object_id, outcome, code, message, audit_id); chỉ mục `bulk_id`. Không import mã ứng dụng.
- [x] **T1.2** Model `BulkOperation`, `BulkOperationItem` ở `backend/models/`, export ở `models/__init__.py`; `tests/test_022_migration.py`: lên `head`, nâng cấp giữ dữ liệu cũ; `tests/test_schema_check.py` vẫn xanh.
- [x] **T1.3** `backend/services/cross_view.py`: thêm khoá `actions` (`{key, ok, why}`) cho từng dòng ở provider B0, B1, B2, B5, B7 theo bảng plan mục 3.1, dùng lại các hàm kiểm điều kiện đã có (không chép luật); thêm id đối tượng (`rev_id`, `version_id`, `change_id`, `settlement_id`) vào dòng nếu chưa có. `why` dùng cùng câu với `AppError`. (TC1, TC2)
- [x] **T1.4** `backend/services/cross_bulk.py`: `run_bulk(db, actor, step, action, items, reason, comment, acknowledged, confirm_count, ip)`; `MAX_BULK = 100`; lặp theo mã dự án; lấy `access` từng dự án như `cross_cost._match_projects`; bảng ánh xạ `(step, action) → hàm dịch vụ`; `AppError` thì `db.rollback()` và dòng `skipped` kèm `code`, `message`; kiểm `reason` ≥ 10 ký tự trước vòng lặp cho `reject`/`return`; kiểm `confirm_count` khớp số mục cho B7 `approve_final` và chốt kỳ; ghi `bulk_operations` + `items` sau cùng, lỗi ghi lô không làm hỏng kết quả đã commit. (TC2, TC3, TC4, TC6)
- [x] **T1.5** `backend/routes/cross.py`: `POST /api/cross/bulk/{step}/{action}` và `GET /api/cross/bulk/{id}` (người tạo hoặc QT; chỉ dòng của dự án còn thấy). Lỗi toàn lô: 400/422; phản hồi 200 kèm bảng từng dòng. Thêm vào `tests/audited_routes.py`.
- [x] **T1.6** `tests/test_022_bulk_approve.py` (TC2, TC3, TC4, TC6, TC1): PM duyệt Rev `CHO_PM` nhiều dự án; TGĐ duyệt cuối; B0 nhận/trả lại; B2 duyệt/trả; B5 và B7 duyệt PM và duyệt cuối; dòng sai trạng thái bị bỏ qua kèm lý do; người gửi không tự duyệt; trả lại thiếu hoặc ngắn lý do → 422 và không ghi; xung đột phiên bản và dự án hết quyền chỉ làm hỏng dòng đó (dự án khác đã commit, không còn dữ liệu dở); dự án không thấy trả như không tồn tại; 0, 1, 100, 101 mục; Rev từ B5 không có `confirm`; B1 `confirm` một phòng và hai phòng; thiếu hoặc sai `confirm_count` cho B7 duyệt cuối; nhật ký từng dự án có dòng mới và `bulk_operation_items.audit_id` trỏ đúng; phiên hết hạn trả 401 không ghi dở.

## Mốc B – Giao diện chọn dòng và duyệt hàng loạt (TC2, TC3, TC6, TC9)
- [x] **TB.1** Cổng giao diện: nạp `ui-controls`, `ui-ux-behaves:ui-ux-table`, `ui-ux-behaves:ui-ux-dialog`, `design:ux-copy`, `ui-consistency:finding-patterns`; đọc `ui/cross-view.js`, `ui/dialogs.js`, `ui/table.js`; chốt kế hoạch 6 ý.
- [x] **TB.2** Phần thuần trong `ui/cross-model.js`: `eligibleRows`, `summarize`, `commonAction`, `needsTypedCount(step, action)`; test Node ở `tests/js/cross-view.test.mjs`.
- [x] **TB.3** `ui/cross-select.js`: ô tích từng dòng, dòng không đủ điều kiện mờ và vô hiệu kèm lý do (`title` và chữ cho trình đọc màn hình), nút "Chọn các dòng đủ điều kiện" (không chọn sẵn), thanh hành động dính dưới trang `.xv-bar` ("Đã chọn N dòng của M dự án", Duyệt, Trả lại, Bỏ chọn); chọn lẫn hành động khác nhau thì báo và vô hiệu nút; chọn mất khi đổi bộ lọc.
- [x] **TB.4** `ui/bulk-dialog.js`: hộp xác nhận (tiêu đề câu hỏi, một câu hậu quả, danh sách tên dự án cuộn được, nút chính ghi đúng động từ, nút Huỷ; ô lý do cho trả lại; ô gõ lại số dự án khi `needsTypedCount`), gọi `POST /cross/bulk/...`, rồi bảng kết quả từng dự án (Xong n, bỏ qua m, lý do). Đủ trạng thái đang xử lý và lỗi toàn lô; sau khi xong tải lại trang gộp, giữ vị trí cuộn.
- [x] **TB.5** Chữ ở `texts.js` nhóm `cross.bulk`; CSS cuối `components.css` (`.xv-bar`, `.xv-check`, `.xv-dim`, `.bd-*`), 375px thanh hành động hai hàng và bảng kết quả xếp dọc; tăng `?v=` của `components.css` và `main.js`.
- [x] **TB.6** Thử trên app (CSDL thử, nhiều dự án, các vai PM/TGĐ/TP/QT/chỉ xem): duyệt, trả lại, dòng mờ, bảng kết quả, gõ lại số; sáng/tối/375px; không lỗi console. Chưa nạp dữ liệu vào CSDL thật.

## Mốc A – Sửa/ghi trực tiếp trên dòng (TC1, TC8, TC9)
- [x] **TA.1** Cờ `edit` trong `actions` của dòng B1 (Rev nháp, `b1.draft`), B5 (tạo phiếu, sửa phiếu nháp) và B7 (quyết toán nháp) theo quyền từng dự án; B2 không có (Q22-2).
- [x] **TA.2** Giao diện: nút trong menu "⋯" (`rowMenu()`) của dòng con mở hộp của đúng dự án, gọi API cũ (`PUT .../revs/{rev}/lines`, tạo/sửa phiếu B5, hồ sơ B7); B5 "Tạo phiếu" cho chọn dự án từ danh sách; xong thì làm tươi dòng. Tái dùng phần dựng của trang một dự án nếu tách được, không chép luật.
- [x] **TA.3** `tests/test_022_actions.py`: hành động trên dòng khớp `can()` từng vai; gọi API giả mạo dự án không quyền bị từ chối và không lộ dự án (TC1); sửa bị khoá khi bản đã duyệt, kỳ đã chốt, dự án đã đóng (TC8).
- [x] **TA.4** Thử trên app: sáng/tối/375px; dòng chỉ xem không có nút; chữ ở `texts.js`.

## Mốc C – Chốt kỳ nhiều dự án (TC5, TC6, TC9)
- [ ] **TC.1** `POST /api/cross/bulk/b3/close_period/precheck` (`services/cross_bulk.py`): với `{items: [{project_id, period}]}` trả `precheck` từng dự án (dòng chưa kiểm, cần xem lại, thiếu nguồn chính, chặn hay không, lý do); không ghi gì.
- [ ] **TC.2** `run_bulk` cho `close_period`: dự án có cảnh báo chỉ được chốt khi có trong `acknowledged`; kỳ chưa kết thúc, kỳ trước chưa chốt, dự án không chạy, người không có `period.close` thì `skipped` kèm lý do; bắt `confirm_count`; báo cáo kỳ sinh cho từng dự án như hiện nay.
- [ ] **TC.3** `ui/bulk-close.js`: ở danh sách gộp B3 (xem theo kỳ) chọn kỳ đủ điều kiện, bảng kiểm từng dự án (số liệu precheck, dòng bị chặn không tích được, ô "Tôi đã xem cảnh báo của dự án này" riêng, không có ô tick chung), rồi hộp xác nhận "Chốt kỳ k của n dự án" kèm gõ lại số, rồi bảng kết quả.
- [ ] **TC.4** `tests/test_022_bulk_close.py` (TC5, TC6): precheck đúng; chưa tích xem thì không chốt dự án có cảnh báo; kỳ chưa kết thúc và kỳ trước chưa chốt bị chặn; vai không có quyền; một dự án lỗi không ảnh hưởng dự án khác; báo cáo kỳ sinh cho từng dự án; thiếu hoặc sai `confirm_count` → 422; kỳ đã chốt chốt lại bị bỏ qua.
- [ ] **TC.5** Thử trên app (CSDL thử, bước không đảo ngược chỉ trên dữ liệu thử): bảng kiểm, cảnh báo, gõ lại số, kết quả; sáng/tối/375px.

## Mốc 9 – Tài liệu, rà soát, nghiệm thu
- [ ] **T9.1** `tests/test_022_static.py` (TC9): không còn `alert/confirm/prompt` mới; chữ mới có trong `texts.js`; `?v=` đã tăng; không `style=` nội tuyến; test `test_no_native_dialogs` xanh.
- [ ] **T9.2** Cập nhật tài liệu cùng commit: `docs/huong-dan/22-nhieu-du-an.md`, `06`, `docs/quyet-dinh.md` (đảo mục "ngoài phạm vi" của 021, 04/12/2026), `docs/lo-trinh.md`, `docs/kiem-tra-375px.md`, `.claude/rules/giao-dien-azb.md`, `CLAUDE.md`, `specs/README.md`.
- [ ] **T9.3** Rà soát bằng `ui-consistency:verifying` hoặc `ui-ux-behaves:review`, sửa điểm đáng sửa; chạy toàn bộ test (`scripts\test.bat`).
- [ ] **T9.4** `specs/022-thao-tac-hang-loat/nghiem-thu.md`: bảng TC1–TC9 với bằng chứng (test, ảnh chụp), nêu rõ phần **chưa** kiểm (PostgreSQL, dữ liệu thật, cột Bravo thật Q21-2), việc dọn (server thử, dữ liệu thử).
- [ ] **T9.5** Dùng skill `commit-merge` (không push, không `git add -A`); dừng và báo nếu test lỗi hoặc xung đột thật.
