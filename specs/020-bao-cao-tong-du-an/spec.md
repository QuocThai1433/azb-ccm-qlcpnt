# Spec 020 – Bảng báo cáo tổng các dự án (trang chủ)

Ngày 01/12/2026. Lão đại yêu cầu; ba câu hỏi đã chốt cùng ngày: biểu đồ là **thanh so sánh**, tổng giá trị là **giá trị hợp đồng**, bấm dự án thì **chuyển sang trang Thông tin dự án**.

## 1. Mục tiêu
Trang chủ có thêm bảng một dòng một dự án để lãnh đạo nhìn nhanh toàn danh mục: mã, tên, tổng giá trị, bắt đầu, kết thúc, thời gian cập nhật, đánh giá tiến độ (biểu đồ). Bấm một dòng: chọn dự án đó và mở trang **Thông tin dự án** (các thông tin khai báo ban đầu).

## 2. Cột và nguồn dữ liệu
| Cột | Nguồn | Khi thiếu |
|---|---|---|
| Mã, Tên dự án | `projects.code`, `projects.name` | không thiếu |
| Tổng giá trị | `contracts.value` (VND chưa VAT, B0), chữ gọn `moneyWords`, rê chuột ra số đầy đủ | chưa khai hợp đồng: "Chưa có"; không có quyền `contract_value.view`: "—" (máy chủ không gửi số) |
| Bắt đầu, Kết thúc | `projects.start_date`, `end_date` (dd/mm/yyyy) | "—" |
| **So với hợp đồng** (từ 03/12/2026, thay cho "Dời hạn lần cuối"; không hiện ngày: chip xanh "Vượt tiến độ N ngày" khi ngày hoàn thành hiện tại sớm hơn ngày chốt hợp đồng `projects.end_baseline`, chip cam "Trễ tiến độ N ngày" khi muộn hơn, "—" khi bằng nhau; API `schedule_days`) — mô tả cũ của cột: Dời hạn lần cuối (đổi tên từ "Cập nhật" 02/12/2026; hiện chip cam "Dời dd/mm/yyyy", tooltip: ngày cũ, ngày mới, lý do, giờ) | ngày giờ **dời ngày hoàn thành dự kiến** gần nhất (dự án trễ): hệ thống tự ghi khi ai đó đổi ngày hoàn thành sang ngày muộn hơn, bắt buộc nhập lý do (≥ 10 ký tự), lưu ở `projects.end_moved_at/_from/_reason` (migration 0022). Rê chuột ra thấy ngày cũ và lý do. Sửa thông tin khác, dời sớm hơn: không tính (lão đại chốt phương án A, 02/12/2026) | chưa dời lần nào: "—" |
| Đánh giá tiến độ | xem mục 3 | xem mục 3 |

## 3. Khối "Tiến độ các dự án" (tách khỏi bảng, sửa 01/12/2026 theo lời lão đại "tách mục tiến độ ra, tạo biểu đồ hình cột, thiết kế đẹp")
Bảng chỉ còn 6 cột (mã, tên, tổng giá trị, bắt đầu, kết thúc, cập nhật) để vừa khung. Tiến độ nằm ở khối riêng ngay dưới bảng, có nút đổi cách xem **Biểu đồ cột** (mặc định) và **Gantt**; lựa chọn nhớ ở trình duyệt (`ccm.pfview`). Đầu khối ghi câu hỏi biểu đồ trả lời, mốc "số liệu đến ngày" (ngày máy chủ) và nguồn chi phí (báo cáo kỳ đã chốt mới nhất).

### 3a. Biểu đồ cột nhóm
Mỗi dự án một nhóm ba cột, **thang 0–100 %** (có dự án vượt 100 % thì thang dài thêm theo bước 25/50/100), vạch nét đứt ở 100 %:
1. **Thời gian đã qua** (xanh dương), 2. **Kế hoạch luỹ kế** `PV / BAC` (cam), 3. **Chi phí thực tế** `AC / BAC` (xanh ngọc). Ba màu là ba ô đầu của bảng màu dataviz, đã kiểm bằng `validate_palette.js` ở chế độ sáng và tối, `--pairs all` (đều PASS; xanh ngọc nền sáng dưới 3:1 nên bắt buộc có **nhãn số hiện sẵn trên đầu cột**, và có bảng ẩn cho trình đọc màn hình).
2. Cột dày tối đa 24px, bo góc trên 4px, cách nhau 2px, gốc phẳng; chữ luôn đúng cỡ (vẽ theo bề rộng khung đo bằng `ResizeObserver`); khung hẹp hơn mức tối thiểu (112px một dự án) thì cuộn ngang **trong khung**.
3. Dưới mã dự án là chấm màu kèm chữ Ổn / Chú ý / Vượt (mức B4 của báo cáo mới nhất, cùng `level_of()`); chưa có thì chữ "Chưa chốt kỳ" hoặc "Xem ở B4". Màu trạng thái chỉ dùng cho chấm này, không dùng làm màu dãy.
4. Chú giải luôn hiện. Rê chuột hoặc Tab vào một nhóm: nhóm sáng lên, một khung chi tiết liệt kê cả ba số (một chữ số lẻ), "Quá hạn"/"Chưa bắt đầu", mức và kỳ. Bấm hoặc Enter mở dự án.
5. Dự án thiếu số nào thì không có cột đó (thiếu ngày: không cột thời gian; chưa chốt kỳ hoặc không có quyền: không cột kế hoạch và chi phí). Không dự án nào có số liệu: trạng thái rỗng giải thích cần gì để có biểu đồ.

### 3b. Gantt (thiết kế lại 01/12/2026: "bản vẽ tiến độ" ba cột)
Cột **Dự án** (mã, tên, dính trái khi cuộn) | **dòng thời gian** | **Đánh giá**. Dòng thời gian dùng **một trục chung** cho mọi dự án (từ ngày bắt đầu sớm nhất đến kết thúc muộn nhất, luôn gồm hôm nay, thêm lề); nhãn tháng, quý, nửa năm, năm tự chọn bước nhỏ nhất để **không quá 8 vạch**; lưới tháng mờ chạy suốt dưới các thanh.
1. **Thanh** (cao 28px, bo 6px): phần **đặc** là thời gian đã qua `(hôm nay − bắt đầu) / (kết thúc − bắt đầu)` chặn 0–100, phần **gạch sọc** là còn lại (ký hiệu mặt cắt của bản vẽ). Quá ngày kết thúc mà dự án chưa đóng (`DONG`): thanh **đỏ**. Ngày bắt đầu – kết thúc ghi ngay dưới thanh (căn phải khi thanh sát mép phải để khỏi tràn).
2. **Vạch cam đứng "Hôm nay"** xuyên mọi dòng, nằm trên thanh; lưới tháng nằm dưới thanh. Nhãn "Hôm nay" ở đầu trục.
3. Dòng không đủ ngày (thiếu hoặc kết thúc ≤ bắt đầu): không vẽ thanh, ghi "Chưa đủ ngày bắt đầu và kết thúc để vẽ thanh".
4. Cột **Đánh giá** ghi: Thời gian (số %, "Chưa bắt đầu" hoặc "Quá hạn"), Chi phí (số % `AC / BAC` hoặc "Chưa chốt kỳ"/"Xem ở B4"/"Ngân sách bằng 0"), nhãn Ổn/Chú ý/Vượt của `level_of()` (B4) kèm kỳ. Quy tắc quyền như mục 3a.
5. Dòng của dự án đang chọn có vạch cam bên trái tên. Rê chuột sáng cả dòng; bấm dòng hoặc nút mã mở dự án. Điện thoại: cột tên thu còn 132px, bảng cuộn ngang trong khung.
6. API trả thêm `today` (ngày của máy chủ) để trục và vạch hôm nay khớp phần trăm máy chủ đã tính.

## 4. Quyền và phạm vi
- Người dùng thấy dòng của dự án họ có vai trò; QT thấy mọi dự án. Bỏ dự án đã vào Thùng rác.
- Giá trị hợp đồng và số chi phí theo quyền riêng ở mục 2 và 3; không gửi ra giao diện rồi mới ẩn.
- API: `GET /api/dashboard/portfolio` → `{"projects": [...]}` sắp theo mã.

## 5. Giao diện
Bảng ngay dưới dải số liệu, rồi khối tiến độ gộp (thu gọn). **Từ 02/12/2026 không còn lưới thẻ dự án**: sức khoẻ Ổn/Chú ý/Vượt của báo cáo kỳ chốt mới nhất, kỳ và số NCR mở (đỏ khi có quá hạn) nằm ở cột thứ bảy **Tình hình** (dữ liệu `/dashboard/overview`; người xem không có số liệu này thì ẩn cột). Cột sắp xếp được: mã, tên, giá trị, bắt đầu, kết thúc, cập nhật (hiện ngày, rê chuột ra giờ); cột Tình hình không sắp xếp. Dòng bấm được (cả bàn phím qua nút ở cột Mã). Điện thoại 375px: bảng và biểu đồ cuộn ngang trong khung riêng, cột Mã dính trái, nút đổi cách xem cao 44px. Trạng thái: đang tải, rỗng, lỗi (có nút thử lại), chưa có số liệu.

## 6. Tiêu chí kiểm
| Mã | Tiêu chí | Test |
|---|---|---|
| TC1 | QT thấy mọi dự án chưa xoá, vai trò khác chỉ thấy dự án của mình | `test_020_portfolio.py` |
| TC2 | Tổng giá trị: có hợp đồng, chưa có hợp đồng, không có quyền xem giá trị (không lộ số) | như trên |
| TC3 | Thanh thời gian: chưa bắt đầu, đang chạy, quá hạn, thiếu ngày, kết thúc ≤ bắt đầu | như trên |
| TC4 | Thanh chi phí: chưa chốt kỳ, đã chốt (khớp `level_of`), BAC = 0, người chỉ thấy mã phòng mình | như trên |
| TC5 | Cập nhật chỉ có khi dời ngày hoàn thành muộn hơn (thiếu lý do thì 422); sửa tên, dời sớm hơn không làm xuất hiện | như trên |
| TC6 | Trục Gantt: gồm mọi dự án có ngày và hôm nay, vạch chia tháng/quý/năm đúng, không dự án nào có ngày thì không có trục | `tests/js/gantt.test.mjs` |
| TC7 | Giao diện (biểu đồ cột, Gantt, bảng): sáng, tối, 375px, bấm dòng mở đúng dự án, lỗi tải có nút thử lại | kiểm tay bằng trình duyệt (01/12/2026, xem `docs/kiem-tra-375px.md`) |

## 7. Ngoài phạm vi
Lọc theo trạng thái, xuất Excel, khung chi tiết trượt (lão đại chọn chuyển trang). Có thể làm sau.
