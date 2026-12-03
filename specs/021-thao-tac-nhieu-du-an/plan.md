# 021 – Plan: thao tác nhiều dự án một lần

- Ngày lập: 03/12/2026 · Trạng thái: **đã duyệt 03/12/2026** (spec đã duyệt cùng ngày); `tasks.md` đã viết, chờ duyệt · Phụ thuộc: 003–008, 010, 011
- Plan nói **làm thế nào**; cái gì và vì sao ở `spec.md`. Kiến trúc chung: `specs/001-nen-tang/plan.md`.

## 1. Nguyên tắc thiết kế (rút từ mã hiện có)
1. **Không viết lại nghiệp vụ.** Mọi kiểm tra ghi (kỳ chốt, code lá của Rev hiệu lực, nguồn tính chi phí, trạng thái dự án) đã nằm ở `services/b3.py` và `cost_spec()` ở `routes/b3.py`. Việc B và C **gọi lại đúng các hàm đó theo từng dự án**, không chép quy tắc sang chỗ mới. Việc A **gọi lại hàm liệt kê của từng bước** nên tổng và phạm vi code của phòng luôn khớp màn dự án đơn.
2. **Quyền tính từng dự án** bằng `can(access, action, project_id)` đã có (`permissions.py`). **Không thêm khoá vào `PERMISSIONS`.** Dự án không thấy thì coi như không tồn tại (cùng lý do `require_project_visible` trả 404): lỗi của dự án người dùng không thấy và dự án không có thật **cùng một câu**, không lộ sự tồn tại.
3. **Phân trang theo dự án bằng con trỏ** (không `offset`): dự án sắp theo mã, con trỏ là `after=<mã dự án cuối>`. Không nạp dòng của mọi dự án một lúc.
4. Một mô-đun mới cho cả ba việc, không đụng route cũ: `backend/routes/cross.py` (tiền tố `/api/cross`), `backend/services/cross_view.py`, `backend/services/cross_cost.py`.

## 2. Mô hình dữ liệu và migration
Việc A không cần bảng mới. Việc B cần "lô nhập chung" gom các lô con (spec mục 4.6), nên **migration `0025_lo_nhap_nhieu_du_an`** (không import mã ứng dụng, theo `co-so-du-lieu.md`):

| Thay đổi | Nội dung |
|---|---|
| Bảng `import_groups` | `id`, `kind` (`cost`), `source`, `filename`, `sha256`, `stored_name` (tệp gốc lưu **một lần**), `rows`, `project_count`, cột chuẩn của `BaseEntity` (người tạo/sửa, thời điểm, xoá mềm) |
| Cột `import_batches.group_id` | khoá ngoại nullable tới `import_groups.id`, có chỉ mục. Lô nhập từng dự án (cũ) để trống |
| Lô con | mỗi dự án một `ImportBatch` (`kind="cost"`, `sha256` của **cả tệp**, `rows` = số dòng của dự án đó, `group_id`); nhờ `sha256` cả tệp, cảnh báo "đã nhập" ở `imports_common.run` và ở nhập một dự án vẫn bắt đúng |

Model thêm ở `backend/models/b0.py` cạnh `ImportBatch`, export ở `models/__init__.py`. Test `test_schema_check.py` đã giữ cơ chế tự nâng cấp; thêm một test migration chạy được trên CSDL đã có dữ liệu.

## 3. Việc A – Xem gộp theo bước

### 3.1 API
`GET /api/cross/{step}` với `step` ∈ `b0 b1 b2 b3 b4 ncr b5 b6 b7`.

| Tham số | Ý nghĩa |
|---|---|
| `after` | con trỏ mã dự án (rỗng = từ đầu) |
| `limit` | số **nhóm dự án** mỗi trang, mặc định 20, tối đa 50 |
| `q` | tìm theo mã/tên dự án (so không dấu, không phân biệt hoa thường, dùng `excel_import._fold`) |
| `projects` | danh sách id dự án (lọc nhiều) |
| `status` | trạng thái của **dòng** (theo từng bước, mục 3.2) |
| `date_from`, `date_to` | khoảng ngày của dòng (hoặc kỳ ở B3/B4) |
| `include_closed` | gồm dự án `DONG`, mặc định `false` |
| `view` | chỉ B3: `periods` (mặc định) hoặc `lines` |

Trả về:
```
{ "columns": [{"key","kind"}],            # kind: text | money | date | badge | level | number
  "groups": [{ "project_id","code","name","status","status_name",
               "total": int|null, "count": int,
               "rows": [{"key","cells":{...},"link":{"path","query"}}], "more": int }],
  "next_after": "<mã>" | null, "today": "dd/mm/yyyy ISO" }
```
- Cột `total` của nhóm do từng bước khai (spec 3.2); `null` khi người xem không có quyền xem số đó → **máy chủ không đưa số** (TC1).
- `more` > 0 khi nhóm có hơn 50 dòng con (B3 `lines`): giao diện hiện "Xem tiếp trong dự án", không nạp thêm.
- Duyệt dự án theo mã từ `after`; với mỗi dự án chỉ giữ nhóm **có ít nhất một dòng khớp bộ lọc**, dừng khi đủ `limit` nhóm. Vì thế bộ lọc ở mức dòng không làm trang thưa và không sót/lặp dự án (TC3).

### 3.2 Nguồn từng bước (gọi lại, không tính lại)
`cross_view.py` có bảng `PROVIDERS = {step: fn(db, project, access, filters) -> GroupData | None}`; mỗi provider **đầu tiên kiểm** `step_access_of(access, project.id)` (`services/projects.py`, đã dùng cho đường ray) rồi gọi hàm của bước:

| Bước | Hàm tái dùng | Ghi chú phạm vi/quyền |
|---|---|---|
| b0 | `b0svc.get_contract`, tình trạng `Handover` | tổng = giá trị hợp đồng, chỉ khi `can(contract_value.view)` |
| b1 | danh sách Rev + `b1.total_of`/`line_values` | gồm Rev **sinh từ B5** (không có bước phòng xác nhận): hiện đúng trạng thái, không hiện "chờ" |
| b2 | danh sách `PlanVersion` (v1, v2+) | tổng kế hoạch của phiên bản hiệu lực |
| b3 `periods` | `b3.periods_overview` (kỳ, mở/chốt) + tổng AC từ `counted_sums` | người theo phòng chỉ cộng code của phòng mình (cùng `_visible`) |
| b3 `lines` | `b3.list_lines` (đã lọc theo phạm vi code, nguồn tính, kỳ) | tối đa 50 dòng/nhóm |
| b4 | `closed_reports` + `level_of` (cùng cách `portfolio`) | chỉ khi `reports.view` và phạm vi code đủ (`get_scope().all_codes`), giống `portfolio` |
| ncr | `_ncrs` của B4 | tổng = số NCR mở, đánh dấu quá hạn theo `clock.today()` |
| b5 | `b5.list_view` | tổng chênh = các phiếu đã duyệt |
| b6 | danh sách `PlanVersion` loại điều chỉnh | – |
| b7 | `b7.overview` | tổng = lãi thực tế, chỉ khi `can(profit.view)` |

Provider trả `None` khi người dùng không có quyền xem bước ở dự án đó → dự án **không vào danh sách** (không hiện nhóm rỗng "bị chặn"). Lỗi ở **một** dự án (ví dụ dữ liệu hỏng) không làm sập cả trang: bắt ở vòng lặp, ghi log kèm mã lỗi `E-…` (`errors.py`) và bỏ qua nhóm đó, trả cờ `skipped` để giao diện báo "Một số dự án chưa tải được".

### 3.3 Giao diện
- Hàm vào chung `ui/scope-toggle.js`: `scopeMode(step)` đọc `localStorage` `ccm.xscope.<bước>` (`self` | `all`, mặc định `self`), `scopeToggle(step, onChange)` vẽ thanh chọn kiểu segmented đã có ở khối tiến độ (`.pc-seg`). Mỗi trang `pages/b0.js … b7.js`, `ncr.js` thêm **đúng hai dòng** ở đầu `render()`: nếu `scopeMode === "all"` trả về `crossPage(step)` (đứng **trước** nhánh "chưa chọn dự án", vì chế độ này không cần dự án đang chọn).
- `ui/cross-view.js` dựng nhóm: nút dòng nhóm `aria-expanded` (không dùng `<details>` để mở/thu có hoạt cảnh nhẹ và nhớ trạng thái), dòng con là bảng (`dataTable` có sẵn cho đầu bảng, ô). Tổng tiền dùng `moneyWords()` + `title` số đầy đủ. Nút **Mở hết / Thu hết**, nút **Xem tiếp** nạp trang kế (`next_after`), không cuộn vô hạn tự động.
- Thanh lọc: hộp tìm, ô chọn nhiều dự án (`ui/select.js`), ô trạng thái, khoảng ngày (`ui/datepicker.js`), công tắc "Gồm dự án đã đóng". Theo skill `ui-controls`: không control gốc.
- Bấm dòng: `setProject(id)` rồi `navigate()` tới `link` của dòng; đồng thời đặt `scopeMode(step)` = `self` để vào đúng màn dự án (spec 3.1).
- Trạng thái: đang tải (`loadingState`), rỗng (`emptyState` có nút "Bỏ lọc"), lỗi (`errorState` có thử lại), cờ `skipped`. Điện thoại 375px: nhóm thành thẻ dọc, dòng con là danh sách `dl`, nút ≥ 44px.
- Điểm nhấn duy nhất: thanh tổng ở dòng nhóm (số lớn, tên dự án); phần còn lại yên tĩnh. Dùng token và lớp `.panel`, `.cb-btn` có sẵn; CSS mới tiền tố `.xv-*` ở cuối `components.css`. Không thêm chuyển động lặp.

## 4. Việc B – Nhập Excel nhiều dự án

### 4.1 API
- `POST /api/cross/costs/import` (multipart): `file`, `source` (`BRAVO`|`CONG_TRUONG`), `mode` (`preview`|`commit`), `expected_sha256`, `skip_projects` (danh sách id, tuỳ chọn).
- `GET /api/cross/cost-import-template`: tệp mẫu có thêm cột **Công trình** ở đầu.

### 4.2 Luồng xử lý (`cross_cost.py`)
1. `excel_import.read_sheet` đọc **một lần** với cột `COST_COLUMNS` + cột `project` (bắt buộc). Giới hạn 20.000 dòng / 10 MB cho cả tệp (như hiện nay).
2. **Khớp dự án** trên tập dự án người này **thấy** (`visible_project_ids`): mã dự án trước, nếu không có thì tên (`_fold`). Không khớp **hoặc** dự án không thuộc tập thấy: lỗi "Không tìm thấy dự án 'X' trong các dự án bạn được nhập" (một câu cho cả hai trường hợp, không lộ). Khớp ≥ 2: lỗi liệt kê mã các dự án trùng. Khớp nhưng `not can(access, "b3.import", pid)`: "Bạn chưa có quyền nhập chi phí ở dự án X". Dự án `DONG`: gọi `b3._running` (đã có câu báo lỗi).
3. **Tách theo dự án** thành các `Parsed` con (giữ nguyên số dòng trong tệp để báo lỗi đúng dòng), rồi với mỗi dự án dựng `PCtx` tương đương (project + access + user) và gọi **đúng** `cost_spec(c, db, source).validate`. Nhờ đó cùng một code hợp lệ ở dự án X nhưng sai ở Y, và kỳ chốt của X không chặn Y (TC7) mà không viết lại quy tắc.
4. Kết quả xem trước: `{rows_read, groups:[{project_id, code, name, rows, total, errors, warnings}], errors:[{row, column, message, project?}], warnings, sha256, can_commit}`. Lỗi không gán được dự án (không khớp) có `project` rỗng và **không bỏ qua được** (`skip_projects` chỉ bỏ dự án đã khớp).
5. `skip_projects` (nút "Bỏ các dự án có lỗi"): loại các dòng của những dự án đó **trước khi** kiểm, rồi xem trước lại; commit cũng nhận cùng danh sách và kiểm lại.
6. **Commit** (mặc định Q21-1: tất cả hoặc không gì cả): kiểm lại toàn bộ, `expected_sha256` phải khớp, còn lỗi thì 422 (`import_has_errors`) giữ nguyên thông điệp hiện có. Rồi **một giao dịch**: tạo `ImportGroup`, lưu tệp gốc **một lần** (`files.store_bytes`), với từng dự án tạo `ImportBatch` con (flush để có `id`) → `spec.write` gắn `batch_id` → `audit.record(project_id=pid, action="import.cost", …)`; cuối cùng `commit()` một lần. Lỗi giữa chừng thì `rollback()` cả lô.
   - `cost_spec.write` hiện tạo `CostLine` **không gán `batch_id`**; thêm tham số `batch_id` cho `write` (mặc định `None`, nhập một dự án giữ nguyên). Kiểm lại ở test xem nhập một dự án hiện có gán `batch_id` chưa và ghi vào `tasks.md` nếu là khoảng trống có sẵn.
7. Cảnh báo "đã nhập" so `sha256` cả tệp với `ImportBatch` của từng dự án (`kind="cost"`), nói rõ dự án và ngày (TC8).

### 4.3 Giao diện
Mở rộng `ui/import-dialog.js` bằng chế độ `groups`: vẫn một hộp thoại (chọn tệp → xem trước → xác nhận), phần xem trước đổi sang **nhóm theo dự án** (dùng lại `ui/cross-view.js`: dòng nhóm có số dòng, tổng, số lỗi; mở nhóm xem lỗi từng dòng). Khi có lỗi: nút phụ **"Bỏ các dự án có lỗi"** (chỉ hiện khi mọi lỗi còn lại đều gắn được dự án) và nút chính **"Nhập vào N dự án"** chỉ bật khi `can_commit`. Lối vào ở tab Chi phí của `pages/b3.js`: nút "Nhập Excel nhiều dự án" (chỉ hiện nếu `can b3.import` ở ít nhất một dự án; nút ẩn không thay cho kiểm quyền ở máy chủ).

## 5. Việc C – Ghi nhận thủ công nhiều dự án

### 5.1 API
- `POST /api/cross/costs`: `{lines:[{project_id, date, project_code_id, doc_type, doc_no, party, amount, description}…], dry_run: bool}`.
- Mã gợi ý: dùng lại `GET /api/projects/{id}/cost-codes/pickable` của từng dự án (đã có), giao diện nạp theo dự án khi chọn và nhớ trong phiên.

### 5.2 Xử lý (`cross_cost.create_many`)
1. Tối đa **200 dòng**; quá thì 422 kèm gợi ý dùng nhập Excel.
2. Gom theo `project_id`; mỗi dự án nạp `require_project_visible` + `can(access, "b3.enter", pid)`; thiếu thì **lỗi tại các dòng của dự án đó** (403 cho dự án thấy nhưng không có quyền; "không tìm thấy" cho dự án không thấy, cùng chính sách mục 1.2).
3. Gọi lại `b3._fields` + `_ensure_open` cho từng dòng (qua `create_line` có thêm tham số `commit=False`; **hiện `create_line` tự `commit()` ở cuối**, nên thêm tham số `commit: bool = True`, hai nơi gọi cũ không đổi). Lỗi gom theo **chỉ số dòng** dạng `{index, field, message}`.
4. `dry_run=true`: chạy toàn bộ kiểm tra trong một `SAVEPOINT` (`db.begin_nested()`) rồi **rollback**, trả lỗi và cảnh báo trùng; giao diện gọi khi người dùng bấm "Kiểm tra" và khi rời ô.
5. Ghi thật: một giao dịch, **một dòng lỗi thì không dòng nào được lưu** (Q21-1). Mỗi dòng ghi nhật ký `cost.create` theo dự án (`_audit` sẵn có).
6. Cảnh báo trùng (spec 5.6): cùng (dự án, nguồn `NHAP_TAY`, số chứng từ, code, ngày, số tiền) với dòng đã có hoặc với dòng khác **trong cùng lần gửi**; là cảnh báo cần người dùng bấm "Vẫn lưu", không phải lỗi chặn.

### 5.3 Giao diện
`ui/cross-entry.js` và trang con của tab Chi phí ở `b3.js`: bảng nhập nhiều dòng (thêm dòng, sao chép dòng trên, xoá dòng, "Dùng lại dự án dòng trên"). Ô Dự án là `ui/select.js` có tìm, **chỉ liệt kê dự án `can b3.enter` và chưa đóng** (danh sách lấy từ `state.projects` đã lọc bằng `step_access`). Đổi dự án ở một dòng thì **xoá ô Code** và nạp lại gợi ý của dự án mới (TC9). Lỗi hiện **ngay dòng**, có tóm tắt "N dòng cần sửa" ở thanh dưới; nút "Lưu N dòng" ghi động từ cụ thể. Ô tiền dùng `moneyInput`/`moneyValue` (`ui/forms.js`); ô ngày `dateField`. Điện thoại: mỗi dòng thành thẻ có nhãn trên từng ô.

## 6. Chữ trên màn và tài liệu
- Chữ mới (nút, nhãn, lỗi, trạng thái rỗng) vào `texts.js` theo nhóm `cross.*`, viết theo `design:ux-copy`: nút là động từ cụ thể ("Nhập vào 3 dự án", "Bỏ các dự án có lỗi", "Lưu 12 dòng"), không "OK".
- Tài liệu cùng commit: `docs/huong-dan/22-nhieu-du-an.md`, bổ sung `06-nhap-excel` (cột Công trình) và `10-b3`, `docs/quyet-dinh.md` (mặc định Q21-1…4 và chính sách "không lộ dự án không thấy"), `docs/lo-trinh.md`, `docs/kiem-tra-375px.md`, `.claude/rules/giao-dien-azb.md` (mục `.xv-*`), `CLAUDE.md` (dòng trạng thái), `specs/README.md`. Không thêm biến môi trường nên không đổi `.env.example`.

## 7. Kiểm thử
Test mới (`tests/test_021_*.py` nằm cạnh `test_021_motion_static.py` đã có của tính năng khác; đặt tên `test_021_cross_*` để khỏi lẫn), dựng dữ liệu bằng `tests/world.py` với **ít nhất 3 dự án** ở các trạng thái khác nhau:

| File | Phủ |
|---|---|
| `test_021_cross_view.py` | TC1–TC3; ma trận vai trò × bước; Rev từ B1 và từ B5; v1/v2+; con trỏ không sót/lặp; lọc mức dòng; lỗi một dự án không sập trang |
| `test_021_cross_import.py` | TC5–TC8; khớp mã/tên, trùng tên, không thấy, không quyền, dự án đóng; kiểm theo từng dự án; tất cả-hoặc-không; `skip_projects`; lô chung + lô con; nhập lại cùng tệp; kỳ chốt giữa xem trước và xác nhận |
| `test_021_cross_manual.py` | TC9–TC10; đổi dự án giữa dòng; giả mạo `project_id`; dry-run không để lại dòng nào; 200 dòng; cảnh báo trùng |
| `test_021_migration.py` | migration 0025 trên CSDL có dữ liệu |
| `tests/js/cross-view.test.mjs` | hàm thuần: gom nhóm, tổng, đổi con trỏ, trạng thái mở/thu |
| `tests/test_021_cross_static_ui.py` | không `alert/confirm/prompt`, không `style=`, có `?v=` mới, chữ `cross.*` đủ |
| `tests/audited_routes.py` | khai ba route ghi mới (`import.cost`, `cost.create`) cho `test_every_write_records_audit` |

TC4 và TC11 kiểm tay bằng trình duyệt trong app (sáng, tối, 375px, rỗng/đang tải/lỗi) theo `truoc-khi-code-giao-dien.md` bước 4; chạy bằng dữ liệu thử ở CSDL của worktree, cổng khác 8100, không nạp vào CSDL thật.

## 8. Rủi ro và cách giảm
| Rủi ro | Cách giảm |
|---|---|
| Hiệu năng danh sách gộp (gọi hàm từng dự án) | Phân trang theo dự án (20/trang), bộ lọc áp **trước** khi dựng dòng; đo trên 50 dự án giả; nếu chậm thì lưu tổng theo dự án |
| Lộ sự tồn tại dự án người dùng không thấy | Cùng một thông điệp lỗi cho "không thấy" và "không có thật"; test dùng hai người |
| Một tệp lớn nhiều dự án làm giữ giao dịch lâu | Xem trước không giữ khoá; commit chạy trong một giao dịch ngắn sau khi đã kiểm; giới hạn 20.000 dòng giữ nguyên |
| Quy tắc B3 đổi sau này làm B/C lệch | B và C **gọi lại** `cost_spec`/`create_line`, không chép quy tắc |
| Hai người cùng nhập một tệp | Commit kiểm lại cảnh báo trùng + khoá tự nhiên theo từng dự án (006 mục 5.3), dòng trùng thành lỗi |

## 9. Thứ tự làm đề xuất (chi tiết ở `tasks.md`)
1. Migration 0025 + model → 2. `cross_view` + API + test (A, chỉ đọc, rủi ro thấp) → 3. giao diện A và công tắc từng bước → 4. `create_line(commit=…)` + `cross_cost.create_many` + test → 5. giao diện C → 6. `cross_cost` nhập Excel + test → 7. giao diện B → 8. tài liệu, kiểm tay sáng/tối/375px, toàn bộ test, `commit-merge`.
Mỗi mốc 2, 4, 6 độc lập dữ liệu; làm tuần tự vì cùng chạm `texts.js`, `b3.js` và `components.css`.
