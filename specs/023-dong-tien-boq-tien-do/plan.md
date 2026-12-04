# 023 – Kế hoạch kỹ thuật: dòng tiền từ BOQ và tiến độ tổng

- Ngày lập: 04/12/2026 · Trạng thái: **bản nháp, chờ lão đại duyệt** · Theo `spec.md` cùng thư mục (đã duyệt 04/12/2026; Q23-1..5 dùng mặc định)
- Thứ tự làm: **A (phép tính thuần) → B (dữ liệu + nhập Excel) → C (đọc, đối chiếu, quyền) → D (giao diện) → E (tài liệu)**. Mỗi phần xong là test xanh.

## 1. Nguyên tắc kỹ thuật
1. **Số tuần không lưu** (TC-G6). Chỉ lưu thứ người dùng nhập: hạng mục (tiến độ) và dòng BOQ. Tuần, kỳ, tháng, luỹ kế tính khi đọc bằng hàm thuần ở `services/cashflow.py`, dùng lại `services/weeks.py` (tuần thứ Hai–Chủ nhật, `aggregate` gộp tuần/kỳ/tháng, tổng luôn bằng nhau).
2. **Toàn số nguyên, không dùng số thực** cho tiền: đường cong tính bằng số hữu tỉ nguyên (xem 3.1), nên kết quả giống nhau trên mọi máy và tổng khớp tuyệt đối.
3. **Không sửa đè**: nhập lại file là bản mới (`number` tăng); bản cũ giữ, đọc lại được. Không có bước duyệt (spec không đòi), nên **không** dùng quy trình duyệt của 013.
4. **Không đụng B1/B2**: không đọc ghi bảng Rev, kế hoạch tuần. Chỉ **đọc** tổng Rev hiệu lực và giá trị hợp đồng để đối chiếu.
5. Máy chủ lọc quyền trước khi trả số (không gửi rồi mới ẩn).

## 2. Thay đổi dữ liệu: migration `0029_ke_hoach_dong_tien`
Không import mã ứng dụng; `tests/test_schema_check.py` vẫn xanh.
- `cashflow_plans` (BaseEntity): `project_id` FK (index), `number` int (số bản; cột `version` của BaseEntity là khoá lạc quan, nên không dùng tên đó), `filename` (255), `sha256` (64), `note` (nullable). Duy nhất (`project_id`, `number`) khi chưa xoá (chỉ mục từng phần như `uq_profit_plans_revision`).
- `cashflow_items` (BaseEntity): `plan_id` FK (index), `code` (60, mã hạng mục), `name` (300), `start_date`, `end_date`. Duy nhất (`plan_id`, `code`).
- `cashflow_boq_lines` (BaseEntity): `plan_id` FK (index), `item_code` (60), `seq` (30), `name` (500), `unit` (30, null), `qty_milli` (BigInteger, như `boq_lines`), `rev_unit_price`, `rev_amount`, `cost_unit_price`, `cost_amount` (BigInteger, VND). Thành tiền là số **hệ thống tính** = khối lượng × đơn giá làm tròn đồng (kế thừa TC3 của 003), lưu để đối chiếu với cột thành tiền trong file.
- Mô hình ở `backend/models/cashflow.py`, thêm vào `models/__init__.py`. Xoá bản = chuyển Thùng rác (`deleted_at`), không xoá cứng; sau khi xoá bản mới nhất thì bản trước đó thành "bản hiện hành".

## 3. Backend

### 3.1 Phép tính thuần (`services/cashflow.py`)
- `cum(T, a, D)`: tiền luỹ kế sau `a` ngày trong tổng `D` ngày = `T × (3a²D − 2a³) // D³` (chia **xuống**, số nguyên). Đây là `T × F(a/D)` với `F(x) = 3x² − 2x³`. Tính bằng `int` Python (không tràn). `cum(T, 0, D) = 0`, `cum(T, D, D) = T` đúng.
- `spread(T, start, end) -> {thứ Hai: số tiền}`: `D = (end − start).days + 1`; với mỗi tuần giao khoảng `[start, end]`, `a1` = số ngày của khoảng nằm **trước** đầu phần giao, `a2` = sau phần giao; tiền tuần = `cum(T, a2, D) − cum(T, a1, D)`. Vì luỹ kế làm tròn xuống và `cum(T, D, D) = T`, **tuần cuối nhận phần dư**, tổng tuần đúng bằng `T` (TC1, TC3). Hạng mục trong một tuần: cả `T` vào tuần đó (TC2). `T = 0`: không sinh tuần.
- `build(items, lines) -> {revenue: {tuần: số}, cost: {tuần: số}}`: cộng `spread` của từng hạng mục, thu từ `rev_amount`, chi từ `cost_amount`, **cùng lịch** (Q23-2). Hàm thuần nhận danh sách đơn giản, không đụng CSDL, để test nhanh.
- `series(plan_data, mode, p1_start)`: thêm thuần thu, chi, thuần = thu − chi, luỹ kế từng dãy cho `week|period|month` qua `weeks.aggregate`. Kỳ cần `p1_start` (ngày bắt đầu kỳ 1 của dự án, 002); dự án chưa khai thì không có chế độ "kỳ" (giao diện ẩn nút, API trả 422 rõ lý do).
- **Chỉ số dẫn xuất** (không lưu): `peak_funding` = giá trị thấp nhất của thuần luỹ kế (âm = số vốn phải ứng trước) cùng tuần xảy ra; `peak_cost_week`; tổng thu, tổng chi, chênh.

### 3.2 Nhập Excel hai trang tính
`excel_import.read_sheet` hiện chỉ đọc trang đầu. Thêm tham số `sheet: str | None = None` (tên chọn theo `_fold`, không phân biệt hoa thường/dấu; mặc định trang đầu nên **mọi chỗ gọi cũ không đổi**). `cashflow.import_plan`:
1. `check_upload` một lần, rồi đọc trang **BOQ** và trang **Tiến độ tổng** (tên chấp nhận: "BOQ"; "Tiến độ tổng", "Tien do tong"). Thiếu trang: lỗi nêu đúng tên trang cần.
2. Cột trang BOQ: **Mã hạng mục***, STT, **Nội dung***, ĐVT, **Khối lượng***, **Đơn giá CĐT**, **Đơn giá ngân sách**, Thành tiền CĐT, Thành tiền ngân sách (hai cột thành tiền không bắt buộc; có thì phải khớp khối lượng × đơn giá, lệch là lỗi dòng, TC5). Cột trang Tiến độ: **Mã hạng mục***, Tên hạng mục, **Bắt đầu***, **Kết thúc***. Đây là **cột tạm** như mọi file mẫu khác (Q4), sửa ở hằng `BOQ_COLUMNS`, `ITEM_COLUMNS`.
3. Dùng lại hàm đọc số, ngày, khối lượng của `b0_import.py` và `imports_common` (không chép lại); thành tiền làm tròn đồng như 003.
4. Kiểm, **gom mọi lỗi theo dòng và theo trang** (cột `sheet` thêm vào `RowError.column` dạng "BOQ · Mã hạng mục"): mã hạng mục trùng ở trang tiến độ; dòng BOQ có mã không có trong tiến độ; hạng mục trong tiến độ không có dòng BOQ; ngày trống/sai; kết thúc < bắt đầu; khối lượng/đơn giá âm hoặc không phải số; thành tiền lệch.
5. `preview`: chưa ghi gì, trả `{rows_read, errors, warnings, sha256, can_commit, summary: {items, boq_lines, revenue, cost}}`. `commit`: gửi lại đúng file kèm SHA-256 (như mọi nhập Excel khác), kiểm lại, ghi **tất cả hoặc không gì**: tạo `cashflow_plans` mới `number = max + 1`, các hạng mục, các dòng BOQ; ghi nhật ký (`audit`, hành động `cashflow.import`); cảnh báo "Tệp này đã nhập ngày …" dùng `ImportBatch` kind `cashflow` như khung chung, **lưu tệp gốc** (`keep_original`) để truy vết.
6. Giới hạn: `IMPORT_MAX_BYTES`, `MAX_ROWS` mỗi trang như khung chung; tối đa 500 hạng mục (hằng `MAX_ITEMS`) để biểu đồ và bảng còn đọc được.
7. Không yêu cầu hạng mục thuộc khoảng ngày dự án; ngoài khoảng chỉ **cảnh báo** (ví dụ "Hạng mục A kết thúc sau ngày hoàn thành dự kiến của dự án"), không chặn.

### 3.3 Đọc, đối chiếu, quyền
- Khoá quyền mới (khai ở `permissions.py`, kèm spec 000 mục 7 cho khớp): `cashflow.edit` = `_p(R.QS, R.PM)` (nhập file); `cashflow.view` = `_p(R.QS, R.PM, R.TGD, ccm_only=(R.TP, R.NV))` (giống `profit.view`). QT làm được mọi việc theo `can()`. Lý do chọn: kế hoạch thu chi là số **toàn dự án**, không tách theo mã chi phí nên không thể lọc theo phòng; ai chỉ thấy mã phòng mình (CHT, TP/NV ngoài phòng CCM) **không** được xem (sửa TC8, xem 6).
- Thao tác dùng `can()` và `project_ctx` như `routes/profit_plan.py`; dự án không thấy trả 404 (không lộ).
- Đối chiếu (cảnh báo, không chặn; TC7, TC9): `revenue_vs_contract` so tổng thu với `contracts.value` (B0) và `cost_vs_rev` so tổng chi với tổng Rev **đang hiệu lực** (dùng hàm lấy Rev hiệu lực có sẵn của `services/b1.py`, kể cả Rev sinh từ B5; chưa có thì trả `null` kèm chữ "Chưa có để đối chiếu"). Mỗi mục trả `{base, other, diff}`.
- API (`routes/cashflow.py`, đăng ký trong `app.py`; đường dẫn tĩnh đặt **trước** đường có `{number}`):
  - `GET /api/projects/{id}/cashflow?mode=week|period|month&number=` → bản hiện hành (hoặc bản chỉ định) kèm dãy, chỉ số, đối chiếu, danh sách hạng mục.
  - `GET /api/projects/{id}/cashflow/versions` → các phiên bản (số, ngày, người nhập, tên tệp, tổng thu/chi).
  - `GET /api/projects/{id}/cashflow/import-template` → file mẫu hai trang (kèm trang hướng dẫn và 3 dòng ví dụ ẩn số liệu thật).
  - `POST /api/projects/{id}/cashflow/import` (multipart: `file`, `mode`, `expected_sha256`).
  - `POST /api/projects/{id}/cashflow/{number}/remove` → Thùng rác (cần `cashflow.edit`).
  - `GET /api/projects/{id}/cashflow/export` → Excel kết quả theo tuần (thu, chi, thuần, luỹ kế) để chị gửi lại người khác.
- Mã lỗi/thông điệp tiếng Việt đặt ở `messages.py` (nói rõ cách sửa).

### 3.4 Ngoài tính năng nhưng phải rà
- `services/trash.py`: thêm loại `cashflow_plan` để khôi phục từ Thùng rác.
- `services/projects.py`: dự án đã `DONG` vẫn **đọc** được, **không nhập** bản mới (như các bước khác, dùng đúng thông báo sẵn có).
- Xoá dự án vào Thùng rác kéo theo bản dòng tiền (theo cách các bảng khác của dự án đang làm).

## 4. Frontend

### 4.1 Cổng giao diện (`.claude/rules/truoc-khi-code-giao-dien.md`, 6 ý của bước 2)
1. **Ai làm gì**: QS/PM tải file mẫu, nhập file, đọc lỗi, xem dòng tiền; TGĐ/CCM chỉ xem. Việc chính: xem dòng tiền tuần và biết **tuần nào chi vượt thu**.
2. **Bố cục**: một **hero** (số lớn: *vốn phải ứng trước cao nhất* = thuần luỹ kế thấp nhất, kèm tuần xảy ra; câu kết luận), một **dải** `moneyStrip` (Tổng thu · Tổng chi · Chênh · Tuần chi cao nhất), rồi **biểu đồ** thu/chi theo tuần kèm đường luỹ kế thuần, rồi **bảng** theo tuần/kỳ/tháng, rồi danh sách phiên bản. Không dựng cụm ô `.stat` cùng cỡ.
3. **Dùng lại**: `ui/import-dialog.js` (xem trước, lỗi theo dòng, SHA-256), `ui/money-strip.js`, `ui/charts.js` (cột + đường; nếu chưa vẽ được cột đôi cùng đường luỹ kế thì **mở rộng `charts.js`**, không tạo bộ vẽ mới), `dataTable`, `moneyWords/money` (`fmt.js`), hộp xác nhận `confirmBox`. **Làm mới**: chỉ trang `pages/cashflow.js` và phần thuần `ui/cashflow-model.js` (chọn nhãn, tô tuần âm).
4. **Trạng thái**: đang tải, **rỗng** (chưa có bản: nói cần gì, nút tải mẫu + nhập), lỗi (nút thử lại), **không có quyền** (câu rõ), nhiều dữ liệu (nhiều tuần: biểu đồ cuộn ngang **trong khung**, bảng cột Tuần dính trái), kỳ không khả dụng (chưa khai kỳ 1: ẩn nút Kỳ kèm chú thích).
5. **Chữ** ở `texts.js` nhóm `cashflow` theo skill `design:ux-copy`: nút "Nhập file", "Tải file mẫu", "Xuất Excel", câu hỏi hero "Dự án cần ứng trước tối đa bao nhiêu?"; lỗi nêu dòng, cột, cách sửa.
6. **Điểm nhấn duy nhất**: hero số vốn ứng trước + vạch tuần đáy trên đường luỹ kế. Phần còn lại yên tĩnh.
- Màu dãy dùng `--viz-1..3` (thu xanh, chi cam, đường luỹ kế xanh ngọc), kiểm bằng `validate_palette.js` của skill `dataviz` ở sáng và tối; thuần âm dùng **chữ + dấu −**, không chỉ màu (nguyên tắc trạng thái). Nhãn số hiện sẵn trên đầu cột chính, có bảng ẩn cho trình đọc màn hình.
- Chuyển động: chỉ cột hiện từ đáy một lần trong `prefers-reduced-motion: no-preference`; không chạy lặp.

### 4.2 Tệp và định tuyến
- `pages/cashflow.js` (route `/du-an/dong-tien`, thêm vào danh sách ở `shell.js`), mục **Dòng tiền** đặt ở nhóm *Dự án đang chọn* **ngoài** đường ray B0–B7 (không phải bước của vòng lặp), ngay sau Thông tin dự án; chỉ hiện khi người dùng có `cashflow.view` (cờ `state.canViewCashflow` từ `/auth/me` như `canViewReport`). Chốt vị trí cuối khi đọc `navLinks()` lúc code.
- `ui/cashflow-model.js` thuần (đổi dãy API → dữ liệu vẽ, tìm tuần đáy, định dạng nhãn tuần "30/11–06/12"), test ở `tests/js/cashflow.test.mjs`.
- `ui/import-dialog.js`: nếu hộp chưa hiện được cột `sheet` thì thêm tham số hiển thị nhãn trang trong cột "Vị trí", không đổi hành vi cũ.
- Sửa JS/CSS thì **tăng `?v=`** trong html; CSP: không `style=`, không `<script>` nội tuyến; cấm `alert/confirm/prompt` (test `test_no_native_dialogs` giữ).

## 5. Kiểm thử (mã TC khớp `spec.md` mục 7)
| File | Nội dung |
|---|---|
| `tests/test_023_cashflow.py` | TC1–TC9 qua API và hàm thuần: tổng tuần = T cho nhiều bộ (T lẻ, D = 1, 2, 7, 8, 100 ngày, bắt đầu giữa tuần, T = 0, T rất lớn); hình S (tuần giữa lớn nhất, đối xứng khi D chẵn tuần); thu/chi tách vùng; mọi loại lỗi file; version tăng và bản cũ còn; cảnh báo lệch hợp đồng/Rev (Rev lập ở B1 **và** Rev sinh từ B5; dự án chưa hợp đồng/Rev); quyền theo vai (QT, QS, PM, TGĐ, CHT, TP phòng khác, DT, người ngoài dự án → 404); dự án `DONG` chỉ đọc; Thùng rác khôi phục |
| `tests/test_023_import_sheets.py` | `read_sheet(sheet=...)` chọn đúng trang, tên trang lệch dấu/hoa thường, thiếu trang, file một trang, cột thiếu; gọi cũ không `sheet` vẫn đọc trang đầu (giữ hành vi) |
| `tests/js/cashflow.test.mjs` | `cashflow-model.js` |
| `tests/test_023_static_ui.py` | không `alert/confirm/prompt`, không `style=`, `?v=` đã tăng, không màu cứng ngoài token |
Test dựng CSDL tạm bằng Alembic (`template_db`), tự cô lập `.env`; tên hàm tiếng Anh. Chạy **toàn bộ** `scripts\test.bat` trước khi báo xong. Mỗi lỗi tìm thấy khi thử thật thêm test giữ lỗi.

## 6. Thay đổi so với spec (sửa spec trước khi code, ghi `docs/quyet-dinh.md`)
- **TC8** viết lại cho khớp quyền: bỏ "người chỉ thấy phòng mình không nhận số chi phòng khác", thay bằng "người chỉ thấy mã phòng mình không có quyền xem Dòng tiền (403)". Lý do: BOQ không gắn mã chi phí nên không lọc theo phòng được.
- **Mục 6 (Giao diện)** thêm chỉ số **vốn phải ứng trước cao nhất** (thuần luỹ kế thấp nhất) làm hero và nút **Xuất Excel**.
- **Mục 4** ghi rõ cách làm tròn: luỹ kế làm tròn xuống, tuần cuối nhận phần dư (kết quả vẫn "tổng đúng bằng T").
- Thêm hai khoá quyền `cashflow.view`, `cashflow.edit` vào bảng quyền ở 000 mục 7.

## 7. Bảng trường hợp phải kiểm (theo `.claude/rules/lam-ky-truoc-khi-chot.md`)
| Trục | Ô phải có test hoặc lần thử thật |
|---|---|
| Vai trò | QT, QS, PM, TGĐ, CHT, TP/NV trong và ngoài CCM, DT, người ngoài dự án |
| Trạng thái dự án | Bàn giao, Lập ngân sách, Lập kế hoạch, Thực hiện (nhập được); `DONG` (chỉ đọc) |
| **Nguồn Rev để đối chiếu** | Rev lập ở B1 (Rev01), Rev sinh từ B5 (Rev02+), chưa có Rev |
| Dữ liệu | Rỗng; một hạng mục; 500 hạng mục; T = 0, T lẻ, T cực lớn; ngày quá khứ/tương lai; khoảng 1 ngày; qua ranh giới tháng/năm (30/11, 31/12); năm nhuận |
| Thứ tự thao tác | Nhập lại cùng file (cảnh báo), nhập bản mới rồi xoá bản mới (bản cũ trở lại hiện hành), hai người nhập cùng lúc (`number` duy nhất → người sau nhận 409 kèm hướng dẫn tải lại) |
| Giao diện | Sáng/tối, 375px, rỗng, tải, lỗi, không quyền, nhiều tuần |

## 8. Rủi ro và việc cần theo dõi
- **Đường cong là giả định** (Q23-1): khi lão đại cho biết kiểu thực tế (lệch về đầu hoặc cuối), chỉ đổi hàm `cum` và test TC1; cấu trúc dữ liệu không đổi.
- Cột file mẫu là tạm (Q4); khi chị CCM gửi file thật chỉ sửa hằng cột và hướng dẫn.
- Chưa đo hiệu năng với 500 hạng mục × hàng trăm tuần (phép tính nhẹ, nhưng vẫn đo lúc code); chưa thử PostgreSQL.
- Chưa nối B2 (Q23-4); nếu sau này đổ kế hoạch chi vào B2 cần thêm cột mã chi phí ở vùng ngân sách: spec riêng.

## 9. Tài liệu đi cùng (cùng commit)
`docs/huong-dan/23-ke-hoach-dong-tien.md`; `docs/huong-dan/01` (menu mới); `docs/nghiep-vu.md` và `docs/so-do-ky-thuat.md` (mô hình dữ liệu); `docs/kiem-tra-375px.md`; `specs/000-tong-quan/spec.md` mục 7 (hai khoá quyền); `.claude/rules/giao-dien-azb.md` (màn mới); `CLAUDE.md` (dòng trạng thái); `specs/README.md` và `docs/quyet-dinh.md`.
