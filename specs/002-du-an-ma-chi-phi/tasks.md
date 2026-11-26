# 002 – Danh sách việc: dự án và cây mã chi phí

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026; đã làm xong trừ T045 (chờ lão đại xem) và T046 (gộp `main`)** · Căn cứ: `spec.md` (đã duyệt kèm A1–A6), `plan.md` (đã duyệt 26/11/2026)
- **Chỉ code theo danh sách này.** Cần làm việc nằm ngoài danh sách thì dừng, sửa tasks (và spec/plan nếu đổi hành vi) rồi mới làm.

## Cách làm chung
- Nhánh `claude/002-du-an-ma-chi-phi` (đã có). Mỗi giai đoạn A–G là **một commit** bằng skill `commit-merge` (chỉ commit trên nhánh, **chưa gộp `main`** cho tới T050), thông điệp tiếng Việt, tài liệu cùng commit. Không `git add -A`, không `push`.
- Mỗi việc theo vòng: **viết test mang mã TC trước, thấy test đỏ, viết mã cho xanh, chạy toàn bộ test**. Test xanh mới tick `[x]` và sang việc sau.
- Mỗi việc ghi **"Xong khi"** là điều kiện đo được. Việc nào có "Hỏi lão đại" thì **dừng và hỏi** trước.
- Luôn `python -X utf8` và `.venv` của dự án. Gõ lệnh bằng PowerShell. Ghi tệp tiếng Việt bằng công cụ Write/Edit hoặc script Python (không dùng `Set-Content -Encoding UTF8` của PowerShell 5.1 vì thêm BOM).
- Mã tiếng Anh, chú thích và thông báo cho người dùng tiếng Việt, chú thích đủ để người mới học Python đọc được.
- **Không thêm thư viện, không tải gì từ internet** (openpyxl, python-multipart đã có). Nếu thấy cần gói mới thì dừng và hỏi.
- Dữ liệu thử chỉ là dữ liệu giả; không đưa dữ liệu thật hay `data/` vào commit.
- Mọi route ghi mới phải: khai vào `AUDITED_WRITES` (`tests/test_001_audit.py`), có `include_in_schema=True`, không dùng `DELETE`, kiểm quyền bằng `require_permission` hoặc hàm kiểm quyền tương đương rồi kiểm nút thuộc đúng dự án.

## Giai đoạn 0 – Chuẩn bị

- [x] **T001 Đo mốc ban đầu.** Xác nhận đang ở nhánh `claude/002-du-an-ma-chi-phi`, `git status` sạch (ngoài các file spec và tasks của 002), chạy toàn bộ test.
  *Xong khi:* 115 test xanh làm mốc; ghi số vào ghi chú cuối file.
- [x] **T002 Ghi quyết định đã duyệt.** Thêm vào `docs/quyet-dinh.md` mục "26/11/2026: lão đại duyệt plan 002" (D1–D9 tóm tắt, A1–A6, Q17 đồng ý, Q18 dùng đề xuất); đổi trạng thái `plan.md` thành **đã duyệt 26/11/2026**.
  *Xong khi:* hai file khớp với spec đã sửa; commit riêng "Duyệt plan 002 và bổ sung spec".

## Giai đoạn A – Dữ liệu

- [x] **T003 `backend/cost_codes.py`.** Hằng số: `SOURCES` (BRAVO, CONG_TRUONG, MA_CU, KHAC kèm tên hiển thị), `UNITS` (m, m2, m3, kg, tấn, cái, bộ, ca, giờ, công, tháng, trọn gói), `PROJECT_STATUSES` (`BAN_GIAO`, `LAP_NGAN_SACH`, `LAP_KE_HOACH`, `THUC_HIEN`), dải mã cấp 1 (10–80), độ dài tối đa (mã dự án 20, mã nút 30, mã nguồn 50), giới hạn tệp (10 MB, 100 MB giải nén, 5.000 dòng), `MAX_LEVEL = 4`.
  *Xong khi:* import được; có chú thích cách thêm một nguồn hoặc đơn vị.
- [x] **T004 `backend/models/cost_code.py` và mở rộng `models/project.py`.** `Project` thêm cột mục 3.1 của plan (`location`, `investor`, `start_date`, `end_date`, `pm_user_id`, `period1_start`, `threshold5_bp`, `threshold6_bp`, `ncr_explain_days`, `status`, `code_key`). Mô hình `CostCodeTemplate`, `TemplateCodeDepartment`, `ProjectCostCode`, `ProjectCodeDepartment`, `CodeMapping` theo mục 3.2 (chỉ mục duy nhất `code_key`, chỉ mục duy nhất từng phần của ánh xạ có cả `sqlite_where` và `postgresql_where`, chỉ mục thường ở `parent_id`). Đăng ký trong `models/__init__.py`.
  *Xong khi:* import được, không lỗi vòng nhập.
- [x] **T005 Migration `0005_du_an_ma_chi_phi` và dữ liệu khởi tạo.** Thêm cột bằng chế độ `batch`; điền `code_key = lower(code)` và mặc định cho dòng dự án có sẵn; tạo 5 bảng; seed 8 nút cấp 1 và phòng mặc định theo bảng ở plan mục 3.2 (tra phòng theo `code`, thiếu phòng thì bỏ qua dòng gắn đó).
  *Test* (`tests/test_002_migration.py`): `test_migration_matches_models` (kế thừa từ test 001, phải xanh với bảng mới); `test_seed_catalog` (đúng 8 nút cấp 1, code 30 gắn VT, code 80 không phòng); `test_migration_downgrade_upgrade` (lên, xuống 0004, lên lại không lỗi).
  *Xong khi:* ba test xanh; `scripts\migrate.bat` nâng được CSDL phát triển lên 0005 mà không mất dữ liệu cũ.
- [x] **T006 Fixture trong `tests/conftest.py`.** `make_template(db, code, name, parent=None, depts=())`, `make_tree(db, project, spec)` dựng cây dự án nhanh từ một mô tả lồng nhau, `make_pm(project)`; đảm bảo vẫn không đọc `.env` thật.
  *Xong khi:* một test mẫu dùng đủ các fixture mới chạy xanh.
- [x] **T007 Hoàn tất giai đoạn A.** Chạy toàn bộ test; cập nhật `docs/so-do-ky-thuat.md` (mô hình dữ liệu thêm bảng mới); commit A.
  *Xong khi:* test toàn bộ xanh; commit A đã tạo.

## Giai đoạn B – Lõi cây mã (hàm thuần, test dày)

- [x] **T008 `services/code_tree.py`: kiểm tra mã và cấp.** `validate_code`, `normalize_key`, kiểm cấp tối đa 4, dải cấp 1, gốc hợp lệ của cấp 2 (10–70) và cấp 4 (10–60), đơn vị tính chỉ cấp 3–4 và nằm trong `UNITS`. Dùng chung cho hai cây và nhập Excel; mọi thông báo lỗi lấy từ `messages.py` theo bảng ở plan mục 4.
  *Test* (`tests/test_002_codes.py`): TC4 `test_tc4_max_four_levels_and_unique_code` (nút cấp 5; mã trùng khác hoa thường; mã có dấu cách đầu cuối; mã quá 30 ký tự; cấp 1 ngoài dải bị từ chối, QT tích "cho phép" thì qua).
  *Xong khi:* test xanh; thông báo nêu cách sửa.
- [x] **T009 `services/code_tree.py`: phòng hiệu lực và lọc phạm vi.** `effective_departments(nodes, links)` (nút khai riêng thì dùng, không thì lấy của tổ tiên gần nhất có khai), `filter_by_scope(nodes, effective, scope)` trả nút trong phạm vi và tổ tiên với cờ `context_only` (`all_codes` thấy hết). Dùng `can_access_code` của 001, không viết lại luật.
  *Test:* TC7 (phần logic) `test_tc7_effective_departments_and_context_nodes`: kế thừa nhiều tầng, nút con khai riêng ghi đè, tổ tiên chỉ để hiện đường dẫn, nhánh khác không lộ.
  *Xong khi:* test xanh.
- [x] **T010 `services/code_usage.py`.** Sổ `register(name, fn)`, `usage_of(db, node) -> list[tuple[str, int]]`, `is_used(db, node)`. Tự đăng ký hai bộ đếm: ánh xạ đang dùng, nút con chưa xoá.
  *Test:* TC5 (phần logic) `test_tc5_usage_registry`: bộ đếm giả tính vào; bỏ đăng ký thì thôi.
  *Xong khi:* test xanh.
- [x] **T011 `services/code_tree.py`: sửa, chuyển, ngừng dùng nhánh.** `update_node` (nút đã dùng: không đổi mã, không đổi cha), `move_node` (chặn vòng lặp, vượt cấp 4, vào nhánh của chính nó; tính lại `level` cả nhánh), `set_active` (ngừng dùng ở nút gốc nhánh, `effective_active` đi lên tổ tiên; bật lại nút cha trả nhánh trở lại), `soft_delete_node` (chặn khi còn con hoặc đang dùng).
  *Test:* TC5 `test_tc5_used_code_is_locked`; TC15 `test_tc15_deactivate_branch`; TC16 `test_tc16_move_rules`.
  *Xong khi:* ba test xanh.
- [x] **T012 `services/code_tree.py`: `rollup` và `resolve_source_code`.** `rollup(nodes, leaf_values)` theo mục 4 của plan (số nguyên VND, nút vừa có giá trị vừa có con thì lỗi). `resolve_source_code(db, project_id, source, source_code)` trả nút, hoặc ném `AppError` có trường `suggest_mapping` (nguồn, mã nguồn) để giao diện hiện nút "Thêm vào ánh xạ".
  *Test:* TC11 `test_tc11_parent_total_equals_children` (cây 4 cấp, số lớn tới hàng chục tỷ, thêm nút con thì tổng cha tăng đúng, không dùng số thực); TC8 (phần logic) `test_tc8_resolve_source_code_unknown_suggests_mapping`.
  *Xong khi:* hai test xanh.
- [x] **T013 Hoàn tất giai đoạn B.** Chạy toàn bộ test; cập nhật `docs/huong-dan/04-lap-trinh-vien.md` (phần `rollup`, `resolve_source_code`, bộ đếm sử dụng); commit B.
  *Xong khi:* test toàn bộ xanh; commit B đã tạo.

## Giai đoạn C – Dự án, quyền, PM/SM

- [x] **T014 `permissions.py`: quyền danh mục chuẩn và phạm vi DT/KT/MH.** Thêm `catalog.edit` (QT, hoặc người thuộc P.CCM có vai trò TP/NV ở **ít nhất một** dự án); mở rộng `can()` cho quyền phạm vi `system` có `ccm_only_roles`; `get_scope()` coi DT, KT, MH là `all_codes` (A2, Q17). Cập nhật bảng so với spec 000 mục 7 (test đối chiếu quyền đã có từ 001 phải đỏ rồi xanh sau khi cập nhật cả hai).
  *Test* (`tests/test_002_projects.py`): TC18 (phần quyền) `test_tc18_catalog_permission` (QT và TP-CCM được; QS, PM/SM, TP phòng VT, TP phòng CCM chưa có vai trò TP nào đều bị từ chối); `test_scope_dt_kt_mh_see_all_codes` (và CT, TP, NV vẫn bị giới hạn); `test_001_permissions` cũ vẫn xanh (hồi quy).
  *Xong khi:* các test xanh.
- [x] **T015 `GET /api/auth/me` thêm `can_edit_catalog`.** Dùng cho menu.
  *Test:* `test_me_exposes_can_edit_catalog` cho bốn kiểu người dùng.
  *Xong khi:* test xanh.
- [x] **T016 `services/projects.py`: kiểm tra dữ liệu dự án.** Chuẩn hoá và kiểm mã dự án (hoa, `A-Z 0-9 - _ .`, 2–20 ký tự, không phân biệt hoa thường, trùng cả dự án đang ở thùng rác), tên bắt buộc, ngày kết thúc không trước ngày bắt đầu, `period1_start` là thứ Hai, ngưỡng 0–10000 phần vạn (đổi qua lại với số thập phân 2 chữ số bằng `decimal`, không dùng số thực), hạn NCR 1–90. Thông báo nêu **tên trường**.
  *Test:* TC1 `test_tc1_project_validation` (đủ các trường hợp ở bảng plan mục 12, kể cả "hn-01" với "HN-01").
  *Xong khi:* test xanh.
- [x] **T017 `services/projects.py`: tạo dự án, sửa, đặt PM/SM, khung chuyển trạng thái.** `create_project` (một giao dịch: kiểm → tạo `BAN_GIAO` → gán vai trò PM nếu có → ghi nhật ký; **việc sao cây mã thêm ở T024**), `update_project` (khoá lạc quan `version`, không nhận `code` và `status`), `set_pm` (người đang hoạt động; gán vai trò `PM` cùng giao dịch; **không gỡ PM cũ**), `transition()` với bảng chuyển hợp lệ theo spec 000 mục 8 (không route nào gọi), `register_period_guard`, chặn đổi `period1_start` khi guard báo đã có kỳ chốt.
  *Test:* TC14 `test_tc14_set_pm_assigns_role`; TC-G12 `test_tc_g12_project_edit_conflict`; `test_period_guard_blocks_period1_change`; `test_no_api_accepts_status` (quét OpenAPI không có trường `status` trong mọi body); TC2 (phần trạng thái và quyền tạo) `test_tc2_new_project_is_handover_and_only_admin_creates`.
  *Xong khi:* các test xanh.
- [x] **T018 Route dự án.** Mở rộng `routes/projects.py`: `POST /projects`, `PATCH /projects/{id}`, `POST /projects/{id}/pm`, `GET /projects/{id}` trả thêm trường mới và `permissions {edit, set_pm, edit_codes}`; `GET /users/lookup?q=` (chỉ id, tên, email người đang hoạt động, cho QT). Cập nhật `project_out`.
  *Test:* các test T016–T017 gọi qua HTTP; `test_every_api_requires_login` (TC-G2) và `test_every_write_records_audit` (TC-G8, khai `AUDITED_WRITES`) vẫn xanh; PM sửa được dự án mình nhưng không đặt được PM/SM, không sửa được dự án khác (404).
  *Xong khi:* các test xanh.
- [x] **T019 Việc chờ tôi: "Dự án chưa có PM/SM".** Một `InboxProvider` cho QT.
  *Test:* `test_inbox_project_without_pm_for_admin_only` (TC14 của 001 vẫn xanh).
  *Xong khi:* test xanh.
- [x] **T020 Hoàn tất giai đoạn C.** Chạy toàn bộ test; cập nhật `docs/huong-dan/02-quan-tri-nguoi-dung.md` (đặt PM/SM ở hai nơi, ghi chú không tự gỡ PM cũ) và `docs/ra-soat-001.md` nếu `get_scope` đổi; commit C.
  *Xong khi:* test toàn bộ xanh; commit C đã tạo.

## Giai đoạn D – Danh mục chuẩn và cây mã dự án

- [x] **T021 `services/catalog.py` và route danh mục chuẩn.** Tạo, sửa, ngừng dùng, bật lại, vào thùng rác, gắn phòng mặc định (`PUT .../departments`), đọc cây (kèm `include_inactive`). Đăng ký `TrashType("catalog_code", ...)` (khôi phục: `catalog.edit`). Mỗi thao tác ghi nhật ký.
  *Test* (`tests/test_002_templates.py`): TC18 `test_tc18_catalog_routes_permission` (qua HTTP); `test_catalog_crud_and_audit`; TC17 (phần chuẩn) `test_tc17_catalog_trash_keeps_code_reserved`; `test_catalog_optimistic_lock`.
  *Xong khi:* các test xanh.
- [x] **T022 Sao cây mã khi tạo dự án.** *(mã và test TC2, TC3 đã viết ở giai đoạn C; còn đo thời gian cây 3.000 nút)* Hoàn tất `create_project`: nhận `template_root_ids` (mặc định mọi nút cấp 1 đang dùng), sao các nút **đang dùng** của nhánh được chọn theo lô, giữ cấp, cha, đơn vị, thứ tự, sao phòng mặc định thành phòng khai riêng, ghi `source_template_id`; nhật ký ghi danh sách nhánh được sao.
  *Test:* TC2 `test_tc2_new_project_has_tree_copy` (số nút, phòng được sao, nút ngừng dùng không sao); TC3 `test_tc3_catalog_change_does_not_touch_existing_project` (sửa tên, mã, ngừng dùng, thêm nút ở chuẩn rồi so sánh nguyên cây dự án trước và sau).
  *Xong khi:* hai test xanh; cây 3.000 nút sao dưới một giây (đo, ghi vào ghi chú).
- [x] **T023 Route cây mã dự án.** `GET /projects/{id}/cost-codes` (lọc phạm vi ở máy chủ bằng T009, trả `context_only`), `POST`, `PATCH`, `deactivate`, `activate`, `trash`, `PUT .../{cid}/departments`, `GET .../pickable` (chỉ nút đang dùng thật và trong phạm vi). Mỗi route kiểm nút thuộc đúng dự án trong đường dẫn. Đăng ký `TrashType("project_code", ...)` (khôi phục: `codes.edit`, bộ đếm sử dụng từ T010).
  *Test* (`tests/test_002_codes.py`): TC7 `test_tc7_department_scope_end_to_end` (đúng như bảng plan mục 12, **kiểm đầu cuối TC8 của 001**); TC6 `test_tc6_inactive_code_hidden_for_new_entries`; TC17 `test_tc17_trash_and_restore_code`; TC5 `test_tc5_used_code_is_locked_via_api` (bộ đếm giả); TC-G12 `test_tc_g12_code_edit_conflict`; `test_code_of_other_project_is_404`; `test_codes_edit_permission` (QT, QS, TP-CCM được; PM/SM, TP phòng VT bị 403).
  *Xong khi:* các test xanh; `test_every_api_requires_login` và `test_every_write_records_audit` vẫn xanh.
- [x] **T024 Hiệu năng cây lớn.** Test với 3.000 nút: `GET cost-codes` trả dưới 1 giây trên máy phát triển (không dựng lại từng nút bằng truy vấn riêng).
  *Test:* `test_large_tree_performance` (đánh dấu ngưỡng rộng để không đỏ vì máy chậm; ghi thời gian đo được).
  *Xong khi:* test xanh; thời gian ghi vào ghi chú cuối file.
- [x] **T025 Hoàn tất giai đoạn D.** Chạy toàn bộ test; cập nhật `docs/huong-dan/04-lap-trinh-vien.md` (thêm bộ đếm sử dụng, cách thêm nút seed); commit D.
  *Xong khi:* test toàn bộ xanh; commit D đã tạo.

## Giai đoạn E – Ánh xạ và nhập Excel

- [x] **T026 `services/code_mappings.py` và route ánh xạ.** Thêm, sửa, gỡ (`deleted_at`), đọc (lọc theo phạm vi của nút đích và theo nguồn), `GET /code-mapping-sources`. Chỉ mục duy nhất từng phần bắt trùng; lỗi trùng báo rõ mã nguồn đang trỏ tới nút nào (nếu nút đó trong phạm vi người xem).
  *Test* (`tests/test_002_mappings.py`): TC8 `test_tc8_mapping_resolves_or_suggests` (qua HTTP, lỗi có `suggest_mapping`); TC9 `test_tc9_one_source_code_one_node` (hai nút cho một mã nguồn bị từ chối; hai mã nguồn cùng nút được; gỡ rồi thêm lại được; khác hoa thường vẫn coi là trùng); `test_mapping_permissions_and_scope`.
  *Xong khi:* các test xanh.
- [x] **T027 `services/excel_import.py`: khung và giới hạn an toàn.** Đọc tệp từ bộ nhớ (từng phần, dừng khi quá 10 MB), kiểm đuôi `.xlsx` **và** chữ ký ZIP `PK`, từ chối `.xlsm`/`.xls`, kiểm tổng dung lượng giải nén ≤ 100 MB bằng `zipfile` **trước** khi mở bằng openpyxl `read_only=True, data_only=True`, tối đa 5.000 dòng dữ liệu, tính SHA-256, không ghi đĩa, không đưa nội dung dòng vào log. Khung nhận bảng khai cột và hàm kiểm từng dòng; trả `{rows_read, errors[{row, column, message}], sha256, can_commit}`.
  *Test* (`tests/test_002_import.py`): TC13 `test_tc13_excel_upload_limits` (tệp `.xls` đổi đuôi, tệp quá 10 MB, tệp ZIP phình to dựng bằng `zipfile` trong test, 5.001 dòng, tệp hỏng; mỗi trường hợp thông báo nêu cách sửa; không có tệp tạm trong thư mục tạm sau khi chạy).
  *Xong khi:* test xanh.
- [x] **T028 Ba loại tệp và tệp mẫu.** `catalog_tree`, `project_tree`, `mappings` với cột tạm ở plan mục 6 và các kiểm bắt buộc theo dòng (mã trùng trong tệp và với cây hiện có, cha không tồn tại hoặc đứng sau con, vòng lặp, quá 4 cấp, mã cấp 1 ngoài dải, mã trống, tên rỗng, đơn vị lạ, mã phòng lạ; ánh xạ: nguồn lạ, trùng, nút đích không có). Sắp theo độ sâu để cha đứng sau con vẫn nhập được. Commit ghi **tất cả trong một giao dịch**. `GET /api/cost-codes/import-template?kind=` sinh tệp mẫu bằng openpyxl.
  *Test:* TC10 `test_tc10_excel_import_all_or_nothing` (tệp lỗi: đủ lỗi theo dòng, commit bị từ chối, CSDL không đổi dòng nào; sửa tệp thì ghi đủ; sai `expected_sha256` bị từ chối; có mục nhật ký lô nhập gồm tên tệp, SHA-256, số dòng, **không** chứa nội dung dòng); TC4 (phần Excel) `test_tc4_excel_import_rejects_level_5`; `test_import_template_roundtrip` (tệp mẫu tải về rồi nhập lại thì không lỗi); `test_import_permissions` (danh mục chuẩn: chỉ `catalog.edit`; cây dự án và ánh xạ: `codes.edit`).
  *Xong khi:* các test xanh.
- [x] **T029 Route nhập Excel.** `POST /cost-code-catalog/import`, `POST /projects/{id}/cost-codes/import`, `POST /projects/{id}/code-mappings/import` (multipart `file`, `mode`, `expected_sha256`).
  *Test:* các test T027–T028 qua HTTP; TC-G2, TC-G8 vẫn xanh.
  *Xong khi:* các test xanh.
- [x] **T030 Hoàn tất giai đoạn E.** Chạy toàn bộ test; **rà soát bảo mật phần tải tệp** (đường dẫn tên tệp, công thức, ZIP, quyền, CSRF của multipart) và ghi kết quả vào `docs/ra-soat-002.md` (mục tải tệp; phần giao diện thêm ở T040); commit E.
  *Xong khi:* test toàn bộ xanh; commit E đã tạo.

## Giai đoạn F – Giao diện

Trước khi viết form, nạp skill `ui-controls`; chữ viết theo `design:ux-copy`; token và bố cục theo `.claude/rules/giao-dien-azb.md`; không hộp thoại gốc; địa chỉ là đường dẫn thật.

- [x] **T031 `texts.js`, menu, `me`.** Thêm mọi chuỗi mới (nhãn, lỗi, trạng thái rỗng, hộp xác nhận); menu: "Dự án", trong dự án đang chọn "Thông tin dự án", "Mã chi phí", "Ánh xạ mã"; mục quản trị "Danh mục mã chuẩn" chỉ hiện khi `can_edit_catalog`; thêm tuyến vào `ROUTES` của `shell.js`.
  *Xong khi:* menu hiện đúng theo quyền với bốn kiểu người dùng (kiểm tay ở T040); `test_all_text_keys_used_exist` xanh.
- [x] **T032 `ui/tree.js`.** Thành phần cây: `role="tree"`, `treeitem`, `aria-level`, `aria-expanded`, mũi tên ↑ ↓ ← →, Home/End, Enter; thu mở nhánh; ô tìm không dấu; nút bị ngừng dùng và nút `context_only` có chữ và biểu tượng riêng (không chỉ màu); ở 375px cấp 3–4 không thụt thêm, hiện đường dẫn "30 › 30.01" ở dòng phụ. Dựng DOM bằng `h()`, **không `innerHTML`**.
  *Test:* `tests/js/tree.test.mjs` cho phần logic thuần (sắp xếp, lọc, đường dẫn, thu mở); quét tĩnh của 001 vẫn xanh.
  *Xong khi:* test xanh.
- [x] **T033 Trang `/du-an` và `/du-an/thong-tin`.** Danh sách dự án; hộp thoại "Tạo dự án" ba bước (thông tin → PM/SM và kỳ → chọn nhánh mã sao chép) chỉ QT thấy; trang thông tin: sửa theo `permissions`, mã dự án chỉ đọc kèm chú thích, ngày dùng ô ngày tuỳ biến (cảnh báo nếu không phải thứ Hai), ngưỡng nhập số thập phân, lỗi 409 giữ nội dung đang gõ, cảnh báo "Chưa có PM/SM".
  *Xong khi:* kiểm tay bằng trình duyệt trong app, thao tác tạo, sửa, đặt PM/SM chạy đúng với CSDL phát triển (dữ liệu giả).
- [x] **T034 Trang `/du-an/ma-chi-phi`.** Cây mã + bảng chi tiết nút (tên, phòng hiệu lực và khai riêng, nút con, ánh xạ trỏ vào); thêm, sửa, chuyển nhánh, ngừng dùng, vào thùng rác bằng hộp thoại (`confirmBox` có `await`, `danger` cho xoá); hộp tích chọn phòng với nhãn "để trống = kế thừa từ nút cha"; nút chỉ hiện khi `permissions.edit_codes`; nút đã dùng thì ô mã và nút chuyển bị khoá kèm lý do.
  *Xong khi:* kiểm tay các thao tác trên cây dữ liệu giả có 3 cấp và đủ bốn kiểu người dùng (QT, QS, TP phòng VT, người phòng CCM) đúng phạm vi.
- [x] **T035 Trang `/du-an/anh-xa-ma` và `/quan-tri/danh-muc-ma`.** Bảng ánh xạ (lọc theo nguồn, tìm, thêm, sửa, gỡ); trang danh mục chuẩn dùng lại thành phần cây kèm chú thích "Sửa ở đây không đổi dự án đã tạo".
  *Xong khi:* kiểm tay; trang danh mục chuẩn không mở được với người không có quyền (menu ẩn, vào thẳng địa chỉ thấy trạng thái "không có quyền").
- [x] **T036 Hộp thoại nhập Excel.** Ba bước (chọn tệp bằng `filepicker` → xem trước và bảng lỗi theo dòng → xác nhận), nút "Nhập n mã" vô hiệu khi còn lỗi kèm ghi chú, "Tải tệp mẫu", gửi lại đúng tệp ở bước xác nhận, báo "tệp đã đổi" khi máy chủ từ chối mã băm.
  *Xong khi:* kiểm tay với tệp mẫu tải về (nhập được), tệp có lỗi (không ghi gì), tệp sai loại.
- [x] **T037 Quét tĩnh và tăng `?v=`.** Cập nhật `test_002_static_ui.py` (không hộp thoại gốc, mọi hộp thoại được `await`, không URL ngoài, mọi tệp tham chiếu tồn tại, mọi `import` giải được, không `innerHTML` với dữ liệu người dùng trong các trang mới); tăng `?v=` ở HTML.
  *Xong khi:* toàn bộ test xanh.
- [x] **T038 Hoàn tất giai đoạn F.** Chạy toàn bộ test; cập nhật `.claude/rules/giao-dien-azb.md` nếu có quy ước mới (thành phần cây); commit F.
  *Xong khi:* test toàn bộ xanh; commit F đã tạo.

## Giai đoạn G – Hoàn thiện và nghiệm thu

- [x] **T039 Kiểm 375px và trợ năng.** Dùng skill `mobile-check` cho 5 trang mới và các hộp thoại (tạo dự án, nhập Excel, sửa nút): không tràn ngang, nút ≥ 44 px, cây dùng được bằng bàn phím, tiêu điểm đúng, tương phản đạt. Chạy `design:accessibility-review` cho cây và hộp tích phòng. Ghi kết quả vào `docs/kiem-tra-375px.md` và `docs/ra-soat-002.md`; sửa lỗi tìm thấy rồi kiểm lại.
  *Xong khi:* bảng kết quả đủ trang; lỗi tìm thấy đã sửa hoặc ghi rõ lý do chưa sửa.
- [x] **T040 Chụp màn hình.** Dựng dữ liệu giả (dự án, cây mã 3 cấp, ánh xạ, người dùng bốn kiểu) trong CSDL phát triển; chụp các trang chính ở khổ máy tính và 375px vào `docs/huong-dan/anh/`.
  *Xong khi:* ảnh đủ để minh hoạ hướng dẫn 05, 06; không có dữ liệu thật trong ảnh.
- [x] **T041 Bộ hướng dẫn.** Viết `docs/huong-dan/05-du-an-va-ma-chi-phi.md` và `06-nhap-excel-ma-chi-phi.md` (ghi rõ **cột tạm** cho tới khi có file mẫu); cập nhật `03-cai-dat-may-chu.md` (migrate lên 0005, giới hạn tải tệp), `04-lap-trinh-vien.md` (thêm nguồn ánh xạ, đơn vị tính, bộ đếm sử dụng, `rollup`, `resolve_source_code`), `docs/lo-trinh.md`.
  *Xong khi:* mọi bước trong hướng dẫn làm theo được trên CSDL phát triển.
- [x] **T042 Bảng nghiệm thu `specs/002-du-an-ma-chi-phi/nghiem-thu.md`.** Đối chiếu từng TC1–TC18 và TC chung kế thừa với test và kiểm tay (đạt, một phần, chưa kiểm), kèm mục **"chưa kiểm hoặc chưa làm"** nêu thật: PostgreSQL (chỉ mục từng phần), cột Excel tạm, điện thoại thật, test trình duyệt tự động. Cập nhật `specs/001-nen-tang/nghiem-thu.md`: dòng TC8 đổi thành "kiểm đầu cuối ở 002 TC7" kèm tên test.
  *Xong khi:* mọi TC đều có dòng; không dòng nào ghi "đạt" mà không có test hoặc ghi chép kiểm tay.
- [x] **T043 Cập nhật tài liệu chung.** `README.md` (trạng thái, mục hướng dẫn), `CLAUDE.md` (trạng thái, cấu trúc `backend/`), `specs/README.md`, `docs/quyet-dinh.md` (quyết định làm trong lúc thực hiện nếu có), `docs/so-do-ky-thuat.md`, `.env.example` (chỉ nếu có biến mới; dự kiến không có).
  *Xong khi:* không hai nơi nào nói ngược nhau; tìm "plan 002 chờ" không còn.
- [x] **T044 Chạy toàn bộ test lần cuối và commit G.** `scripts\test.bat` và `node --test "tests/js/*.test.mjs"`; `git status` chỉ có file liên quan; commit G trên nhánh.
  *Xong khi:* test toàn bộ xanh; commit G đã tạo.
- [ ] **T045 Gửi ảnh và bảng nghiệm thu cho lão đại.** Gửi các ảnh chính và tóm tắt `nghiem-thu.md`, **dừng chờ lão đại xem**.
  *Xong khi:* lão đại phản hồi; việc cần sửa quay về giai đoạn tương ứng.
- [ ] **T046 Gộp.** Chỉ sau khi lão đại duyệt: `commit-merge` vào `main` ở thư mục chính (ưu tiên `--ff-only`), chạy lại toàn bộ test trên `main`, cập nhật trạng thái trong tài liệu. Không `push`; xoá nhánh nếu lão đại yêu cầu.
  *Xong khi:* `main` có commit của 002 và test toàn bộ xanh trên `main`.

## Phụ thuộc giữa các việc
A (T003–T007) → B (T008–T013) → C (T014–T020) → D (T021–T025) → E (T026–T030) → F (T031–T038) → G (T039–T046). Trong cùng giai đoạn làm theo thứ tự số, trừ T014 và T015 có thể làm trước T008 nếu cần.

## Việc cần lão đại tham gia
T002 (đọc ghi chú quyết định) · T040–T045 (xem ảnh và bảng nghiệm thu) · T046 (cho gộp `main`). **Khi lão đại gửi file mẫu vào `docs/mau/`** (Q4), em dừng và làm thêm một việc "đổi cột Excel theo mẫu" (sửa bảng khai cột ở T028, tệp mẫu, hướng dẫn 06) rồi tiếp tục.

## Ngoài danh sách này (không làm ở 002)
Hợp đồng và BOQ (003), ngân sách (004), kế hoạch (005), thực tế và kỳ (006), báo cáo và NCR (007), điều chỉnh (008); API đồng bộ lại dự án với danh mục chuẩn; kết nối Keycloak (chờ lão đại trả lời ba điểm đã hỏi); PostgreSQL thật.

## Ghi chú thực hiện
- **T001:** mốc 115 test xanh (26/11/2026). Sau giai đoạn A: 118 test.
- **Giai đoạn A:** quan hệ phòng–nút dùng cùng kiểu với `user_departments` (duy nhất theo cặp, bỏ = đặt `removed_at`, thêm lại thì bỏ `removed_at`), không dùng chỉ mục từng phần như plan mục 3.2 ghi; chỉ ánh xạ mã mới dùng chỉ mục duy nhất từng phần.
- **Giai đoạn B:** mã được `strip` tự động (không từ chối khoảng trắng đầu cuối) vì thân thiện hơn khi nhập Excel; mã rỗng, quá 30 ký tự hoặc có ký tự điều khiển vẫn bị từ chối. Mã cấp 1 là số 71 đến 80 không có con cấp 2 (đúng spec "cấp 2 dưới code 10–70"); gốc ngoài dải 10–80 do QT cho phép thì không bị hạn chế cấp 2 và cấp 4. Ánh xạ và nút con chỉ chặn **xoá** (`DELETE_BLOCKERS`), không coi là "số liệu" khoá đổi mã.
- **Giai đoạn C:** việc sao cây mã làm luôn ở `create_project` (làm sớm hơn T022). `AppError` thêm trường `extra` (cho `suggest_mapping`). Fixture `inbox_providers` giờ bắt đầu từ sổ trống để nhà cung cấp thật không lẫn vào số đếm của test 001. Đường dẫn gợi ý người là `/api/user-lookup` (không dùng `/users/lookup` vì trùng mẫu `/users/{user_id}`).
- **Giai đoạn D:** thùng rác mở rộng hai chỗ: `restore_guard` (không khôi phục nút con khi nút cha còn trong thùng rác) và quyền khôi phục loại không thuộc dự án bằng hành động phạm vi hệ thống (`catalog.edit`); `GET /api/trash` không cần chọn dự án với người sửa danh mục chuẩn. **Đo T022/T024 (26/11/2026, máy phát triển):** đọc cây 3.110 nút 0,1–0,3 s; tạo dự án sao 3.018 nút 0,3–0,5 s.
- **Giai đoạn E:** nhập Excel ghi hàng loạt không qua `create_node`/`add_mapping` từng dòng (sẽ đọc lại cả cây mỗi dòng, chậm); kiểm đã làm ở bước xem trước và chạy lại ở bước nhập, rồi ghi một lượt kèm nhật ký từng nút. Đo: nhập 3.000 dòng (xem trước + ghi) 1,2 s. Tệp nhập hai lần phải **cùng một tệp** (openpyxl ghi thời gian tạo vào tệp nên hai lần ghi ra hai mã băm khác nhau); giao diện giữ đối tượng `File` nên không ảnh hưởng.
- **Giai đoạn F:** hộp thoại tạo dự án làm **một hộp thoại có ba mục cuộn được** (thông tin, PM/SM và kỳ, mã sao chép) thay vì ba bước chuyển trang, vì đơn giản hơn cho bàn phím và trình đọc màn hình, không đổi hành vi. Thêm `units` vào danh sách cây mã (để ô chọn đơn vị tính không chép danh sách vào JS). Thêm `api.put` và `api.upload` ở `api.js`. Đã sửa hai lỗi tìm thấy khi xem trên trình duyệt: ô chọn dự án không cập nhật khi vào bằng `?project=` (sửa ở `shell.js`), và nút nhập Excel ghi "Nhập 0 dòng" khi tệp rỗng. Kiểm tay 375px bằng script: 5 trang và 6 hộp thoại không tràn ngang, không điều khiển nào dưới 44 px, hộp thoại vừa màn hình; kiểm bàn phím cây (mũi tên, Home, End, Enter) chạy đúng.
- **Giai đoạn G:** 218 test xanh. Ảnh chụp lấy từ trình duyệt của ứng dụng (dữ liệu thử), lưu ở `docs/huong-dan/anh/`. **T045 và T046 chờ lão đại**: xem ảnh và bảng nghiệm thu, rồi cho gộp `main`.
- *(điền tiếp khi làm: các việc làm thêm hoặc lệch so với danh sách và lý do)*
