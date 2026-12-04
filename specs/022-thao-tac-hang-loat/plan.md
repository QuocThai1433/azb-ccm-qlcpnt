# 022 – Kế hoạch kỹ thuật: thao tác ngay trên danh sách nhiều dự án

- Ngày lập: 04/12/2026 · Trạng thái: **bản nháp, chờ lão đại duyệt** · Theo `spec.md` cùng thư mục (đã duyệt 04/12/2026, câu hỏi Q22-1..5 dùng mặc định)
- Thứ tự làm (Q22-5): **D → B → A → C**. Mỗi phần xong là test xanh và có thể gộp riêng.

## 1. Nguyên tắc kỹ thuật
1. **Không viết luật nghiệp vụ mới.** Mọi thao tác gọi lại hàm dịch vụ đã có (`b0.accept_handover`, `b1.approve_pm`, `b2.approve`, `b3.close_period`...). Các hàm này tự kiểm `can()`, trạng thái, tách quyền. Lớp mới chỉ: lặp qua dự án, bắt `AppError`, gom kết quả.
2. **Mỗi dự án một giao dịch.** Dịch vụ tự `commit()` khi thành công; khi lỗi thì `db.rollback()` rồi sang dự án kế. Khác nhập liệu 021 (tất cả hoặc không gì): hành động duyệt/chốt là **từng phần**, kết quả báo từng dòng.
3. **Quyền tính theo từng dự án** bằng cách lấy `access` của dự án như `cross_cost._match_projects`. Dự án người dùng không thấy trả cùng thông báo như dự án không tồn tại (không lộ).
4. **Máy chủ quyết định đủ điều kiện**, giao diện chỉ hiển thị: danh sách gộp trả thêm `actions` cho mỗi dòng; khi bấm thì máy chủ **kiểm lại** (dữ liệu có thể đổi giữa lúc xem và lúc bấm).
5. Không thêm khoá quyền (`PERMISSIONS`) mới. Không đổi hàm dịch vụ hiện có trừ khi cần thêm tham số lô (xem mục 3.4).

## 2. Thay đổi dữ liệu: migration `0028_lo_thao_tac_hang_loat`
Bảng để truy vết lô (nhật ký của từng dự án vẫn do dịch vụ ghi như cũ):
- `bulk_operations`: `id`, `step` (b0..b7), `action` (accept, return, approve_pm, approve_final, confirm, reject, close_period), `user_id`, `reason` (nullable), `total`, `ok_count`, `skipped_count`, `created_at`.
- `bulk_operation_items`: `id`, `bulk_id` FK, `project_id`, `object_id` (Rev/phiên bản/phiếu/kỳ, nullable cho B0), `outcome` (`ok` | `skipped`), `code` (mã lỗi `AppError`, nullable), `message`, `audit_id` (nullable, dòng nhật ký mới nhất của người này ở dự án đó ngay sau thao tác).
- Migration không import mã ứng dụng; có test `tests/test_schema_check.py` vẫn xanh. Mô hình thêm ở `backend/models`.
- Mục đích kép: bảng kết quả có thể mở lại sau (`GET /api/cross/bulk/{id}`) và nhật ký có mã lô để truy vết (nguyên tắc 5 của spec).

## 3. Backend

### 3.1 Danh sách gộp trả thêm hành động (`services/cross_view.py`)
Mỗi dòng của provider thêm khoá `actions`: danh sách `{key, ok: bool, why: str|None}` cho người dùng hiện tại ở dự án đó. Quy tắc `ok`:
| Bước | Hành động (key) | Đủ điều kiện khi |
|---|---|---|
| B0 | `accept`, `return` | phiếu `DA_GUI`, `can(b0.accept)`, dự án có PM |
| B1 | `confirm` | Rev `LAY_Y_KIEN`, `can(b1.confirm)`, người dùng thuộc phòng còn thiếu xác nhận (cần `department_id`, xem 3.3) |
| B1 | `approve_pm`, `approve_final`, `reject` | trạng thái `CHO_PM` / `CHO_TGD`, quyền tương ứng; `reject` theo `reject()` hiện có |
| B2 | `approve`, `reject` | phiên bản `CHO_DUYET`, `can(b2.approve)`, **người gửi ≠ người duyệt** nếu dịch vụ có luật đó |
| B5 | `approve_pm`, `approve_final`, `reject` | như B1 |
| B7 | `approve_pm`, `approve_final`, `reject` | như B1; `approve_final` = đóng dự án |
| B3 | `close_period` | kỳ đang mở, `can(period.close)`, kỳ trước đã chốt, kỳ đã kết thúc, dự án đang chạy |
`why` là lý do tiếng Việt ngắn khi không đủ (dùng chung câu với `AppError.message` để nhất quán). Việc tính **không** gọi hàm ghi: tách thêm hàm thuần `eligibility(db, project, access, obj, user)` cạnh mỗi dịch vụ chỉ khi hàm đã có khó dùng lại; ưu tiên **dùng các hàm kiểm điều kiện sẵn có** (`_approval_reason`, `precheck`...) thay vì chép luật.

### 3.2 Điểm vào duyệt/trả lại hàng loạt: `routes/cross.py` + `services/cross_bulk.py`
- `POST /api/cross/bulk/{step}/{action}` (nhiều đoạn đường dẫn nên không bị `/cross/{step}` nuốt).
- Thân yêu cầu: `{ items: [{project_id, object_id, department_id?, version?}], reason?, comment?, acknowledged?: [project_id] }`; tối đa **100 mục** mỗi lần (`MAX_BULK = 100`, hằng ở `cross_bulk.py`).
- Xử lý từng mục theo thứ tự cố định (mã dự án): lấy dự án + `access`; dự án không thấy → `skipped` với thông báo "không tìm thấy"; gọi hàm dịch vụ trong `try`; `AppError` → `db.rollback()`, `skipped` kèm `code` và `message`; thành công → `ok`.
- `reject`/`return`: kiểm `reason` ≥ 10 ký tự **một lần ở đầu** (trước khi lặp), thiếu thì 422, không ghi gì (TC3).
- Phản hồi: `{ bulk_id, total, ok, skipped, items: [{project_id, project_code, object_id, outcome, code, message}] }`. Mã HTTP luôn 200 khi đã xử lý (kể cả có dòng bỏ qua); 4xx chỉ cho lỗi toàn lô (bước/hành động sai, quá 100 mục, thiếu lý do).
- Xung đột phiên bản (hai người cùng thao tác): dịch vụ trả 409 → dòng `skipped` "Dữ liệu vừa được người khác thay đổi, hãy làm tươi" (TC4).
- Ghi `bulk_operations` và `bulk_operation_items` sau cùng, trong giao dịch riêng, sau khi mọi dự án đã xử lý. Nếu ghi bảng lô lỗi thì **không** làm hỏng kết quả đã commit; ghi log `E-...` và vẫn trả kết quả (không có `bulk_id`).
- `GET /api/cross/bulk/{id}`: người tạo hoặc QT xem lại bảng kết quả (chỉ các dòng của dự án người dùng còn thấy).

### 3.3 Chi tiết riêng từng bước
- **B0**: `accept` gọi `accept_handover`; `return` cần lý do chung.
- **B1 `confirm`**: cần chọn phòng; lô gửi `department_id` cho từng mục. Trên danh sách gộp, dòng B1 đang `LAY_Y_KIEN` liệt kê các phòng người dùng thuộc và còn thiếu xác nhận; nếu có hơn một phòng thì dòng đó **không hỗ trợ hàng loạt** (làm trong dự án, `why` nêu rõ). Quyết định `decision` mặc định "đồng ý"; từ chối vẫn đi qua `reject`.
- **Rev sinh từ B5** (không có bước phòng xác nhận): trạng thái đi thẳng tới `CHO_PM`, nên `confirm` không bao giờ hiện cho Rev này; test riêng.
- **B7 `approve_final`** (đóng dự án) và **B3 `close_period`**: bước **không đảo ngược** → xem 4.3 (gõ lại số dự án). Máy chủ vẫn không tin giao diện: yêu cầu thêm trường `confirm_count` bằng đúng số mục gửi, thiếu/sai → 422 (TC6).
- **B3 `close_period`**: gọi `precheck` cho từng dự án trong bước xem trước, trả cảnh báo; lô chỉ chốt dự án có tên trong `acknowledged` nếu dự án đó có cảnh báo cần xem (chuyển thẳng vào tham số `acknowledged` của `close_period`). Dự án có cảnh báo mà không có trong `acknowledged` → `skipped` "Cần xem cảnh báo của dự án này".
- B4 không có hành động ghi riêng; chốt kỳ chung với B3 (spec 021 đã gộp B3/B4 theo kỳ).

### 3.4 Xem trước chốt kỳ: `POST /api/cross/bulk/b3/close_period/precheck`
Nhận `{ items: [{project_id, period}] }`, trả cho từng mục kết quả `precheck` (số dòng chưa kiểm, cần xem lại, thiếu nguồn chính, chặn hay không, lý do chặn). Không ghi gì. Giao diện hiện bảng kiểm **từng dự án** (spec: không có ô tick chung).

### 3.5 Nhập Excel B1/B2 nhiều dự án (việc D) – `services/cross_plan_import.py`
Dùng lại mẫu `cross_cost.import_costs`:
- `cross_import(db, actor, access, *, kind, filename, data, mode, expected_sha256, skip_projects, files_dir, ip, spec_for)` chung; `kind` = `rev` hoặc `plan`.
- Cột: **Công trình** (như B3), rồi các cột có sẵn của `b1_extra.rev_spec` (mã chi phí, số tiền, ghi chú) hoặc `plan_spec` (mã, tuần, số tiền). Không tạo Rev/phiên bản mới: dự án **không có bản nháp** → `RowError` ở dòng của dự án đó ("Dự án chưa có Rev nháp", "chưa có bản kế hoạch nháp"); dự án đã duyệt/đang chờ duyệt không bao giờ bị ghi đè (TC7).
- `spec_for(project, batch_id)` gọi từ route: B1 lấy Rev nháp qua `svc.open_rev` (và chỉ khi `NHAP`/được phép sửa, qua `svc._editable_draft`), B2 lấy phiên bản nháp qua `open_version` + `_editable`. Hai route lấy dữ liệu đó (không phải dịch vụ) để tránh vòng import.
- Giao dịch **một** cho cả file (như 021): có lỗi thì không ghi dòng nào, trừ khi người dùng bấm "Bỏ N dự án có lỗi" (`skip_projects`). Lô dùng `ImportGroup` có sẵn ở migration 0027; **không cần cột mới** cho phần này.
- Điểm vào: `POST /api/cross/rev/import`, `POST /api/cross/plan/import`, mẫu `GET /api/cross/rev/import-template`, `GET /api/cross/plan/import-template` (đều nhiều đoạn).
- Giới hạn: `MAX_ROWS` như 021; kích thước file `IMPORT_MAX_BYTES`.

### 3.6 Sửa trực tiếp (việc A) – không thêm API ghi mới
Dòng danh sách gộp mở **hộp thoại của đúng dự án**, gọi các API hiện có (`PUT /projects/{id}/revs/{rev}/lines`, `POST .../changes`, phiếu B7). Chỉ cần danh sách gộp trả đủ id (`rev_id`, `change_id`, `settlement_id`) và cờ `edit` trong `actions`. Quy tắc khoá bản đã duyệt/kỳ chốt do dịch vụ giữ (TC8). B2 chỉ qua Excel (Q22-2).

## 4. Frontend

### 4.1 Chọn dòng và thanh hành động (`ui/cross-view.js`, `ui/cross-select.js` mới, phần thuần ở `ui/cross-model.js`)
- Mỗi dòng con có ô tích. Dòng không đủ điều kiện: ô tích bị vô hiệu, dòng mờ, `title` = lý do (`why`); có text ẩn cho trình đọc màn hình (`aria-describedby`).
- Thanh hành động dính dưới trang (`.xv-bar`) hiện khi có ≥ 1 dòng được tích: "Đã chọn N dòng của M dự án", nút **Duyệt** / **Trả lại** (theo hành động chung của các dòng đã chọn; chọn lẫn hành động khác nhau thì báo "Các dòng đã chọn cần hành động khác nhau" và vô hiệu nút), nút "Bỏ chọn".
- "Chọn các dòng đủ điều kiện" là nút riêng ở đầu nhóm/trang (spec: không có "chọn tất cả rồi chốt" mặc định); không bao giờ chọn sẵn.
- Phần thuần (có test node): `eligibleRows(rows, action)`, `summarize(selection)`, `commonAction(selection)`, `needsTypedCount(step, action)`.
- Chọn mất khi đổi bộ lọc/bước; sau khi chạy lô thì tải lại trang hiện tại và giữ vị trí cuộn.

### 4.2 Hộp xác nhận và bảng kết quả (`ui/bulk-dialog.js` mới)
- Hộp xác nhận dùng `modal()`/`confirmBox`: tiêu đề câu hỏi ("Duyệt 5 phiếu của 3 dự án?"), mô tả một câu hậu quả, danh sách tên dự án (cuộn được), nút chính ghi đúng động từ ("Duyệt 5 phiếu", "Chốt kỳ 4 của 3 dự án"), nút "Huỷ". Trả lại: thêm ô lý do (≥ 10 ký tự) dùng chung cho các dòng.
- **Gõ lại số dự án** khi `needsTypedCount` (B7 duyệt cuối, chốt kỳ): ô nhập số, nút chính vô hiệu tới khi gõ đúng.
- Chốt kỳ: bước đầu là bảng kiểm từng dự án (4.3), rồi mới tới hộp xác nhận.
- Bảng kết quả sau khi chạy: tóm tắt "Xong 4, bỏ qua 1" và bảng từng dự án (mã, tên, kết quả `Đã duyệt`/`Bỏ qua`, lý do tiếng Việt); nút "Đóng"; nút "Sao chép các dòng bỏ qua" không làm.
- Trạng thái: đang xử lý (nút vô hiệu, văn bản "Đang xử lý k/N" không cần vì một lệnh duy nhất; chỉ cần vòng chờ), lỗi toàn lô hiện thông điệp + cách sửa của `AppError`.

### 4.3 Bảng kiểm chốt kỳ nhiều dự án (`ui/bulk-close.js` mới)
Gọi `precheck` (3.4); bảng một dòng/dự án: số dòng chưa kiểm, cần xem lại, thiếu nguồn chính; dự án bị chặn tô rõ kèm lý do và không tích được; dự án có cảnh báo có **ô "Tôi đã xem cảnh báo của dự án này" riêng**, chưa tích thì không được chốt dự án đó. Nút chính: "Chốt kỳ k của n dự án" (n = số dòng đủ điều kiện và đã xem), kèm gõ lại số.

### 4.4 Sửa/ghi trực tiếp trên dòng (việc A)
Nút nhỏ trong dòng con (menu `rowMenu()` hiện có để khỏi chật): B1 "Sửa số tiền" mở hộp chọn mã + số tiền (dùng lại phần dựng của trang B1 nếu tách được; không thì viết hộp gọn với `moneyInput`), B5 "Tạo phiếu đổi ngân sách" chọn dự án, B7 "Điền hồ sơ quyết toán". Xong thì làm tươi dòng (gọi lại trang hiện tại). Dòng chỉ xem không có nút.

### 4.5 Nhập Excel B1/B2 nhiều dự án (việc D)
Mở `ui/import-dialog.js` ở chế độ `groups: true` (đã có), cấu hình `endpoint`, `templateUrl`, nhãn theo bước; nút "Nhập Excel nhiều dự án" ở đầu trang gộp B1 và B2 (cạnh nút của B3 hiện có).

### 4.6 Chữ và kiểu
- Chữ mới ở `texts.js` nhóm `cross.bulk.*`, `cross.bulkClose.*`, `cross.imp.*`; viết theo `design:ux-copy` (nút động từ cụ thể, lỗi nói cách sửa).
- CSS cuối `components.css`: `.xv-bar`, `.xv-check`, `.xv-dim`, `.bd-*` (bulk dialog), `.bc-*` (bulk close); dùng token có sẵn, 375px: thanh hành động thành hai hàng, bảng kết quả thành thẻ xếp dọc. Tăng `?v=` của `components.css` và `main.js`.
- Không dùng hộp thoại gốc, `style=` hay `<script>` nội tuyến; test `test_no_native_dialogs` vẫn xanh.

## 5. Bản đồ test (mỗi TC có ít nhất một test mang mã)
| Mã | Test | Nội dung chính |
|---|---|---|
| TC1 | `tests/test_022_actions.py` | `actions` trên dòng khớp `can()` từng vai (QT, QS, PM, TGĐ, TP theo phòng, chỉ xem); gọi `POST /cross/bulk/...` với dự án không quyền → `skipped` giống "không tìm thấy", không lộ tên |
| TC2 | `test_022_bulk_approve.py` | PM duyệt Rev chờ PM nhiều dự án; dòng sai trạng thái bỏ qua kèm lý do; người gửi không tự duyệt; nhật ký từng dự án có dòng mới; `bulk_operations` ghi đúng số |
| TC3 | cùng file | `reject` thiếu/ngắn lý do → 422 và không ghi; đủ lý do → mọi dòng nhận cùng lý do |
| TC4 | cùng file | một dự án hết quyền/xung đột phiên bản/bản đã đổi → chỉ dòng đó bỏ qua; dự án khác đã commit; rollback không để rác |
| TC5 | `test_022_bulk_close.py` | precheck trả cảnh báo; chưa tích xem thì không chốt; kỳ chưa kết thúc / kỳ trước chưa chốt bị chặn; báo cáo kỳ sinh cho từng dự án |
| TC6 | `test_022_bulk_close.py`, `test_022_bulk_approve.py` | thiếu/sai `confirm_count` → 422 cho chốt kỳ và B7 duyệt cuối; đúng thì chạy |
| TC7 | `test_022_import.py` | xem trước không ghi gì; chỉ vào bản nháp; dự án không có bản nháp → lỗi dòng; một giao dịch; lô chung; không ghi đè bản đã duyệt; Rev sinh từ B5 |
| TC8 | `test_022_actions.py` | sửa trực tiếp B1/B5/B7 đi qua API cũ, bị khoá khi bản đã duyệt/kỳ đã chốt |
| TC9 | `tests/js/cross-view.test.mjs` mở rộng; `test_022_static.py` | hàm thuần chọn dòng; không hộp thoại gốc; chữ có trong `texts.js`; `?v=` đã tăng; sáng/tối/375px soi tay bằng trình duyệt |
Dữ liệu biên bắt buộc: 0, 1, 100, 101 mục (quá giới hạn), dự án trong Thùng rác, mã đã ngừng dùng, Rev từ B5, kế hoạch v1 và v2+, kỳ đã chốt, phiên hết hạn (401 giữa chừng, không ghi dở).

## 6. Thứ tự làm và điểm gộp
1. **D**: dịch vụ nhập Excel B1/B2 + route + hộp (tái dùng nhiều nhất, rủi ro thấp). Gộp riêng được.
2. **Nền dùng chung cho B**: migration 0028, `actions` trong cross_view, `cross_bulk.py`, `bulk-dialog.js`, chọn dòng. Làm cho **B1 `approve_pm` trước** như đường mẫu rồi nhân ra B0, B2, B5, B7.
3. **A**: nút sửa trực tiếp B1/B5/B7.
4. **C**: chốt kỳ (precheck nhiều dự án, bảng kiểm, gõ lại số) – cuối cùng vì rủi ro cao nhất.
Cuối mỗi phần: test toàn bộ, thử trên app (CSDL thử cổng khác 8100, nhiều dự án, các vai), tài liệu cùng commit, tới khi tất cả xong mới `commit-merge`. Bước không đảo ngược thử trên dữ liệu thử, không nạp vào CSDL thật.

## 7. Rủi ro và cách giảm
| Rủi ro | Cách giảm |
|---|---|
| Hàm dịch vụ `commit()` giữa chừng (`approve_final` đổi trạng thái dự án rồi commit) làm lô dở dang | Mỗi mục là giao dịch riêng nên lỗi sau commit không ảnh hưởng mục khác; test kiểm trạng thái dự án sau khi lô chạy |
| Giao diện hiện "đủ điều kiện" nhưng dữ liệu đổi trước khi bấm | Máy chủ kiểm lại từng mục; dòng đổi trạng thái bị bỏ qua và báo rõ |
| Bấm nhầm hàng loạt bước không đảo ngược | Hộp xác nhận nêu tên dự án, gõ lại số, máy chủ cũng đòi `confirm_count` |
| Lộ sự tồn tại của dự án không quyền | Dự án không thấy trả cùng thông báo như không tồn tại; test TC1 |
| Lô quá lớn làm treo | Giới hạn 100 mục; mỗi mục một giao dịch ngắn; chạy trong một yêu cầu (đủ nhanh trên SQLite) |
| PostgreSQL chưa thử (như 021) | Ghi vào nghiệm thu; không dùng cú pháp riêng SQLite |
| B1 `confirm` nhiều phòng | Không hỗ trợ hàng loạt khi người dùng thuộc hơn một phòng còn thiếu, nói rõ lý do (3.3) |

## 8. Tài liệu cùng commit
`docs/huong-dan/22-nhieu-du-an.md` (thêm mục duyệt hàng loạt, chốt kỳ nhiều dự án, nhập Excel B1/B2, sửa trực tiếp), `docs/huong-dan/06` (nhập Excel), `docs/quyet-dinh.md` (đảo "ngoài phạm vi" của 021, ngày 04/12/2026), `docs/lo-trinh.md`, `docs/kiem-tra-375px.md`, `.claude/rules/giao-dien-azb.md`, `CLAUDE.md`, `specs/README.md`, `specs/022-…/nghiem-thu.md`.
