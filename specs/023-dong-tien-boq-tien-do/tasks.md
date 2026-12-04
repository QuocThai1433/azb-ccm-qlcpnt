# 023 – Danh sách việc: dòng tiền từ BOQ và tiến độ tổng

- Ngày lập: 04/12/2026 · Trạng thái: **bản nháp, chờ lão đại duyệt** · Theo `spec.md` và `plan.md` cùng thư mục (đã duyệt 04/12/2026)
- Quy ước: làm **theo thứ tự**; mỗi việc xong là test của nó xanh; hết mỗi phần chạy `scripts\test.bat` toàn bộ. Mỗi TC có ít nhất một test mang mã đó. `[ ]` chưa làm, `[x]` đã xong.
- Trước khi code giao diện (phần D) phải qua cổng `.claude/rules/truoc-khi-code-giao-dien.md`; trước khi chốt dùng skill `kiem-truoc-khi-chot`.

## Phần 0 – Sửa spec trước khi code (plan mục 6)
- [x] 0.1 `spec.md` mục 4: ghi cách làm tròn (luỹ kế làm tròn xuống, tuần cuối nhận phần dư).
- [x] 0.2 `spec.md` mục 5 và TC8: người chỉ thấy mã phòng mình không có quyền xem Dòng tiền (403); thêm hai khoá quyền `cashflow.view`, `cashflow.edit`.
- [x] 0.3 `spec.md` mục 6: thêm chỉ số **vốn phải ứng trước cao nhất** làm hero và nút **Xuất Excel**.
- [x] 0.4 `specs/000-tong-quan/spec.md` mục 7: thêm hai dòng quyền vào bảng.

## Phần A – Phép tính thuần (`backend/services/cashflow.py`)
- [ ] A1 `cum(T, a, D)` = `T × (3a²D − 2a³) // D³` bằng số nguyên; `cum(T,0,D)=0`, `cum(T,D,D)=T`.
- [ ] A2 `spread(T, start, end)`: chia theo tuần (thứ Hai–Chủ nhật) bằng `weeks.monday_of`; hạng mục trong một tuần, bắt đầu giữa tuần, `T = 0`, khoảng 1 ngày.
- [ ] A3 `build(items, lines)`: cộng các hạng mục, thu từ `rev_amount`, chi từ `cost_amount`, cùng lịch.
- [ ] A4 `series(data, mode, p1_start)`: tuần/kỳ/tháng qua `weeks.aggregate`; thuần = thu − chi; luỹ kế; kỳ thiếu `p1_start` thì lỗi rõ.
- [ ] A5 Chỉ số dẫn xuất: `peak_funding` (thuần luỹ kế thấp nhất và tuần), `peak_cost_week`, tổng thu, tổng chi, chênh.
- [ ] A6 Test `tests/test_023_cashflow.py` (phần thuần): **TC1** (tổng = T, hình S), **TC2** (một tuần, bắt đầu giữa tuần), **TC3** (dư dồn tuần cuối; tuần = kỳ = tháng; ranh giới 30/11 và 31/12, năm nhuận), **TC4** (thu từ vùng CĐT, chi từ vùng ngân sách; thuần, luỹ kế), D = 1, 2, 7, 8, 100; T lẻ, rất lớn.

## Phần B – Dữ liệu và nhập Excel
- [ ] B1 Mô hình `backend/models/cashflow.py` (`CashflowPlan`, `CashflowItem`, `CashflowBoqLine`) và đăng ký ở `models/__init__.py`.
- [ ] B2 Migration `migrations/versions/0029_ke_hoach_dong_tien.py` (không import mã ứng dụng; chỉ mục duy nhất từng phần); `tests/test_schema_check.py` vẫn xanh.
- [ ] B3 `excel_import.read_sheet(..., sheet=None)`: chọn trang theo tên (`_fold`), mặc định trang đầu để chỗ gọi cũ không đổi.
- [ ] B4 `cashflow.import_plan`: đọc hai trang (BOQ; Tiến độ tổng), cột `BOQ_COLUMNS`, `ITEM_COLUMNS` (cột tạm), dùng lại hàm đọc số/ngày của `b0_import` và `imports_common`; thành tiền làm tròn đồng như 003.
- [ ] B5 Kiểm gom mọi lỗi theo dòng và theo trang: mã hạng mục trùng, dòng BOQ mã lạ, hạng mục thiếu BOQ, ngày trống/sai, kết thúc < bắt đầu, số âm hoặc không phải số, thành tiền lệch; cảnh báo hạng mục ngoài khoảng ngày dự án; `MAX_ITEMS = 500`.
- [ ] B6 `preview` (không ghi gì, trả tóm tắt) và `commit` (đúng tệp + SHA-256, tất cả hoặc không gì, `version` tăng, nhật ký `cashflow.import`, `ImportBatch` kind `cashflow`, lưu tệp gốc, cảnh báo nhập lại cùng tệp).
- [ ] B7 Tệp mẫu hai trang có trang hướng dẫn và 3 dòng ví dụ ẩn số liệu thật (`import-template`).
- [ ] B8 Thông điệp lỗi tiếng Việt ở `messages.py`, nói rõ cách sửa.
- [ ] B9 Test: **TC5** (mọi loại lỗi file: không ghi gì, báo đủ), **TC6** (nhập lại tạo bản mới, bản cũ còn nguyên; hai người cùng nhập, người sau 409), `tests/test_023_import_sheets.py` (chọn trang đúng, tên lệch dấu/hoa thường, thiếu trang, một trang, thiếu cột; gọi cũ không `sheet` vẫn đọc trang đầu).

## Phần C – Đọc, đối chiếu, quyền, API
- [ ] C1 `permissions.py`: `cashflow.edit` = QS, PM; `cashflow.view` = QS, PM, TGĐ, ccm_only TP/NV; QT làm được mọi việc.
- [ ] C2 Đối chiếu: tổng thu với `contracts.value` (B0), tổng chi với tổng Rev **đang hiệu lực** (dùng hàm của `services/b1.py`; Rev lập ở B1 **và** Rev sinh từ B5); chưa có thì "Chưa có để đối chiếu". Cảnh báo, không chặn.
- [ ] C3 `routes/cashflow.py` và đăng ký ở `app.py` (đường tĩnh trước `{version}`): `GET /cashflow`, `/cashflow/versions`, `/cashflow/import-template`, `POST /cashflow/import`, `POST /cashflow/{version}/remove`, `GET /cashflow/export` (Excel thu, chi, thuần, luỹ kế theo tuần).
- [ ] C4 Dự án `DONG`: chỉ đọc, không nhập bản mới; dự án không thấy trả 404.
- [ ] C5 Thùng rác: loại `cashflow_plan` (xoá và khôi phục; xoá bản mới nhất thì bản trước trở thành hiện hành); xoá dự án kéo theo bản dòng tiền.
- [ ] C6 `/auth/me` trả cờ `canViewCashflow` (cùng cách `canViewReport`).
- [ ] C7 Test: **TC7** (lệch hợp đồng và Rev: cảnh báo nêu số chênh nhưng vẫn lưu), **TC8** (QT, QS, PM, TGĐ, CHT, TP/NV trong và ngoài CCM, DT, người ngoài dự án; 403 và 404 đúng), **TC9** (chưa có hợp đồng hoặc Rev vẫn nhập được), dự án `DONG`, Thùng rác khôi phục, xuất Excel khớp tổng.
- [ ] C8 Chạy toàn bộ `scripts\test.bat`.

## Phần D – Giao diện (qua cổng giao diện trước)
- [ ] D0 Cổng: dùng `ui-consistency:finding-patterns`, `frontend-design`, `ui-controls`, `ui-ux-behaves:ui-ux-chart` và `dataviz`, `design:ux-copy`; đọc `profit-plans.js`, `portfolio-progress.js`, `money-strip.js`, `charts.js`; ghi kế hoạch 6 ý (đã có ở plan 4.1) và nói một dòng đã dùng skill nào.
- [ ] D1 `ui/cashflow-model.js` thuần + `tests/js/cashflow.test.mjs`: đổi dãy API thành dữ liệu vẽ, tuần đáy, nhãn tuần "30/11–06/12", tuần thuần âm.
- [ ] D2 `texts.js` nhóm `cashflow` (nút, hero, lỗi, trạng thái rỗng, không quyền).
- [ ] D3 `pages/cashflow.js`: hero (vốn ứng trước cao nhất + tuần), `moneyStrip`, biểu đồ thu/chi theo tuần kèm đường luỹ kế (mở rộng `charts.js` nếu chưa vẽ được cột đôi cùng đường), bảng tuần/kỳ/tháng (cột Tuần dính trái), danh sách phiên bản, nút Nhập file, Tải file mẫu, Xuất Excel, xoá bản bằng `confirmBox`.
- [ ] D4 `ui/import-dialog.js`: hiện được nhãn trang ở cột vị trí lỗi, không đổi hành vi cũ.
- [ ] D5 Định tuyến `/du-an/dong-tien` và mục **Dòng tiền** ở nhóm Dự án đang chọn (ngoài đường ray B0–B7, theo `canViewCashflow`) trong `shell.js`.
- [ ] D6 CSS ở `components.css` theo token (`--viz-1..3` kiểm bằng `validate_palette.js`, sáng và tối; thuần âm có dấu − và chữ, không chỉ màu; chuyển động chỉ trong `no-preference`); tăng `?v=` trong html.
- [ ] D7 `tests/test_023_static_ui.py`: không `alert/confirm/prompt`, không `style=`, `?v=` đã tăng, không màu cứng.
- [ ] D8 **Tự soi bằng trình duyệt** (cổng khác 8100, CSDL tạm): sáng, tối, 375px (skill `mobile-check`), rỗng, tải, lỗi (ép lỗi), không quyền, nhiều tuần; không tràn ngang, không lỗi console; chụp làm bằng chứng. **TC10**. Rà bằng `ui-consistency:verifying` hoặc `ui-ux-behaves:review`, sửa điểm đáng sửa.

## Phần E – Tài liệu (cùng commit với mã)
- [ ] E1 `docs/huong-dan/23-ke-hoach-dong-tien.md` (cách điền file mẫu, đọc hero và biểu đồ, xử lý lỗi nhập).
- [ ] E2 Sửa `docs/huong-dan/01` (menu mới), `docs/nghiep-vu.md`, `docs/so-do-ky-thuat.md` (mô hình dữ liệu), `docs/kiem-tra-375px.md`.
- [ ] E3 `.claude/rules/giao-dien-azb.md` (màn mới), `CLAUDE.md` (dòng trạng thái và bảng hướng dẫn), `specs/README.md`, `docs/quyet-dinh.md` (cách làm tròn, quyền, hero).
- [ ] E4 `specs/023-dong-tien-boq-tien-do/nghiem-thu.md`: đối chiếu từng TC với test.

## Phần F – Chốt
- [ ] F1 Bảng trường hợp ở plan mục 7: mỗi ô có test hoặc lần thử thật; ghi **chưa kiểm** gì (hiệu năng 500 hạng mục, PostgreSQL, file thật của chị CCM).
- [ ] F2 `scripts\test.bat` toàn bộ xanh; đọc lại diff.
- [ ] F3 Hỏi lão đại trước khi nạp dữ liệu mẫu vào CSDL thật; dọn tài khoản/dự án mẫu và máy chủ thử.
- [ ] F4 Dùng skill `commit-merge` (nhánh `claude/...` → `main`), không `push` khi chưa được yêu cầu.

## Việc không làm trong đợt này
Điều kiện thanh toán, tiến độ chi tiết từng công việc, đồng bộ từ phần mềm tiến độ, đổ vào B1/B2 (Q23-4), nhiều hợp đồng, ngoại tệ.
