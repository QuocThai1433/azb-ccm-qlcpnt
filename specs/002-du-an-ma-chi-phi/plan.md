# 002 – Kế hoạch triển khai: dự án và cây mã chi phí

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026 (kèm A1–A6, Q17 đồng ý, Q18 dùng đề xuất)** · Căn cứ: `spec.md` cùng thư mục, `specs/000-tong-quan/spec.md`, và kiến trúc chung ở `specs/001-nen-tang/plan.md` (plan này chỉ ghi phần thêm).
- Nhánh làm việc: `claude/002-du-an-ma-chi-phi` (đã tạo từ `main`).
- Nói **làm thế nào**. Cái gì và vì sao nằm ở spec. Điểm nào em đề nghị **sửa spec** thì gom ở mục 15 để lão đại duyệt; chưa duyệt thì em chưa viết mã theo điểm đó.

## 1. Phạm vi kỹ thuật và phụ thuộc

Làm: mở rộng bảng `projects`, tạo và sửa dự án, danh mục mã chuẩn, cây mã của từng dự án, gắn code ↔ phòng, ánh xạ mã nguồn, nhập cây mã và ánh xạ từ Excel (xem trước rồi mới ghi), hàm cộng dồn tổng cha ← con, các "móc" để spec 003–008 cắm vào. Kiểm đầu cuối **TC8 của 001** (qua 002 TC7).

Không làm: ngân sách, thực tế, kỳ (có ngày bắt đầu kỳ 1 nhưng chưa có bảng kỳ: đó là spec 006), đóng dự án, nhiều hợp đồng.

Thư viện: **openpyxl 3.1.5 đã cài sẵn từ 001**, `python-multipart` cũng đã có (nhận tệp tải lên). **Không thêm gói nào**, không tải gì từ internet.

## 2. Quyết định thiết kế chính

| # | Quyết định | Lý do |
|---|---|---|
| D1 | **PM/SM của dự án** vừa là một cột `projects.pm_user_id` (người phụ trách chính, hiện trên màn hình và dùng nhận bàn giao) vừa là một dòng `role_assignments` (vai trò `PM` trong dự án đó). Đặt hoặc đổi PM/SM chạy **trong một giao dịch** gán vai trò cho người mới. **Không tự gỡ vai trò của PM cũ** | Quyền vẫn do một nguồn duy nhất quyết định (`role_assignments`, 001). Một dự án có thể có thêm PM/SM phụ do QT gán ở trang Người dùng; tự gỡ có thể làm mất quyền duyệt của người đó. QT gỡ tay khi cần, màn hình nhắc việc này |
| D2 | **Phần trăm lưu bằng số nguyên "phần vạn"** (`threshold5_bp`, 5,00 % = 500). Giao diện và API nói số thập phân 2 chữ số (5,00) | Cùng tinh thần R1 (không dùng số thực): tránh sai số làm so sánh ngưỡng lệch ở 007 |
| D3 | **Mã (dự án, nút, mã nguồn) so khớp không phân biệt hoa thường** qua cột phụ `code_key` (= mã đã `strip` và `casefold`), có chỉ mục duy nhất. Giữ nguyên chữ người dùng gõ để hiển thị | "A12" và "a12" từ Bravo là cùng một mã; chỉ mục duy nhất ở mức CSDL chặn trùng cả khi hai người cùng gửi một lúc |
| D4 | Mã của nút (danh mục chuẩn và dự án) **luôn giữ chỗ**, kể cả nút đã vào thùng rác (chỉ mục duy nhất trên mọi dòng) | Khôi phục từ thùng rác không bao giờ xung đột. Báo lỗi "mã đã dùng (có thể đang nằm trong thùng rác)" |
| D5 | **Ánh xạ mã gỡ bằng đặt `deleted_at`**, chỉ mục duy nhất **từng phần** (chỉ trên dòng chưa gỡ), không có mục thùng rác riêng | Gỡ rồi thêm lại cùng mã nguồn là việc thường; có nhật ký để truy vết. Chỉ mục từng phần dùng được ở cả SQLite lẫn PostgreSQL |
| D6 | **Ngừng dùng một nút = ngừng cả nhánh dưới nó** (cờ chỉ lưu ở nút gốc của nhánh; "đang dùng thật" tính bằng cách đi lên các tổ tiên) | Một thao tác, không phải bấm từng nút con. Bật lại nút cha là bật lại cả nhánh (trừ nút con đã tự ngừng từ trước) |
| D7 | **Nhập Excel hai lần gọi, không giữ trạng thái trên máy chủ:** gọi 1 `mode=preview` trả danh sách lỗi và mã băm SHA-256 của tệp; gọi 2 `mode=commit` gửi lại **đúng tệp đó** kèm `expected_sha256`, máy chủ đọc và kiểm lại từ đầu rồi ghi tất cả hoặc không gì | Không có bảng "bản xem trước" hay tệp tạm chứa dữ liệu công ty trên đĩa; người khác chen vào giữa hai bước thì kiểm lại vẫn đúng. Tệp chỉ nằm trong bộ nhớ trong lúc xử lý |
| D8 | **Cây mã dự án và danh mục chuẩn là hai bảng riêng cùng hình dạng** (không dùng một bảng có cờ) | Bản sao khi tạo dự án là sao chép dòng; sửa chuẩn không bao giờ chạm dự án (TC3) nên tách bảng là cách chắc nhất; khoá ngoại và quyền cũng khác nhau |
| D9 | Cấp (`level`) **lưu cùng nút** và luôn bằng `cấp của cha + 1`; mọi thao tác thêm hoặc chuyển nút kiểm lại cả nhánh | Truy vấn lọc theo cấp không phải đệ quy; vẫn có test quét tính nhất quán |

## 3. Mô hình dữ liệu (migration `0006_du_an_ma_chi_phi` (ban đầu đặt số 0005, đổi thành 0006 khi gộp vì spec 009 đã dùng 0005))

Mọi bảng dùng mixin `BaseEntity` (id, `created_at/by`, `updated_at/by`, `version`, `deleted_at/by`, `delete_reason`) như 001.

### 3.1. Bảng `projects` (thêm cột bằng Alembic batch)

| Cột mới | Kiểu | Quy tắc |
|---|---|---|
| `location`, `investor` | chuỗi ≤ 300, được để trống | |
| `start_date`, `end_date` | ngày, được để trống | `end_date` không trước `start_date` |
| `pm_user_id` | khoá ngoại `users`, được để trống | Người phải đang hoạt động và có vai trò `PM` ở dự án (D1). Bắt buộc ở bước chuyển trạng thái (003), không bắt buộc lúc tạo |
| `period1_start` | ngày, được để trống lúc tạo | Phải là thứ Hai (`weekday() == 0`). Bắt buộc trước khi chốt kỳ (006), chưa bắt buộc ở 002 |
| `threshold5_bp`, `threshold6_bp` | số nguyên, mặc định 500 | 0 đến 10000 (0,00 đến 100,00 %) |
| `ncr_explain_days` | số nguyên, mặc định 7 | 1 đến 90 |
| `status` | chuỗi, mặc định `BAN_GIAO` | Chỉ do dịch vụ chuyển trạng thái đổi (spec 000 mục 8); **không có API nhận trường này** |
| `code_key` | chuỗi ≤ 20, duy nhất | Mã dự án (D3). `code` hiện có giữ nguyên; thêm kiểm độ dài ≤ 20 |

Dòng dự án hiện có (nếu đã có trong CSDL phát triển) nhận mặc định, `code_key` điền bằng `lower(code)` trong migration.

**Mã dự án (Q12, mặc định):** `strip`, đổi sang chữ hoa, chỉ nhận chữ cái không dấu, chữ số, `-`, `_`, `.`; 2 đến 20 ký tự; **không đổi sau khi tạo** (API sửa dự án không nhận trường `code`). Đây là giả định của em, nêu ở mục 16.

### 3.2. Bảng mới

| Bảng | Cột chính | Ràng buộc |
|---|---|---|
| `cost_code_templates` (danh mục chuẩn) | `code`, `code_key`, `name`, `level` (1–4), `parent_id` (tự tham chiếu), `unit`, `is_active`, `sort_order` | Duy nhất `code_key` (D4). `level` 1 thì `parent_id` rỗng, ngược lại bắt buộc |
| `template_code_departments` | `template_id`, `department_id`, `removed_at` | Duy nhất (nút, phòng) khi `removed_at` rỗng. **Điểm cần sửa spec A1** |
| `project_cost_codes` (cây của dự án) | `project_id`, `code`, `code_key`, `name`, `level`, `parent_id`, `unit`, `is_active`, `sort_order`, `source_template_id` (chỉ để tham khảo, **không** khoá ngoại ràng buộc xoá), `is_custom` | Duy nhất (`project_id`, `code_key`). Khoá ngoại tới `projects` |
| `project_code_departments` | `project_code_id`, `department_id`, `removed_at` | Như trên. Nút không khai riêng thì **kế thừa** phòng của tổ tiên gần nhất có khai (tính khi đọc, không lưu) |
| `code_mappings` | `project_id`, `source`, `source_code`, `source_code_key`, `project_code_id` | Chỉ mục duy nhất **từng phần** (`project_id`, `source`, `source_code_key`) khi `deleted_at` rỗng (D5). Nhiều dòng cùng trỏ một nút được (TC9) |

- `source` lấy từ danh sách cố định trong `backend/cost_codes.py`: `BRAVO` ("Bravo"), `CONG_TRUONG` ("Excel công trường"), `MA_CU` ("Mã cũ của công ty"), `KHAC` ("Nguồn khác"). Thêm nguồn = sửa một hằng số (ghi vào hướng dẫn lập trình viên). Q3 chưa trả lời nên em chưa thêm bảng riêng.
- **Dữ liệu khởi tạo** (trong chính migration, giống cách phòng ban đã seed): 8 nút cấp 1 theo spec 000 mục 5 và phòng mặc định kèm theo:

| Code | Tên | Phòng mặc định |
|---|---|---|
| 10 | Prelims (chi phí chung) | CCM, HSSE |
| 20 | Thiết bị ván khuôn, cẩu | THIETBI, BIENPHAP |
| 30 | Vật tư | VT |
| 40 | Nhân công | CCM |
| 50 | Máy | CCM |
| 60 | Thầu phụ | CCM (mặc định Q1, P.CCM tổng hợp) |
| 70 | Prelims (chi phí chung) | CCM, HCNS |
| 80 | (Chưa đặt tên) | không có (Q1) |

  Phòng được tra theo `code` phòng; thiếu phòng nào thì bỏ qua dòng gắn đó, không làm hỏng migration. QT sửa được tất cả sau khi chạy.
- **Chỉ mục** thêm ở `parent_id`, `(project_id, parent_id)`, `(project_id, project_code_id)` của ánh xạ, để cây vài nghìn nút vẫn nhanh.
- Có test kiểm migration cho ra đúng lược đồ như mô hình (đã có từ 001) và kiểm **chạy `downgrade` rồi `upgrade` lại** không lỗi.

## 4. Quy tắc kiểm tra (một chỗ duy nhất: `services/code_tree.py`)

Mọi thao tác thêm, sửa, chuyển nút (cả hai cây) và nhập Excel đều gọi cùng bộ hàm kiểm này, nên giao diện, API và nhập Excel không thể lệch nhau.

| Quy tắc | Thông báo lỗi (tiếng Việt, nêu cách sửa) |
|---|---|
| Mã: `strip`, không rỗng, ≤ 30 ký tự, không ký tự điều khiển | "Mã chi phí cần từ 1 đến 30 ký tự, không để dấu cách ở đầu hoặc cuối." |
| Mã trùng (không phân biệt hoa thường) trong cùng cây, kể cả nút trong thùng rác | "Mã 'X' đã có (có thể đang nằm trong thùng rác). Hãy dùng mã khác." |
| Cấp tối đa 4; thêm con cho nút cấp 4 bị từ chối (TC4) | "Cây mã chỉ có tối đa 4 cấp. Hãy thêm vào nút ở cấp cao hơn." |
| Cấp 1: mã là số nguyên 10 đến 80 trừ khi người làm là QT và tích "cho phép mã ngoài dải" | "Mã cấp 1 phải là số từ 10 đến 80." |
| Cấp 2 chỉ dưới code 10 đến 70; cấp 4 chỉ dưới code 10 đến 60 (theo gốc cấp 1 của nhánh) | "Vật tư, thiết bị (cấp 4) chỉ thuộc các code từ 10 đến 60." |
| Chuyển nút sang cha khác: không tạo vòng, không làm nhánh vượt cấp 4, không chuyển sang nút con của chính nó | "Không thể chuyển nút vào chính nhánh của nó." |
| Đơn vị tính: chỉ ở cấp 3 và 4, nằm trong danh sách đơn vị cho phép (hằng số `UNITS`, mở rộng được) | "Đơn vị 'xyz' chưa có trong danh sách. Chọn đơn vị có sẵn hoặc nhờ quản trị viên thêm." |
| Nút **đã được dùng** (có bộ đếm sử dụng > 0): không đổi `code`, không đổi `parent_id`, không xoá; vẫn đổi tên, phòng, ngừng dùng (TC5) | "Mã này đã có số liệu nên không đổi mã hay chuyển nhánh được. Bạn có thể đổi tên hoặc ngừng dùng." |
| Nút còn con chưa xoá: không chuyển vào thùng rác | "Nút còn n nút con. Hãy ngừng dùng hoặc xoá các nút con trước." |

**Bộ đếm sử dụng (đăng ký như `usage_counters` của thùng rác ở 001):** `services/code_usage.py` có sổ `register(name, fn)` với `fn(db, project_code) -> int`. 002 tự đăng ký đếm **ánh xạ đang dùng** và **nút con**. Spec 004, 005, 006 đăng ký thêm "dòng ngân sách", "dòng kế hoạch", "dòng thực tế". Test 002 kiểm TC5 bằng một bộ đếm giả (cùng cách 001 kiểm thùng rác).

**Cộng dồn tổng (TC-G6, TC11):** hàm thuần `rollup(nodes, leaf_values) -> dict[id, int]` trong `services/code_tree.py`. Nhận cây và số tiền VND (số nguyên) của các nút, trả tổng của từng nút bằng tổng **các nút con** (đệ quy); nút lá lấy giá trị của chính nó; nút vừa có giá trị riêng vừa có con thì **từ chối** (lỗi lập trình, để 004 không vô tình cộng đôi). Không lưu tổng ở đâu. 004, 005, 006, 007 chỉ dùng hàm này.

## 5. Phân quyền và phạm vi code

- **Quyền thêm vào `permissions.py`:**
  - `projects.create`, `projects.edit`, `codes.edit` **đã có** từ 001.
  - Thêm `catalog.edit` (sửa danh mục mã chuẩn): QT, hoặc người thuộc phòng CCM **và** có vai trò TP hoặc NV ở ít nhất một dự án. Hàm `can()` cần mở rộng một chỗ nhỏ: với quyền phạm vi `system` có `ccm_only_roles`, tính cả vai trò theo dự án. Có test riêng.
  - Thêm cờ `can_edit_catalog` vào `GET /api/auth/me` (như `can_view_audit`) để menu hiện đúng.
- **Sửa dự án:** thông tin, ngưỡng, ngày, hạn NCR: QT và PM của dự án đó (`projects.edit`). **Đặt hoặc đổi PM/SM, đổi `period1_start`:** chỉ QT cho PM/SM; `period1_start` thì QT và PM nhưng chỉ khi chưa có kỳ chốt (mục 9). Mã dự án không đổi.
- **Xem cây mã của dự án:** mọi người có vai trò ở dự án. Phạm vi lọc bằng `get_scope()` và `can_access_code()` của 001:
  1. Với mỗi nút tính **phòng hiệu lực** = phòng khai riêng, nếu không có thì của tổ tiên gần nhất có khai.
  2. Người `all_codes` thấy hết; người khác thấy nút có phòng hiệu lực giao với phòng của mình, **và các tổ tiên của nút đó chỉ để hiện đường dẫn** (cờ `context_only=true`: hiện tên, không chọn được, không có số liệu). TC7: P.VT thấy code 30 cùng nút con, không thấy code 40.
  3. Lọc **ở máy chủ** (R14); giao diện không bao giờ nhận nút ngoài phạm vi. Ánh xạ mã lọc theo nút mà nó trỏ tới.
- **Điểm cần quyết (Q17, mục 16):** 001 chỉ cho `all_codes` các vai trò QS, PM/SM, CHT, TGĐ và người thuộc P.CCM. Vai trò **DT, KT, MH** không thuộc phòng nên sẽ thấy cây rỗng, trong khi họ cần chọn mã khi nhập hợp đồng và chi phí. Em đề nghị cho DT, KT, MH `all_codes` (chỉ thấy **tên mã**, số liệu vẫn tuân quyền riêng). CT và TP/NV vẫn giới hạn theo phòng.
- **Sửa cây mã dự án và ánh xạ:** `codes.edit` (QT, QS, TP/NV của P.CCM) ở dự án đó. **Danh mục chuẩn:** `catalog.edit`.
- Dự án ngoài phạm vi: 404 (không lộ tồn tại). Hành động không được phép: 403. Mọi `id` trong đường dẫn đều qua `require_project_visible` rồi kiểm nút **thuộc đúng dự án trong đường dẫn** (chặn đoán id sang dự án khác).
- Gỡ quyền hoặc gỡ phòng có hiệu lực ở yêu cầu kế tiếp (không lưu quyền trong phiên, như 001).

## 6. Nhập Excel (cây mã dự án, danh mục chuẩn, ánh xạ)

Dùng chung một khung `services/excel_import.py`, mỗi loại tệp khai: tên cột, hàm kiểm từng dòng, hàm ghi. Ba loại: `catalog_tree`, `project_tree`, `mappings`.

**Cột tạm, vì chưa có file mẫu (Q4).** Em **không đoán dạng cột của công ty**: đây là cột để chạy và kiểm được, đổi khi lão đại gửi mẫu vào `docs/mau/` (đổi cột chỉ sửa một bảng khai ở `excel_import.py`, không đụng quy trình):

| Loại | Cột (hàng 1 là tiêu đề, sheet đầu tiên) |
|---|---|
| Cây mã (chuẩn và dự án) | `Mã` · `Tên` · `Mã cha` (trống nếu là cấp 1) · `Đơn vị tính` (tuỳ chọn) · `Phòng` (mã phòng, nhiều phòng cách nhau dấu `;`, tuỳ chọn) |
| Ánh xạ | `Nguồn` (BRAVO, CONG_TRUONG, MA_CU, KHAC) · `Mã nguồn` · `Mã chi phí của dự án` |

Có nút **"Tải tệp mẫu"** (`GET /api/cost-codes/import-template?kind=`), máy chủ **tự sinh** bằng openpyxl từ bảng cột trên. Em không tải gì từ ngoài.

**Quy trình đúng spec 002 mục 6:**
1. Chọn tệp → gửi `mode=preview` (chưa ghi gì) → trả `{rows_read, errors:[{row, column, message}], sha256, can_commit}`.
2. Xem trước: bảng lỗi theo dòng (tiếng Việt, nêu cách sửa). Nút "Nhập" **vô hiệu khi còn lỗi** (có ghi chú vì sao).
3. Xác nhận → gửi lại cùng tệp với `mode=commit` + `expected_sha256` → máy chủ đọc lại, kiểm lại, **ghi tất cả trong một giao dịch hoặc không ghi gì** (TC10). Sai mã băm thì từ chối ("Tệp đã đổi so với bản xem trước, hãy xem trước lại").
4. Nhật ký: một mục `import.cost_tree` hoặc `import.mappings` có tên tệp, SHA-256, số dòng, người nhập (không chứa nội dung dòng). Từng nút tạo ra có nhật ký riêng như tạo tay (TC-G8).

**Kiểm bắt buộc theo dòng** (spec mục 6 bước 3): mã trùng (trong tệp và với cây hiện có), nút cha không tồn tại hoặc ở dòng sau (cho phép cha đứng sau con, em sắp xếp theo độ sâu), vòng lặp cha–con, độ sâu quá 4 cấp, mã cấp 1 ngoài dải, mã để trống, đơn vị tính lạ, mã phòng lạ, tên rỗng. Với ánh xạ: nguồn lạ, mã nguồn trùng trong tệp hoặc đã ánh xạ, nút đích không có.

**Giới hạn an toàn:** chỉ nhận `.xlsx` (kiểm cả đuôi và chữ ký ZIP `PK`; từ chối `.xlsm`, `.xls`); ≤ 10 MB (đọc từng phần, dừng khi vượt, không đọc hết rồi mới kiểm); **tổng dung lượng giải nén ≤ 100 MB** và ≤ 5.000 dòng dữ liệu (chặn "zip bomb" và bảng khổng lồ); mở bằng `read_only=True, data_only=True` (không chạy công thức, không đọc liên kết ngoài); ô công thức chỉ lấy giá trị đã lưu. Giá trị bắt đầu bằng `=`, `+`, `-`, `@` vẫn là chữ thường (giao diện chỉ hiển thị bằng `textContent`, không bao giờ `innerHTML`). Không ghi tệp ra đĩa; không đưa nội dung dòng vào log (quy tắc chung: tài liệu khách xử lý xong không để lại).

## 7. Tạo dự án và sao chép cây mã

`services/projects.py::create_project(db, actor, data, template_root_ids)` trong **một giao dịch**:
1. Kiểm dữ liệu (mục 3.1), kiểm mã trùng.
2. Tạo dự án, trạng thái `BAN_GIAO`.
3. Nếu có `pm_user_id`: gán vai trò `PM` (D1).
4. **Sao chép** các nhánh chuẩn được chọn (mặc định mọi nút cấp 1 đang dùng): chỉ nút **đang dùng** của chuẩn, giữ cấp, cha, đơn vị, thứ tự, **phòng mặc định** (sao thành phòng khai riêng của nút dự án), ghi `source_template_id`. Sao theo lô bằng một lượt đọc chuẩn rồi `bulk_insert` (cây nghìn nút vẫn dưới một giây).
5. Ghi nhật ký (`project.create`, kèm danh sách nhánh được sao).

Sau đó sửa chuẩn **không** đụng dự án (TC3, D8). Dự án thêm nút riêng (`is_custom=true`) ở cấp 2 đến 4. Không có API "đồng bộ lại từ chuẩn" ở đợt 1 (ghi ở mục 16 như điều em chưa làm).

**Đổi trạng thái:** `services/projects.py::transition(...)` có sẵn khung (bảng chuyển hợp lệ theo spec 000 mục 8) nhưng 002 **không có route nào gọi**; 003, 004, 005 mới gọi. Có test: không có API nhận `status`.

## 8. API (tiền tố `/api`)

Lỗi cùng dạng 001. Không có `DELETE` (TC-G9): "xoá" là `POST .../trash` đưa vào thùng rác, khôi phục qua `/api/trash/...` có sẵn.

| Nhóm | Đường dẫn | Ai |
|---|---|---|
| Dự án | `POST /projects` (tạo) · `PATCH /projects/{id}` (sửa, có `version`) · `GET /projects/{id}` (thêm trường mới và `permissions: {edit, set_pm, edit_codes}` để giao diện biết nút nào hiện) | QT tạo · QT và PM sửa · mọi người xem trong phạm vi |
| PM/SM | `POST /projects/{id}/pm` (đặt hoặc đổi PM/SM) | QT |
| Gợi ý người | `GET /users?role_hint=PM&q=` (đã có `GET /users` cho QT; thêm bản thu gọn `GET /users/lookup?q=` chỉ trả id, tên, email người **đang hoạt động**, cho người có quyền đặt PM) | QT |
| Danh mục chuẩn | `GET /cost-code-catalog` · `POST /cost-code-catalog` · `PATCH /cost-code-catalog/{id}` · `POST .../{id}/deactivate` · `POST .../{id}/activate` · `POST .../{id}/trash` · `PUT /cost-code-catalog/{id}/departments` | Đọc: người sửa được; ghi: `catalog.edit` |
| Cây mã dự án | `GET /projects/{id}/cost-codes` (đã lọc phạm vi, `?include_inactive=`) · `POST /projects/{id}/cost-codes` · `PATCH /projects/{id}/cost-codes/{cid}` (tên, mã, cha, đơn vị, thứ tự, có `version`) · `POST .../{cid}/deactivate` · `.../activate` · `.../trash` · `PUT .../{cid}/departments` | Đọc: theo phạm vi; ghi: `codes.edit` |
| Ánh xạ | `GET /projects/{id}/code-mappings` · `POST /projects/{id}/code-mappings` · `PATCH .../{mid}` · `POST .../{mid}/remove` · `GET /code-mapping-sources` | Đọc: theo phạm vi; ghi: `codes.edit` |
| Nhập Excel | `POST /cost-code-catalog/import` · `POST /projects/{id}/cost-codes/import` · `POST /projects/{id}/code-mappings/import` (multipart: `file`, `mode`, `expected_sha256`) · `GET /cost-codes/import-template?kind=` | Như quyền ghi tương ứng |
| Chọn mã khi nhập liệu | `GET /projects/{id}/cost-codes/pickable` (chỉ nút **đang dùng thật** và trong phạm vi, cho các ô chọn mã của 003 trở đi; TC6) | Theo phạm vi |

Danh sách phân trang kiểu 001 chỉ dùng cho ánh xạ và thùng rác; **cây mã trả cả cây một lần** (vài nghìn nút, JSON nhỏ) vì giao diện cần dựng cây. Có test với cây 3.000 nút để kiểm thời gian.

## 9. Các "móc" cho spec sau (không làm hành vi, chỉ để cắm)

| Móc | Ở đâu | Ai dùng |
|---|---|---|
| Bộ đếm sử dụng của nút | `services/code_usage.py::register` | 004, 005, 006 đăng ký để khoá đổi mã, chuyển nhánh, xoá (TC5) |
| "Dự án đã có kỳ chốt chưa" | `services/projects.py::register_period_guard(fn)`; mặc định trả `False` | 006 đăng ký; 002 dùng để chặn đổi `period1_start` (spec mục 2) |
| Ngưỡng đã đóng băng theo kỳ | chỉ **đọc** `threshold5_bp`, `threshold6_bp` hiện hành | 007 chụp lại lúc chốt kỳ (TC12 kiểm ở 007) |
| Chuyển trạng thái | `services/projects.transition` | 003 trở đi |
| Quy đổi mã nguồn → nút | `services/code_tree.py::resolve_source_code(db, project_id, source, source_code)` trả nút hoặc ném lỗi có gợi ý "Thêm vào ánh xạ" (TC8) | 003, 004, 006 khi nhập Excel |
| Cộng dồn tổng | `rollup()` | 004 trở đi (TC11) |
| Việc chờ tôi | Không có nhà cung cấp mới ở 002. Có một việc: "Dự án chưa có PM/SM" cho QT, đăng ký bằng `InboxProvider` của 001 | Trang việc chờ tôi |

## 10. Giao diện

Theo `.claude/rules/giao-dien-azb.md`. Nạp skill `ui-controls` trước khi viết form; chữ giao diện viết theo `design:ux-copy` và đặt trong `texts.js`; thành phần dùng lại của 001 (`table.js`, `select.js`, `datepicker.js`, `filepicker.js`, `dialogs.js`, `states.js`), **không** dùng hộp thoại gốc. Đường dẫn thật, không dấu `#` (quyết định 26/11/2026).

| Trang (đường dẫn) | Ai thấy menu | Nội dung |
|---|---|---|
| `/du-an` | mọi người có dự án | Danh sách dự án được thấy (mã, tên, PM/SM, trạng thái bằng chữ + biểu tượng). QT có nút **"Tạo dự án"** (hộp thoại nhiều bước: thông tin → PM/SM và kỳ → chọn nhánh mã sao chép) |
| `/du-an/thong-tin` | mọi người trong dự án đang chọn | Xem và sửa thông tin, ngưỡng, ngày, hạn NCR. Mã dự án chỉ đọc, kèm chú thích "không đổi được". Cảnh báo "Chưa có PM/SM" cho QT. Sửa trùng người khác thì báo 409, giữ nội dung đang gõ |
| `/du-an/ma-chi-phi` | người có dự án | Cây mã (thu mở được, bàn phím mũi tên), ô tìm theo mã/tên không dấu, bật "hiện nút ngừng dùng". Bấm nút → bảng chi tiết: tên, phòng (hiệu lực và khai riêng), nút con, ánh xạ trỏ vào. Nút thêm, sửa, ngừng dùng, xoá, nhập Excel chỉ hiện khi `permissions.edit_codes` |
| `/du-an/anh-xa-ma` | người có dự án | Bảng ánh xạ (nguồn, mã nguồn, mã chi phí, lọc theo nguồn); thêm, sửa, gỡ, nhập Excel. Đây cũng là nơi nút "Thêm vào ánh xạ" của 003/004/006 dẫn tới |
| `/quan-tri/danh-muc-ma` | `can_edit_catalog` | Cùng giao diện cây như trên nhưng cho danh mục chuẩn; có chú thích "Sửa ở đây không đổi dự án đã tạo" |

- **Thành phần mới** `ui/tree.js`: `role="tree"`/`treeitem`, `aria-expanded`, `aria-level`, di chuyển bằng ↑ ↓ ← →, Home/End, Enter mở chi tiết; thụt lề theo cấp nhưng **giới hạn bề ngang ở 375px** (cấp 3–4 không thụt thêm mà hiện đường dẫn "30 › 30.01" ở dòng phụ). Trên điện thoại, chi tiết nút mở **bên dưới cây** thay vì bên cạnh.
- Ô chọn phòng của nút: nhóm hộp tích (8 phòng, không cần ô chọn nhiều tuỳ biến), nhãn rõ "Phòng phụ trách (để trống = kế thừa từ nút cha)".
- Trang nhập Excel là một hộp thoại ba bước (chọn tệp → xem trước và lỗi → xác nhận), nút chính ghi động từ cụ thể ("Nhập 120 mã"), có "Tải tệp mẫu".
- Trạng thái luôn kèm chữ và biểu tượng, không chỉ màu. Thông báo lỗi nêu cách sửa. Mọi hộp xác nhận `await`.
- Sau khi viết: kiểm 375px (skill `mobile-check`), cập nhật `docs/kiem-tra-375px.md`; tăng `?v=` trong HTML.

## 11. Cấu trúc thêm vào thư mục

```
backend/
  cost_codes.py              hằng số: nguồn ánh xạ, đơn vị tính, trạng thái dự án, dải mã cấp 1
  models/cost_code.py        CostCodeTemplate, TemplateCodeDepartment, ProjectCostCode, ProjectCodeDepartment, CodeMapping
  services/code_tree.py      kiểm tra cây, phòng hiệu lực, lọc phạm vi, rollup(), resolve_source_code()
  services/code_usage.py     sổ bộ đếm sử dụng
  services/catalog.py        danh mục chuẩn
  services/projects.py       tạo, sửa, đặt PM/SM, sao chép cây, transition()
  services/code_mappings.py  ánh xạ
  services/excel_import.py   khung nhập Excel + ba loại tệp
  routes/catalog.py  routes/project_codes.py  routes/code_mappings.py  (routes/projects.py mở rộng)
migrations/versions/0006_du_an_ma_chi_phi.py
frontend/static/js/pages/  projects.js  project-info.js  cost-codes.js  code-mappings.js  catalog.js
frontend/static/js/ui/tree.js
tests/  conftest.py (thêm fixture make_tree, make_template) + test_002_*.py
docs/huong-dan/  05-du-an-va-ma-chi-phi.md  06-nhap-excel-ma-chi-phi.md  (và cập nhật 02, 04)
```

## 12. Ánh xạ tiêu chí → test

Mỗi TC có test mang mã `tcN`. File: `test_002_projects.py`, `test_002_templates.py`, `test_002_codes.py`, `test_002_mappings.py`, `test_002_import.py`, `test_002_static_ui.py`.

| TC | Test | Cách kiểm |
|---|---|---|
| TC1 | `test_tc1_project_validation` | Thiếu tên; mã trùng (cả "hn-01" với "HN-01"); mã quá 20 hoặc có ký tự lạ; `period1_start` không phải thứ Hai; ngày kết thúc trước ngày bắt đầu; ngưỡng ngoài 0–100; thông báo nêu **tên trường** sai |
| TC2 | `test_tc2_new_project_is_handover_with_tree_copy` | Trạng thái `BAN_GIAO`; số nút sao chép đúng; người không phải QT (kể cả PM, QS) nhận 403 |
| TC3 | `test_tc3_catalog_change_does_not_touch_existing_project` | Tạo dự án, sửa tên, mã, ngừng dùng và thêm nút ở chuẩn, so sánh nguyên cây dự án trước và sau |
| TC4 | `test_tc4_max_four_levels_and_unique_code` | Nút cấp 5 bị từ chối cả ở tạo tay, chuyển nhánh lẫn nhập Excel; mã trùng khác hoa thường bị từ chối; hai yêu cầu cùng lúc cũng chỉ một thành công (chỉ mục duy nhất) |
| TC5 | `test_tc5_used_code_is_locked` | Bộ đếm giả > 0: đổi mã, đổi cha, xoá bị từ chối; đổi tên, ngừng dùng thành công và có nhật ký |
| TC6 | `test_tc6_inactive_code_hidden_for_new_entries` | `pickable` không có nút ngừng dùng (kể cả con của nút bị ngừng); `GET` kèm `include_inactive` vẫn trả |
| TC7 | `test_tc7_department_scope_end_to_end` | **Kiểm đầu cuối TC8 của 001:** code 30 gắn VT; người P.VT thấy 30 và con, không thấy 40, thấy tổ tiên chỉ để hiện đường (`context_only`); P.CCM thấy hết; ánh xạ trỏ vào nút ngoài phạm vi cũng không lộ; gọi thẳng `id` nút ngoài phạm vi nhận 404; nút của dự án B gọi bằng đường dẫn dự án A nhận 404 |
| TC8 | `test_tc8_mapping_resolves_or_suggests` | Mã "A12" → nút X; mã chưa ánh xạ trả lỗi kèm gợi ý "Thêm vào ánh xạ" (có trường `suggest_mapping`) |
| TC9 | `test_tc9_one_source_code_one_node` | Hai nút cho cùng (nguồn, mã) bị từ chối; hai mã nguồn cùng nút được; gỡ rồi thêm lại được |
| TC10 | `test_tc10_excel_import_all_or_nothing` | Tệp có lỗi: preview đủ lỗi theo dòng, commit bị từ chối, CSDL không đổi dòng nào; sửa tệp: ghi đủ tất cả; sai `expected_sha256` bị từ chối; có mục nhật ký lô nhập |
| TC11 | `test_tc11_parent_total_equals_children` | `rollup()` trên cây 4 cấp với số VND lớn; thêm một nút con thì tổng cha tăng đúng; nút vừa có giá trị vừa có con bị từ chối |
| TC12 | (kiểm ở 007) | Móc ngưỡng chỉ đọc; 002 kiểm đổi ngưỡng không đổi dòng nào khác |

**Tiêu chí đề nghị thêm vào spec (mục 15, A5):**

| TC | Nội dung | Test |
|---|---|---|
| TC13 | Tệp tải lên sai loại, quá 10 MB, ZIP phình to hoặc quá 5.000 dòng bị từ chối trước khi đọc kỹ, thông báo nêu cách sửa; không để lại tệp tạm | `test_tc13_excel_upload_limits` |
| TC14 | Đặt PM/SM: người phải đang hoạt động; vai trò `PM` được gán cùng giao dịch; đổi PM không gỡ PM cũ; chỉ QT làm được | `test_tc14_set_pm_assigns_role` |
| TC15 | Ngừng dùng nút cha thì cả nhánh không còn "đang dùng"; bật lại thì trở lại | `test_tc15_deactivate_branch` |
| TC16 | Chuyển nút sang cha khác: chặn vòng lặp, vượt cấp, chuyển vào nhánh của chính nó | `test_tc16_move_rules` |
| TC17 | Nút xoá vào thùng rác khôi phục đúng chỗ, đúng quyền; mã được giữ chỗ khi nút ở thùng rác | `test_tc17_trash_and_restore_code` |
| TC18 | Danh mục chuẩn: chỉ QT và TP/NV của P.CCM sửa được; QS, PM/SM, người phòng khác nhận 403 | `test_tc18_catalog_permission` |

**Tiêu chí chung kế thừa:** TC-G1/G5/G8/G9 (các bài quét tĩnh của 001 tự áp dụng cho trang và route mới; riêng TC-G8 cần khai thêm các route ghi vào bảng `AUDITED_WRITES`), TC-G2 (mọi route mới đòi đăng nhập, quét OpenAPI), TC-G3 (TC7 ở trên), TC-G4 (kiểm 375px), TC-G6 (TC11), TC-G10, TC-G11, TC-G12 (`test_tc_g12_project_and_code_edit_conflict`: hai người cùng sửa một dự án và một nút, người sau nhận 409).

## 13. Thứ tự làm và cách chia commit

Một giai đoạn một commit trên nhánh `claude/002-du-an-ma-chi-phi`, test xanh mới sang giai đoạn sau, tài liệu cùng commit. Hết 002 thì `commit-merge` vào `main` **sau khi lão đại nghiệm thu**.

- **A. Dữ liệu:** `cost_codes.py`, mô hình, migration 0005 (cột mới, bảng mới, dữ liệu khởi tạo), fixture `conftest`, test migration lên rồi xuống.
- **B. Lõi cây mã:** `services/code_tree.py` (mọi quy tắc mục 4, phòng hiệu lực, lọc phạm vi, `rollup`, `resolve_source_code`), `code_usage.py`. Toàn hàm thuần có test dày (TC4, TC5, TC11, TC15, TC16).
- **C. Dự án:** mở rộng `routes/projects.py`, `services/projects.py` (tạo, sửa, đặt PM/SM, sao chép cây, khung `transition`), `catalog.edit`, `can_edit_catalog`, mở rộng `can()`. (TC1, TC2, TC3, TC14, TC18, TC-G12.)
- **D. Danh mục chuẩn và cây mã dự án:** `services/catalog.py`, các route cây, phòng, thùng rác (đăng ký `TrashType`), nhật ký. (TC6, TC7, TC17.)
- **E. Ánh xạ và nhập Excel:** `code_mappings.py`, `excel_import.py`, tệp mẫu, giới hạn an toàn. (TC8, TC9, TC10, TC13.)
- **F. Giao diện:** `tree.js`, các trang mục 10, chữ trong `texts.js`, menu, việc chờ tôi "Dự án chưa có PM/SM", quét tĩnh.
- **G. Hoàn thiện:** kiểm 375px và trợ năng (cây, hộp tích phòng), rà soát bảo mật phần tải tệp lên (`docs/ra-soat-002.md`), bộ hướng dẫn, `nghiem-thu.md`, cập nhật `README.md`, `CLAUDE.md`, `.env.example` (nếu có biến mới), `docs/quyet-dinh.md`, `specs/README.md`; ảnh chụp gửi lão đại xem; chờ duyệt rồi gộp.

## 14. Tài liệu cùng commit

- `docs/huong-dan/05-du-an-va-ma-chi-phi.md` (QT và PM/SM: tạo dự án, đặt PM/SM, ngưỡng; QT và P.CCM: danh mục chuẩn, gắn phòng, nút ngừng dùng; QS: ánh xạ mã; có ảnh chụp).
- `docs/huong-dan/06-nhap-excel-ma-chi-phi.md` (bảng cột mẫu, quy trình xem trước, các lỗi thường gặp và cách sửa; **ghi rõ cột là tạm cho tới khi có file mẫu**).
- Cập nhật `02-quan-tri-nguoi-dung.md` (gán PM/SM ở hai nơi), `04-lap-trinh-vien.md` (thêm một nguồn ánh xạ, thêm một bộ đếm sử dụng, thêm một đơn vị tính, `rollup`, `resolve_source_code`), `03-cai-dat-may-chu.md` (chạy `scripts\migrate.bat` lên 0005, giới hạn tải tệp).
- `docs/so-do-ky-thuat.md` (mô hình dữ liệu thêm các bảng mới), `docs/lo-trinh.md`.

## 15. Điểm cần lão đại duyệt: sửa spec 002 và 000

Chưa duyệt thì em chưa viết mã phần liên quan. Duyệt xong em sửa spec trước, ghi vào `docs/quyet-dinh.md` kèm ngày.

| # | Đề nghị | Vì sao |
|---|---|---|
| A1 | Spec 002 mục 3: nút của danh mục chuẩn có thêm **phòng phụ trách mặc định**, được sao sang dự án khi tạo | Spec 002 mục 4 bắt mỗi nút dự án gắn phòng nhưng không nói gắn từ đâu. Không có mặc định thì mỗi dự án mới phải gắn tay hàng chục code, và TC7 không kiểm được ngay |
| A2 | Spec 000 mục 7 và 002 TC7: DT, KT, MH thấy **toàn bộ cây mã** (chỉ tên mã) | Không thuộc phòng nào nên nếu giữ nguyên họ thấy cây rỗng, không nhập được hợp đồng hay chi phí (Q17) |
| A3 | Spec 000 mục 7 hàng "Sửa cây mã chi phí, ánh xạ mã" tách rõ: **danh mục chuẩn** do QT và TP/NV của P.CCM; **cây mã dự án và ánh xạ** do QT, QS và TP/NV của P.CCM | Spec 002 mục 3 và mục 4 đã nói hai mức khác nhau nhưng bảng quyền chỉ có một hàng |
| A4 | Spec 002 mục 6: ghi cột Excel **tạm** (mục 6 của plan) và cho phép tải tệp mẫu do máy chủ sinh | Chưa có file mẫu (Q4); cột chốt khi nhận mẫu |
| A5 | Thêm TC13 đến TC18 vào spec 002 (bảng ở mục 12) | Các hành vi này đã nằm trong spec nhưng chưa có tiêu chí đo được: giới hạn tệp, đặt PM/SM, ngừng dùng nhánh, chuyển nút, thùng rác, quyền danh mục |
| A6 | Spec 002 mục 2: mã dự án chữ hoa, chỉ `A-Z 0-9 - _ .`, 2–20 ký tự (Q12 mặc định); phần trăm nhận 2 chữ số thập phân | Q12 chưa trả lời; định dạng chặt giúp ánh xạ và tìm kiếm không dính ký tự lạ. Lưu số nguyên "phần vạn" (D2) |

## 16. Rủi ro, điều chưa làm, câu hỏi còn mở

| Rủi ro hoặc việc chưa làm | Cách xử lý |
|---|---|
| **Cột Excel là cột tạm** (Q4) | Khung nhập tách riêng bảng khai cột; đổi khi có mẫu. Hướng dẫn ghi rõ |
| **Q3 định dạng mã** chưa rõ | Chỉ ép ≤ 30 ký tự, không dấu cách đầu cuối; dải số chỉ ép ở cấp 1. Siết thêm khi có mẫu |
| **Q1 code 80 và code 60** chưa rõ | 80 giữ tên "(Chưa đặt tên)" không phòng; 60 giao CCM. QT sửa không cần đổi mã nguồn |
| Cây rất lớn làm trang chậm | Trả cả cây một lần nhưng nhỏ gọn; dựng DOM theo nhánh đang mở; có test 3.000 nút |
| Tải tệp xlsx độc hại (zip bomb, công thức, đường dẫn tệp) | Giới hạn mục 6, mở `read_only` và `data_only`, không ghi đĩa; ghi vào `docs/ra-soat-002.md` |
| Hai người cùng thêm một mã | Chỉ mục duy nhất ở CSDL là chốt chặn cuối; lỗi 409 hoặc 422 có nội dung dễ hiểu |
| Chỉ mục duy nhất từng phần chưa chạy trên PostgreSQL | Dùng đúng cú pháp `postgresql_where` song song `sqlite_where`; **vẫn nằm trong danh sách "PostgreSQL chưa kiểm"** (001) |
| Chưa có "đồng bộ lại từ danh mục chuẩn" cho dự án đã tạo | Cố ý (TC3: dự án không đổi bất ngờ). Nếu cần sau này thì là tính năng riêng, xem trước từng thay đổi |
| Sau khi duyệt A2, đổi `get_scope()` của 001 | Có test hồi quy cho các vai trò; ghi vào `docs/quyet-dinh.md` |

**Câu hỏi mới cho lão đại:**
- **Q17:** DT, KT, MH có thấy toàn bộ cây mã không (đề nghị A2)?
- **Q18:** Danh sách nguồn ánh xạ và danh sách đơn vị tính ban đầu có đúng không? Em đề nghị nguồn: Bravo, Excel công trường, mã cũ của công ty, nguồn khác; đơn vị: m, m2, m3, kg, tấn, cái, bộ, ca, giờ, công, tháng, trọn gói (lão đại thêm bớt được ngay, hoặc đợi file mẫu).

Câu hỏi cũ liên quan, vẫn dùng giá trị mặc định: Q1, Q3, Q4, Q9, Q12 (ở `specs/000-tong-quan/spec.md` mục 14).
