---
paths:
  - "frontend/**"
  - "specs/**"
---
# Giao diện CCM theo azb.vn

> **27/11/2026: diện mạo "Bản vẽ thi công"** (`static/css/skin.css`, nạp cuối) ghi đè các mục "Lớp công nghệ" và "Đổi diện mạo 26/11" bên dưới về hình dáng: phẳng, bo 6/8px, menu chữ thường gạch cam, đường ray bước B0–B7, khung tên đầu trang, bỏ vệt sáng lục lam. Token màu thương hiệu giữ nguyên. Quy trình thiết kế và nguyên tắc dùng màu cam: `.claude/rules/thiet-ke-giao-dien.md`.

Bổ sung cho `rules/giao-dien.md` toàn máy (cấm hộp thoại gốc, dùng `confirmBox`, `ask`, `toast`). Nguồn đầy đủ: `specs/000-tong-quan/spec.md` mục 10. Đổi gì thì sửa spec trước, rồi sửa file này cho khớp.

## Token (lấy từ azb.vn ngày 26/11/2026)
- **Giao diện tối (26/11/2026):** `static/css/dark.css` ghi đè token khi `<html data-theme="dark">`; `static/js/theme.js` (nạp đồng bộ ở `<head>`) đặt chủ đề trước khi vẽ, nhớ lựa chọn ở `localStorage` (`ccm.theme`), mặc định sáng, nút đổi ở thanh trên (trang đăng nhập/đăng ký/đổi mật khẩu có nút nổi). Màu xanh thương hiệu làm chữ dùng `--link` (#7cc0ff) trong chế độ tối; logo đổi sang `logo-white.png`.
- **Trang chủ (gọn lại 02/12/2026, thay bản bảng điều khiển 26/11):** thứ tự dải việc cần chú ý (`.tiles`, chỉ hai ô một dòng: *Việc chờ tôi*, thanh cam khi có việc; *NCR đang mở*, thành "NCR đang mở, N quá hạn" và đỏ khi có quá hạn) → bảng các dự án (`ui/portfolio.js`) → khối tiến độ gộp thu gọn (`progressPanel(..., { compact: true })`, `.pc-compact`). **Lưới thẻ dự án `.proj-card` đã bỏ** vì trùng bảng; sức khoẻ, kỳ, NCR chuyển thành cột **Tình hình** (`healthCell()`, `.pf-health`, chấm màu kèm chữ Ổn/Chú ý/Vượt) và ẩn khi không có số liệu tổng hợp. Lý do: cùng một danh sách dự án hiện hai lần, thẻ phần lớn chỉ ghi "Chưa có". `ui/motion.js` vẫn có `stagger/spotlight` nhưng trang chủ không dùng nữa.
- **Từ 01/12/2026 (lão đại dặn):** Trang chủ chỉ hiện MỘT biểu đồ cột chung (`totalRow()` gộp mọi dự án, `progressPanel(..., { gantt: false })`, không bấm mở được); biểu đồ riêng từng dự án (cột + Gantt) nằm **đầu trang** Thông tin dự án (đưa lên trên cùng 01/12/2026, lão đại dặn) (`pages/project-info.js`).
- **Bảng báo cáo tổng và khối tiến độ (01/12/2026, spec 020):** bảng `ui/portfolio.js` (6 cột, từ 02/12/2026 thêm cột thứ bảy Tình hình; dựng bằng `dataTable`, thêm tuỳ chọn `onRowClick`: bấm cả dòng, bấm nút/liên kết trong ô thì để nút tự xử lý). Tiến độ ở khối riêng `ui/portfolio-progress.js` (`.pc-*`, `.gt-*`, `.gv-*` trong `components.css`), có nút đổi **Biểu đồ cột** (mặc định) / **Gantt**, nhớ ở `localStorage` `ccm.pfview`. Biểu đồ cột: SVG tự dựng theo bề rộng khung (`ResizeObserver`), ba dãy thời gian đã qua / kế hoạch luỹ kế / chi phí thực tế dùng `--viz-1..3` (xanh dương, cam, xanh ngọc, bậc sáng và tối đã kiểm bằng `validate_palette.js` của skill `dataviz`, khai ở `.pc-card` và `dark.css`), cột ≤ 24px, bo góc trên 4px, nhãn số hiện sẵn, chấm trạng thái + chữ dưới mã dự án, tooltip rê chuột/Tab, bảng ẩn cho trình đọc màn hình; **màu trạng thái chỉ dùng cho chấm, không làm màu dãy**. Gantt (`.gv-*`): bản vẽ tiến độ ba cột Dự án | thời gian | Đánh giá trên một lưới CSS (`.gv`), trục chung `ui/gantt-scale.js` (nhãn tự giãn, tối đa 8 vạch; test `tests/js/gantt.test.mjs`), lưới tháng `.gv-plot` nằm dưới thanh, vạch cam hôm nay `.gv-plot.gv-top` nằm trên thanh (cam = "bạn đang ở đây"), thanh `.gv-bar` phần đặc là đã qua, phần **gạch sọc** (`repeating-linear-gradient`) là còn lại, đỏ khi quá hạn; cột tên dính trái (`position: sticky`). Chú thích để ngoài vùng cuộn. Khối tự báo lỗi và có nút thử lại. Số liệu `GET /dashboard/portfolio` (có `today`); 375px bảng và biểu đồ cuộn ngang trong khung.
- **Làm lại khối tiến độ (01/12/2026, lão đại chê trống trải, "phèn"):** khi chỉ có MỘT dòng (trang chủ gộp tất cả, hoặc Thông tin dự án) thì **không vẽ cụm ba cột mảnh trong khung rộng** nữa mà dùng ba **thẻ đo** `.pm-*` (`meterView()` ở `ui/portfolio-progress.js`): số lớn 44px, thanh ngang 0–100% (vượt 100% thì đầy và có vạch chéo), chú thích, vạch màu trên đầu thẻ theo dãy; dưới có dải kết luận (`paceText()`: chi phí thấp hơn/sát/cao hơn kế hoạch bao nhiêu điểm phần trăm) cùng huy hiệu Ổn/Chú ý/Vượt. Nhiều dòng thì vẫn là biểu đồ cột nhóm. Gantt giữ bản "bản vẽ" ba cột của spec 020 (bản gộp 01/12/2026), không đổi. Nút đổi cách xem là thanh chọn kiểu segmented. Sửa luôn lỗi tooltip in chữ "null" (`replaceChildren(null)`). Đã kiểm sáng, tối và 375px (không tràn ngang).
- **Lớp công nghệ 26/11/2026:** thanh trên, đầu trang (`.page-head`), chân trang và trang đăng nhập dùng xanh mực `--ink`/`--ink-2` với lưới kỹ thuật mờ và điểm sáng lục lam `--cyan` (chỉ làm viền/điểm sáng, không làm chữ trên nền trắng; vạch chọn trong cây mã vẫn dùng xanh đậm để đủ tương phản). Mã chi phí dùng chữ đơn cách. Điểm nhấn duy nhất là khối đầu trang.
- **Đổi diện mạo 26/11/2026 (hiện đại hơn):** bo góc 8px (thẻ/bảng 14px), bóng mềm, thanh menu dính đầu trang và mờ kính, mục đang chọn là viên thuốc xanh nhạt + chấm cam, nút chính gradient nhẹ, đầu bảng chữ hoa nhỏ, tiêu đề trang có gạch cam bên trái, thẻ đăng nhập có viền trên xanh. Chỉ đổi CSS, không đổi HTML/JS.
- Chính `--azb-primary: #004c97` (nút chính, liên kết, tiêu đề trang); hover `#003a75`.
- Nhấn `--azb-secondary: #f47a20` chỉ cho chấm/gạch báo mục đang chọn và nhấn lớn. Chữ cam cỡ nhỏ dùng `#b8500b` (cam gốc không đủ tương phản trên nền trắng).
- Nhạt `--azb-info: #44a0dd` (đầu sáng gradient). Chữ `#393939`. Nền chân trang `#363839`. Nền nội dung `#f3f6fa`.
- Trạng thái: ổn `#198754`, chú ý `#ffc107`, vượt `#dc3545`. **Luôn kèm chữ và biểu tượng**, không chỉ màu.
- Font Roboto đặt cục bộ trong `frontend/static/fonts/`, **không gọi Google Fonts hay CDN** khi chạy.

## Bố cục
**Từ 27/11/2026:** thanh bên trái (logo, nhóm mục, đường ray quy trình B0–B7) + vùng phải gồm thanh trên gọn (ô chọn dự án, đổi giao diện, tài khoản) → nội dung → chân trang mảnh. Chi tiết ở `thiet-ke-giao-dien.md`. (Bố cục cũ gồm thanh gradient trên, thanh menu ngang và thanh bước ngang đã bỏ.)

## Khi sửa giao diện
- Nạp skill `ui-controls` trước khi thêm ô chọn, ô ngày, nút chọn tệp (control tuỳ biến, không lộ control gốc).
- Chữ nút, lỗi, trạng thái rỗng viết theo skill `design:ux-copy`; nút ≥ 44px chạm; kiểm khổ 375px bằng skill `mobile-check`.
- Chữ trắng trên gradient phải đạt tương phản 4.5:1; nếu không đạt, đổi điểm cuối gradient sang `#2e83c6`.
- Sửa JS/CSS thì tăng `?v=` trong html.

## Thao tác trên dòng bảng (27/11/2026)
Bảng B2 gom "Sửa", "Chia đều", "Chia lại phần còn lại" vào một nút "⋯" (`rowMenu()` ở `static/js/ui/rowmenu.js`, menu gắn vào `<body>`). Cột này nằm **cuối bảng và dính mép phải** (`className: "sticky-last"`) nên luôn thấy khi cuộn ngang. Lão đại đổi ý nhiều lần ngày 27/11: bản cuối là "gom vào ⋯, đưa ra cuối cùng".

**Số tiền khi chỉ xem (27/11/2026):** bảng kế hoạch B2 hiện dạng chữ gọn bằng `moneyWords()` ở `fmt.js` ("14 tỷ", "875 triệu", "3,4375 tỷ"; dưới 1 triệu giữ số đầy đủ), rê chuột ra số đầy đủ (`title`). Khi nhập hoặc sửa (hộp thoại Sửa, ô nhập) luôn dùng số đầy đủ `money()` để dễ chỉnh.

**Ô nhập tiền (27/11/2026):** gõ tới đâu chèn dấu chấm ngăn nghìn tới đó (`1234567` → `1.234.567`). Dùng `moneyInput(name, giá trị, { negative })` ở `ui/forms.js` thay vì tự dựng `<input>`; lấy số gửi máy chủ bằng `moneyValue(input)` (bỏ dấu chấm). Hàm thuần `groupDigits`/`rawDigits` ở `fmt.js`, có test ở `tests/js/fmt.test.mjs`. Áp dụng cho B0 (giá trị hợp đồng), B1, B2 (ô tuần), B3, B5, B7; `negative: true` cho ô cho phép số âm (B1 số tiền, B3 điều chỉnh, B5 chênh lệch). Ô phần trăm, số ngày, số lượng vẫn dùng dấu phẩy thập phân, không chèn chấm.

**Biểu đồ và thẻ số liệu B4 (27/11/2026, làm lại theo skill `dataviz` và `ui-ux-behaves:ui-ux-chart`):** `ui/charts.js` vẽ có trục số bắt đầu từ 0, lưới nét đứt mờ, nhãn trục gọn bằng `moneyAxis()` ("284 tỷ", "500 tr"), nhãn trực tiếp ở kỳ cuối và trên đầu cột (chữ dùng màu chữ, không dùng màu dãy số), viền nền 2px quanh chấm, chú giải có mẫu nét/ô màu (`.lg-pv`, `.lg-ac`, `.lg-ok/warn/bad`). Thẻ số `.stat` có `min-width: 0`, số tiền hiện `moneyWords()` (rê chuột ra số đầy đủ), thẻ đếm mã có vạch màu kèm nhãn chữ. Mới có một kỳ chốt thì ghi chú `b4.lineHint` vì chưa nối được đường.

**Hộp so sánh phiên bản B2 (28/11/2026):** `ui/plan-compare.js` dựng thân hộp, `compare-plan.js` gom tuần liền nhau cùng mức đổi (test `tests/js/compare-plan.test.mjs`). Tăng/giảm dùng lớp `.diff.up/.down` kèm mũi tên ▲▼ và dấu +/−. Hộp rộng 880px nhờ `dialog.cb-dlg.wide:has(.cmp)`.
