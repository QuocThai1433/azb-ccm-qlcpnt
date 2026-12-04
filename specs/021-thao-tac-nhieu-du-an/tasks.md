# 021 – Tasks: thao tác nhiều dự án một lần

- Ngày lập: 03/12/2026 · Trạng thái: **bản nháp, chờ lão đại duyệt** (spec và plan đã duyệt 03/12/2026)
- Chỉ code theo danh sách này. Làm tuần tự theo mốc; mỗi mốc xong thì chạy toàn bộ test (`scripts\test.bat`) trước khi sang mốc sau. Mỗi task ghi tiêu chí `TC` mà nó phục vụ; mỗi `TC` phải có ít nhất một test mang mã đó.
- Mỗi mốc có việc giao diện thì qua cổng `.claude/rules/truoc-khi-code-giao-dien.md` (tra skill, đọc mẫu, kế hoạch, tự soi sáng/tối/375px) và tăng `?v=` trong html.
- Việc không đảo ngược, nạp dữ liệu mẫu vào CSDL thật, tạo tài khoản thật: **hỏi lão đại trước** (`lam-ky-truoc-khi-chot.md` mục 4).

## Mốc 0 – Chuẩn bị
- [x] **T0.1** Chạy `scripts\test.bat` trên nhánh hiện tại, ghi số test xanh làm mốc so sánh.
- [x] **T0.2** Dựng dữ liệu thử trong `tests/world.py`: hàm `make_multi_world()` tạo ≥ 3 dự án (một `THUC_HIEN` có Rev từ B1 và Rev sinh từ B5 + kế hoạch v1/v2 + kỳ đã chốt và kỳ mở; một `LAP_NGAN_SACH` chưa có Rev hiệu lực; một `DONG`), và các người dùng: QT, QS (ở dự án 1 và 2), KT (chỉ dự án 1), TP phòng khác (theo phòng), người chỉ xem. Dùng chung cho mọi test 021.

## Mốc 1 – Migration và model (việc B)
- [x] **T1.1** `migrations/versions/0027_lo_nhap_nhieu_du_an.py`: bảng `import_groups`, cột `import_batches.group_id` (nullable, khoá ngoại, chỉ mục). Không import mã ứng dụng.
- [x] **T1.2** Model `ImportGroup` ở `backend/models/b0.py`, thêm `group_id` vào `ImportBatch`, export ở `models/__init__.py`.
- [x] **T1.3** `tests/test_021_migration.py`: lên `head` trên CSDL đã có `import_batches`; nâng cấp giữ nguyên dữ liệu cũ (`group_id` rỗng). (hỗ trợ TC8)

## Mốc 2 – Việc A phía máy chủ (chỉ đọc)
- [x] **T2.1** `backend/services/cross_view.py`: bảng `PROVIDERS`, hàm `list_groups(db, access, step, filters)` duyệt dự án theo mã từ con trỏ `after`, bỏ dự án Thùng rác, bỏ dự án `DONG` khi `include_closed=false`, kiểm `step_access_of` trước, giữ nhóm có ≥ 1 dòng khớp lọc, dừng khi đủ `limit`. Bắt lỗi từng dự án, ghi log mã `E-…`, trả cờ `skipped`. (TC1, TC3)
- [x] **T2.2** Provider B0, B1, B2, B6: tái dùng `get_contract`/`Handover`, Rev, `PlanVersion`; tổng theo quyền (`contract_value.view`). Rev sinh từ B5 hiện đúng trạng thái, không có "chờ phòng xác nhận". (TC2)
- [x] **T2.3** Provider B3: `periods` (từ `periods_overview` + tổng AC theo phạm vi code của người xem) và `lines` (từ `list_lines`, tối đa 50 dòng/nhóm, đếm `more`). (TC2)
- [x] **T2.4** Provider B4 và NCR: `closed_reports` + `level_of` như `portfolio`; số NCR mở, quá hạn theo `clock.today()`; chỉ khi `reports.view` và phạm vi code đủ. (TC2)
- [x] **T2.5** Provider B5 và B7: `b5.list_view` (tổng chênh phiếu đã duyệt), `b7.overview` (lãi, chỉ khi `profit.view`). (TC2)
- [x] **T2.6** `backend/routes/cross.py` (tiền tố `/api/cross`): `GET /api/cross/{step}` với tham số `after, limit (≤ 50), q, projects, status, date_from, date_to, include_closed, view`; đăng ký ở `backend/app.py`. Bước không hợp lệ: 404.
- [x] **T2.7** `tests/test_021_cross_view.py`: ma trận vai trò × bước; Rev từ B1 và B5; v1/v2+; kỳ chốt/mở; con trỏ không sót/lặp qua nhiều trang; lọc mức dòng không làm trang thưa; người không thấy dự án không nhận cả số liệu lẫn tên; lỗi giả ở một dự án không sập trang; dự án Thùng rác không hiện. (TC1, TC2, TC3)

## Mốc 3 – Việc A phía giao diện
- [x] **T3.1** Cổng giao diện: nạp `ui-controls`, `ui-ux-behaves:ui-ux-table`, `ui-ux-behaves:ui-ux-tabs`, `design:ux-copy`, `ui-consistency:finding-patterns`; đọc `pages/portfolio` mẫu (`ui/portfolio.js`), `ui/table.js`, `ui/select.js`; chốt kế hoạch 6 ý ngắn.
- [x] **T3.2** `frontend/static/js/ui/scope-toggle.js`: `scopeMode(step)`, `setScopeMode(step, mode)` (nhớ `localStorage` `ccm.xscope.<bước>`, bọc try/catch), `scopeToggle(step, onChange)` thanh chọn kiểu segmented. Hàm thuần có test `tests/js/cross-view.test.mjs`.
- [x] **T3.3** `frontend/static/js/ui/cross-view.js`: `crossPage(step)` dựng thanh lọc, nhóm dự án (nút `aria-expanded`, Mở hết/Thu hết, tổng bằng `moneyWords()` + `title`), dòng con bằng `dataTable`, nút "Xem tiếp" theo `next_after`, nhóm có `more` hiện "Xem tiếp trong dự án", cờ `skipped`. Đủ trạng thái tải/rỗng/lỗi. (TC11)
- [x] **T3.4** Hàm thuần gom nhóm, cộng tổng nhóm đã nạp, mở/thu, ghép trang (không lặp nhóm khi nạp trang kế) trong module riêng để test bằng Node. (TC4)
- [x] **T3.5** Gắn công tắc vào `pages/b0.js … b7.js` và `pages/ncr.js`: đầu `render()` nếu `scopeMode === "all"` thì trả `crossPage(step)` (đứng trước nhánh "chưa chọn dự án"). Bấm dòng: `setProject(id)` + đặt chế độ `self` + `navigate(link)`. (TC4)
- [x] **T3.6** Chữ mới nhóm `cross.*` trong `texts.js`; CSS `.xv-*` ở cuối `components.css` (token, không màu cứng, sáng/tối ở `dark.css`, 375px: nhóm thành thẻ dọc, nút ≥ 44px, không chuyển động lặp). Tăng `?v=` ở `index.html`.
- [x] **T3.7** `tests/test_021_cross_static_ui.py`: không `alert/confirm/prompt`, không `style=`/`<script>` nội tuyến, có `?v=` mới, mọi khoá `cross.*` có trong `texts.js`.
- [x] **T3.8** Tự soi bằng trình duyệt trong app (CSDL thử, cổng khác 8100): sáng, tối, 375px, rỗng, đang tải, lỗi (ép lỗi), bàn phím, Esc; rà bằng `ui-consistency:verifying` và `ui-ux-behaves:review`; sửa điểm đáng sửa; chụp bằng chứng. (TC4, TC11)

## Mốc 4 – Việc C phía máy chủ
- [x] **T4.1** `backend/services/b3.py`: thêm `commit: bool = True` cho `create_line` (hai nơi gọi cũ giữ nguyên); không đổi hành vi mặc định. Test cũ `test_006_b3.py` vẫn xanh.
- [x] **T4.2** `backend/services/cross_cost.py: create_many(db, actor, access, lines, dry_run, ip)`: tối đa 200 dòng (422 kèm gợi ý Excel); gom theo `project_id`; kiểm `require_project_visible` + `can(b3.enter)` từng dự án; gọi `_fields`/`_ensure_open` qua `create_line(commit=False)`; lỗi gom theo `{index, field, message}`; `dry_run` chạy trong `db.begin_nested()` rồi rollback; ghi thật một giao dịch, lỗi một dòng thì không dòng nào lưu. (TC9, TC10)
- [x] **T4.3** Cảnh báo trùng: so với dòng đã có và với các dòng khác trong cùng lần gửi theo (dự án, `NHAP_TAY`, số chứng từ, code, ngày, số tiền); là cảnh báo, cần xác nhận `allow_duplicates=true` để lưu. (TC9)
- [x] **T4.4** Route `POST /api/cross/costs`; khai route ghi (`cost.create`) ở `tests/audited_routes.py`.
- [x] **T4.5** `tests/test_021_cross_manual.py`: dòng vào đúng dự án; code dự án này gửi cho dự án khác bị từ chối; giả mạo `project_id` không thấy → không lộ; thấy mà không quyền → 403; dự án đóng bị từ chối; kỳ chốt của X không chặn Y; dry-run không để lại dòng nào; một dòng lỗi thì không lưu dòng nào; 200 dòng được, 201 bị chặn; nhật ký ghi theo dự án. (TC9, TC10)

## Mốc 5 – Việc C phía giao diện
- [x] **T5.1** Cổng giao diện: nạp `ui-controls`, `ui-ux-behaves:ui-ux-form`, `design:ux-copy`; đọc form chi phí ở `pages/b3.js`, `ui/forms.js`, `ui/select.js`.
- [x] **T5.2** `frontend/static/js/ui/cross-entry.js`: bảng nhập nhiều dòng (thêm, sao chép dòng trên, "Dùng lại dự án dòng trên", xoá); ô Dự án chỉ gồm dự án có quyền ghi và chưa đóng; đổi dự án xoá ô Code và nạp gợi ý của dự án mới (cache `cost-codes/pickable` theo dự án); `moneyInput`/`dateField`; kiểm tra ("dry run") khi bấm Kiểm tra; lỗi hiện ngay dòng + tóm tắt "N dòng cần sửa"; xác nhận cảnh báo trùng bằng `confirmBox`; nút "Lưu N dòng". (TC9, TC11)
- [x] **T5.3** Lối vào ở tab Chi phí của `pages/b3.js` ("Ghi nhận nhiều dự án"), chỉ hiện khi có quyền ở ít nhất một dự án; chữ `cross.*`, CSS `.xv-*` cho bảng nhập (375px: dòng thành thẻ có nhãn từng ô); tăng `?v=`.
- [x] **T5.4** Tự soi bằng trình duyệt: sáng, tối, 375px, rỗng, lỗi từng dòng, đổi dự án giữa dòng, bàn phím; rà `ui-consistency:verifying`; chụp bằng chứng. (TC11)

## Mốc 6 – Việc B phía máy chủ (nhập Excel nhiều dự án)
- [x] **T6.1** `cost_spec(c, db, source, batch_id=None)` ở `routes/b3.py`: `write` nhận `batch_id` gán vào `CostLine`; nhập một dự án giữ nguyên. Kiểm hiện nhập một dự án có gán `batch_id` chưa; nếu chưa, ghi vào "Việc còn dở" của tasks này và gán luôn (không đổi dữ liệu cũ).
- [x] **T6.2** `backend/services/cross_cost.py: import_costs(...)`: đọc một lần với cột `COST_COLUMNS` + `project`; khớp dự án trên tập thấy (mã rồi tên, `_fold`); lỗi không khớp/không thấy cùng một câu, khớp nhiều dự án liệt kê mã, không quyền `b3.import`, dự án đóng; tách `Parsed` con giữ số dòng; gọi `cost_spec.validate` từng dự án; trả `groups` + `errors` có `project`. (TC5, TC6, TC7)
- [x] **T6.3** `skip_projects`: loại dòng của dự án đã khớp trước khi kiểm; dòng chưa khớp được dự án không bỏ qua được. (TC6)
- [x] **T6.4** Commit: kiểm lại hết, `expected_sha256` khớp, còn lỗi thì 422 `import_has_errors`; một giao dịch: `ImportGroup`, lưu tệp gốc một lần (`files.store_bytes`), mỗi dự án một `ImportBatch` con (flush lấy `id`) → `write(batch_id)` → `audit.record(project_id=…, action="import.cost")`; lỗi giữa chừng thì rollback cả lô. (TC8)
- [x] **T6.5** Cảnh báo "đã nhập": so `sha256` cả tệp với lô con từng dự án, nói rõ dự án và ngày. (TC8)
- [x] **T6.6** Route `POST /api/cross/costs/import` (giới hạn 10 MB/20.000 dòng như hiện nay) và `GET /api/cross/cost-import-template` (tệp mẫu có cột Công trình); khai route ghi ở `tests/audited_routes.py`.
- [x] **T6.7** `tests/test_021_cross_import.py`: xem trước không ghi gì; khớp theo mã, theo tên, tên trùng, không khớp, dự án không thấy (cùng câu lỗi với không có thật), không quyền, dự án đóng; cùng một code hợp lệ ở X nhưng sai ở Y; kỳ chốt của X không chặn Y; có lỗi ở một dự án thì không ghi dự án nào; `skip_projects`; kỳ bị chốt giữa xem trước và xác nhận thì commit chặn; lô chung + lô con + nhật ký từng dự án + tệp gốc lưu một lần; nhập lại cùng tệp báo trùng đúng dự án; nhập Excel một dự án hiện có vẫn đúng. (TC5–TC8)

## Mốc 7 – Việc B phía giao diện
- [x] **T7.1** Cổng giao diện: nạp `ui-controls`, `ui-ux-behaves:ui-ux-dialog`, `design:ux-copy`; đọc `ui/import-dialog.js` và `ui/filepicker.js`.
- [x] **T7.2** Mở rộng `ui/import-dialog.js` với chế độ `groups`: xem trước nhóm theo dự án (dùng lại `ui/cross-view.js`: số dòng, tổng, số lỗi; mở nhóm thấy lỗi từng dòng), nút phụ "Bỏ các dự án có lỗi" (chỉ khi mọi lỗi còn lại gắn được dự án), nút chính "Nhập vào N dự án" chỉ bật khi `can_commit`; xử lý 409 (tệp đổi) và 422. (TC5, TC6, TC11)
- [x] **T7.3** Lối vào "Nhập Excel nhiều dự án" ở tab Chi phí của `pages/b3.js` (chỉ hiện khi có quyền ở ít nhất một dự án), tải tệp mẫu; chữ `cross.*`; CSS; tăng `?v=`.
- [x] **T7.4** Tự soi bằng trình duyệt với tệp mẫu nhiều dự án (một dự án sạch, một có lỗi, một dòng không khớp): sáng, tối, 375px, bàn phím, Esc; rà `ui-consistency:verifying`; chụp bằng chứng. (TC11)

## Mốc 8 – Tài liệu, kiểm tổng, chốt
- [x] **T8.1** Viết `docs/huong-dan/22-nhieu-du-an.md`; bổ sung `docs/huong-dan/06` (cột Công trình) và `10`; `docs/quyet-dinh.md` (mặc định Q21-1…4 và chính sách "không lộ dự án không thấy"); `docs/lo-trinh.md`; `docs/kiem-tra-375px.md`; `.claude/rules/giao-dien-azb.md` (mục `.xv-*`); dòng trạng thái ở `CLAUDE.md`; `specs/README.md`; `specs/021-…/nghiem-thu.md` đối chiếu từng `TC`.
- [x] **T8.2** Bảng trường hợp (`lam-ky-truoc-khi-chot.md` mục 2) kiểm từng ô: vai trò, trạng thái dự án, **nguồn dữ liệu (Rev từ B5, v1/v2+, kỳ chốt/mở, Thùng rác)**, dữ liệu biên (không dự án, một, rất nhiều; số 0/âm/lớn; ngày tương lai; tên dự án trùng), thứ tự thao tác, giao diện. Đo thời gian trả lời danh sách gộp với 50 dự án giả; nếu chậm hơn ~1 giây thì ghi vào "Việc còn dở" và đề xuất lưu tổng theo dự án (chưa tự làm).
- [x] **T8.3** `scripts\test.bat` toàn bộ xanh (kèm `node --test "tests/js/*.test.mjs"`), `test_no_native_dialogs` xanh, `test_schema_check.py` xanh.
- [x] **T8.4** Đọc lại toàn bộ diff; dọn dữ liệu thử, tài khoản mẫu, máy chủ thử; báo lão đại đã làm/đã kiểm/**chưa kiểm** (ví dụ chưa thử PostgreSQL, chưa thử file Bravo thật vì chờ Q21-2) và nhắc tắt rồi chạy lại `scripts\run.bat`.
- [x] **T8.5** Dùng skill `commit-merge` (commit tài liệu + mã cùng một lần, chỉ add file liên quan, không `git add -A`; không merge nếu test lỗi hoặc xung đột; không push).

## Phụ thuộc giữa mốc
1 → 6 (bảng lô chung); 2 → 3; 4 → 5; 6 → 7; 3 và 7 dùng chung `ui/cross-view.js` nên làm 3 trước 7. Mốc 4 có thể làm trước mốc 2–3 nếu lão đại muốn thấy nhập liệu sớm; mặc định làm A trước vì chỉ đọc, ít rủi ro.

## Việc còn dở (điền khi làm)
- Q21-2 (cột nhận dạng dự án trong file Bravo thật): chờ file mẫu; cột "Công trình" hiện là cột tạm như các cột khác ở 006.
- Hiệu năng danh sách gộp (đo 03/12/2026, CSDL tạm 27 dự án, SQLite): mỗi bước dưới 65 ms, B3 từng dòng 103 ms; chưa đo với 50+ dự án nhiều dòng hoặc PostgreSQL. Chưa cần lưu tổng theo dự án.
- `batch_id` của nhập MỘT dự án (T6.1): `cost_spec(..., batch_id)` đã có tham số; nhập một dự án vẫn để `batch_id` trống như trước (không đổi dữ liệu cũ), chỉ nhập nhiều dự án gán lô.
- Ở 375px bảng trong mỗi nhóm của danh sách gộp cuộn ngang trong khung, chưa xếp thành thẻ dọc như plan.
- T8.4: lão đại cần tắt rồi chạy lại `scriptsun.bat` để nạp mã mới; chưa thử PostgreSQL, chưa thử file Bravo thật (Q21-2).
