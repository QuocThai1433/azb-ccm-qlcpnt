# Kiểm giao diện ở khổ điện thoại 375px

Ngày kiểm: 26/11/2026 · Phạm vi: spec 001 (TC15, TC-G4) · Cách kiểm: trình duyệt trong ứng dụng Claude, giả lập khổ 375×812, dữ liệu thử giả trong CSDL phát triển.
Quyết định ngày 26/11/2026: **chưa cài Playwright**; kiểm tay có đo bằng script như dưới đây. Mỗi lần sửa giao diện về sau, kiểm lại bằng skill `mobile-check` và cập nhật file này.

## Tiêu chí
1. Trang không cuộn ngang: `scrollWidth` bằng `clientWidth` (375).
2. Mọi nút, liên kết bấm được, ô nhập, ô chọn nhìn thấy cao **tối thiểu 44px** (đo bằng `getBoundingClientRect`; ô tích và ô radio tính cả dòng nhãn 44px).
3. Ô nhập và ô chọn chữ **16px** (dưới 16px thì iOS tự phóng to khi gõ).
4. Hộp thoại nằm trọn trong màn hình (trái ≥ 0, phải ≤ 375), phần thân dài thì cuộn trong hộp.
5. Bảng rộng cuộn ngang **trong khung riêng**, không đẩy cả trang.

## Kết quả

| Trang hoặc thành phần | Cuộn ngang | Phần tử < 44px | Chữ < 16px ở ô nhập |
|---|---|---|---|
| `login.html` | không (375/375) | 0 | 0 |
| `change-password.html` (bắt buộc đổi mật khẩu tạm) | không | 0 | 0 |
| `/trang-chu` | không | 0 | 0 |
| `/viec-cho` (trạng thái rỗng) | không | 0 | – |
| `/thung-rac` (trạng thái rỗng) | không | 0 | – |
| `/quan-tri/phong-ban` | không | 0 | – |
| `/quan-tri/nguoi-dung` | không | 0 | – |
| `/quan-tri/nhat-ky` | không | 0 (sau khi sửa nút lịch) | – |
| Menu ☰ mở | không | 0 | – |
| Hộp "Thêm người dùng" | không; hộp x 19–356, y 17–795 | 0 (ô tích 44px) | 0 |
| Hộp "Quản lý người dùng" | không; hộp x 19–356, thân cuộn trong hộp | 0 | – |
| Hộp "Phiên làm việc đã hết hạn" | không; x 19–356 | 0 (nút 44px) | – |
| Lịch chọn ngày | không; x 47–367 (sau khi sửa) | 0 (ô ngày 44px) | – |

Bảng người dùng và nhật ký rộng hơn màn hình nên cuộn ngang trong khung `.cb-table-wrap`, cột đầu (họ tên, thời điểm) cố định bên trái. Thanh bước B0–B7 cuộn ngang trong khung riêng.

## Lỗi tìm thấy khi kiểm và đã sửa
| Lỗi | Sửa |
|---|---|
| Chữ dài trong ô chọn dự án đè lên mũi tên | `.dd-btn` đổi sang `display:block` để dấu "…" cắt chữ đúng chỗ |
| Ô tìm kiếm cao 40px do CSS khổ hẹp có độ ưu tiên thấp hơn CSS thường | Thêm `:not([type="file"])` cho khớp độ ưu tiên |
| Nút tài khoản ở thanh trên cao 40px, nút sắp xếp cột cao 21px | Khổ hẹp nâng lên 44px |
| Nút mở lịch cao 40px | Khổ hẹp cao 44px, ô ngày trong lịch 44px |
| Lịch chọn ngày tràn 20px ra ngoài bên phải | Tính vị trí theo bề rộng thật của lịch |

## Chưa kiểm
- Chưa thử trên điện thoại thật (iOS Safari, Android Chrome); trình duyệt giả lập khổ màn hình nhưng không có bàn phím ảo và thanh địa chỉ co giãn.
- Chưa có test tự động chạy trình duyệt (cần Playwright, lão đại chưa muốn cài). Test pytest hiện chỉ quét mã nguồn.
- Các trang của spec 002 trở đi chưa có; mỗi tính năng mới phải kiểm lại bảng này.

## Bổ sung 26/11/2026: spec 009 (đăng ký, duyệt yêu cầu)
Kiểm bằng trình duyệt trong ứng dụng, giả lập 375×812, CSDL tạm ở cổng 8110 (không đụng dữ liệu thật). Đo bằng script theo các tiêu chí ở trên.

| Trang | Không cuộn ngang | Nút, ô cao tối thiểu 44px | Ghi chú |
|---|---|---|---|
| `register.html` (form) | Đạt (375 = 375) | Đạt (không phần tử nào dưới 44px) | Ô phòng ban là ô chọn tuỳ biến; lỗi hiện dưới từng ô |
| Trang "Yêu cầu đăng ký" (QT), tab Đã duyệt | Đạt | Đạt | Bảng cuộn trong khung riêng |
| `login.html`, dòng "Chưa có tài khoản? Đăng ký" | Đạt | Liên kết nằm trong dòng chữ phụ như dòng "Quên mật khẩu" cũ | Giống bố cục sẵn có |

Trên khổ máy tính đã thử trọn luồng: gửi tên miền sai (lỗi ở ô email) → gửi đúng → đăng nhập báo "đang chờ duyệt" → QT thấy ở trang duyệt và ở Việc chờ tôi → bấm Duyệt, hộp xác nhận hiện → thông báo nhắc gán vai trò. Đường ray B0–B7 theo vai trò (27/11/2026, tài khoản DT): thanh bên mở ra 300 px, ghi chú "Chỉ xem" không làm cắt tên bước, không tràn ngang, tương phản chữ mờ 7,2:1.
**Chưa kiểm:** điện thoại thật, trình đọc màn hình, hộp từ chối ở khổ 375px (hộp `ask` dùng chung đã đạt ở 001).

## Bổ sung 26/11/2026: spec 002 (dự án, mã chi phí, ánh xạ, nhập Excel)
Kiểm bằng script chạy trong trình duyệt của ứng dụng ở khổ 375x812 (dữ liệu thử), đo: cuộn ngang của trang, mọi nút, ô nhập và ô chọn thấp hơn 44 px, bề rộng hộp thoại.

| Trang hoặc hộp thoại | Cuộn ngang | Điều khiển < 44 px | Ghi chú |
|---|---|---|---|
| `/du-an` (danh sách dự án) | không | 0 | |
| `/du-an/thong-tin` | không | 0 | |
| `/du-an/ma-chi-phi` (cây + chi tiết) | không | 0 | Chi tiết nằm **dưới** cây; cấp 3 và 4 không thụt thêm, hiện đường dẫn ở dòng phụ |
| `/du-an/anh-xa-ma` | không | 0 | |
| `/quan-tri/danh-muc-ma` | không | 0 | |
| Hộp thoại tạo dự án | không | 0 | Rộng 337 px, vừa màn hình, thân hộp cuộn được |
| Hộp thoại thêm mã con, đổi phòng, chuyển nhánh, thêm ánh xạ, nhập Excel | không | 0 | Rộng 337 px, vừa màn hình |

Kiểm bàn phím cây mã bằng sự kiện phím trong trình duyệt: ↑ ↓ → ← Home End Enter chạy đúng, chỉ một hàng có `tabindex=0` (roving tabindex).
**Chưa kiểm:** điện thoại thật, trình đọc màn hình, màn hình ngang.

## 27/11/2026: Thư viện mẫu (spec 012)
Kiểm bằng trình duyệt trong ứng dụng, giả lập 375×812, CSDL thử giả, tài khoản QT.

| Trang | Cuộn ngang | Điều khiển < 44 px | Ghi chú |
|---|---|---|---|
| `/thu-vien-mau` | không (375/375) | 0 | Cây thư mục gọn thành **ô chọn thư mục** (9 mục, tự thay bằng menu tuỳ biến); bảng file cuộn ngang trong khung riêng; không còn ô chọn gốc hay `<input type=file>` nhìn thấy |

Kiểm thêm: giao diện sáng và tối đều đọc rõ; tài khoản chỉ có quyền xem thấy duy nhất nút **Tải về**; hộp thoại tạo thư mục báo lỗi tên ngay dưới ô nhập.

## Thanh bên tách nhóm (27/11/2026)
Thanh bên chia Chung / Dự án đang chọn / Thiết lập dữ liệu nền / Các bước quản lý chi phí (NCR thụt vào dưới B4) / Quản trị. Đã thử tài khoản PM, chủ đề tối, 375px: không tràn ngang, NCR sáng khi đang mở, mục con cao đủ 44px sau khi sửa. Chưa thử chủ đề sáng ở 375px.

## B2 Kế hoạch chi tiết (27/11/2026)
Trang `/du-an/b2` ở 375px (chủ đề sáng, dự án có kế hoạch v1 chờ duyệt): không tràn ngang (rộng nội dung = 375), các ô chọn phiên bản/chế độ, nút Xuất Excel và các cảnh báo cung ứng xếp dọc đủ rộng. Chưa thử bảng tuần khi cuộn ngang và các hộp Sửa số ở khổ này.

## B3 Ghi nhận thực tế (27/11/2026)
Trang `/du-an/b3` ở 375px (chủ đề sáng, 16 dòng chi phí tab Chi phí, tổng tính 17,79 tỷ): không tràn ngang (rộng nội dung = 375). Chưa thử các tab Kho, Sản lượng, Đối chiếu nguồn, Kỳ và chốt kỳ, hộp Thêm chi phí và bảng khi cuộn ngang.

## Hộp so sánh phiên bản B2 (28/11/2026)
Dựng thử bằng dữ liệu giả (2 hạng mục × 16 tuần) ở 375px, sáng và tối: trang không tràn ngang, hộp rộng 337px, bảng cuộn ngang riêng; cột "Tổng chênh" đứng thứ hai nên thấy ngay. Chưa thử với dữ liệu thật qua máy chủ.

**Thanh bên gập nhóm (01/12/2026):** trục chính luôn mở, nhóm Dữ liệu nền / Hợp đồng & thanh toán / Quản trị gập được, Thùng rác ghim ở chân. Đã thử tài khoản QT, chủ đề tối, 375px: không tràn ngang, mọi mục và tiêu đề nhóm cao ≥ 44px, nhóm chứa trang đang mở tự bung. Chưa thử với dự án thật (thẻ dự án có tên dài) và chủ đề sáng ở 375px.

## Bảng báo cáo tổng và khối tiến độ ở trang chủ (01/12/2026)
Dữ liệu thử 5 dự án (tên rất dài, không ngày, chưa có hợp đồng, quá hạn, đủ báo cáo kỳ), tài khoản QT. Bảng 6 cột vừa khung, không cuộn ngang. Biểu đồ cột và Gantt: sáng và tối đều đọc được, chữ trục đúng cỡ (12px) khi khung hẹp và rộng, rê chuột ra khung chi tiết, đổi cách xem và nhớ lại lựa chọn, ép lỗi API thì chỉ khối bảng báo lỗi (có nút Thử lại). 375px sáng: biểu đồ cột cuộn ngang trong khung (630px), chú giải và nút đổi cách xem xếp dọc đủ rộng. **Lỗi tràn ngang đã sửa (01/12/2026):** ở 375px trang từng cuộn ngang được (rộng 982px) vì bảng ẩn của biểu đồ (`table.visually-hidden`, dành cho trình đọc màn hình) không chịu khung 1px của lớp ẩn; nay bọc trong khối ẩn, `docW` = 375 ở cả biểu đồ cột lẫn Gantt (đã dò bằng cách ẩn từng phần tử). Menu chọn dự án không phải thủ phạm. Bài học: phần tử `table` ẩn phải bọc trong `div.visually-hidden`. **Chưa thử:** chủ đề tối ở 375px, bàn phím (Tab, Enter) đầy đủ, dữ liệu thật, trên 5 dự án.

**Gantt thiết kế lại (01/12/2026):** bản vẽ ba cột. Khổ 1440px sáng và tối: trục nhãn không chen nhau, vạch cam xuyên các dòng, dòng thiếu ngày có chữ giải thích. 375px sáng: trang vẫn rộng đúng 375px, cột tên thu còn 132px và dính trái, dòng thời gian cuộn ngang trong khung (790px), chú thích nằm ngoài vùng cuộn. **Chưa thử:** tối ở 375px, bàn phím (Tab, Enter), dữ liệu thật, trên 5 dự án.

## Khối tiến độ làm lại: thẻ đo, biểu đồ cột, Gantt (01/12/2026)
Dựng khối bằng số liệu giả (tổng gộp, một dự án, ba dự án có một dự án chưa có báo cáo kỳ) trong CSDL tạm, tài khoản QT. Sáng và tối đều đọc được; 375px sáng: ba thẻ đo xếp dọc, `scrollWidth` = 375, không tràn ngang. Biểu đồ cột xem ở khổ rộng; Gantt là bản của spec 020 (không đổi). **Chưa thử:** biểu đồ cột ở 375px sau khi làm lại, tối ở 375px, bàn phím, dữ liệu thật.

## Trang chủ thiết kế lại: hero thước tiến độ và Cần chú ý (03/12/2026)
CSDL tạm với 3 dự án thật (không báo cáo kỳ) cộng số liệu giả đưa vào `/dashboard/portfolio` và `/dashboard/overview` để dựng các trường hợp: (A) 4 dự án, chi phí cao hơn kế hoạch, một dự án chưa chốt kỳ, một dự án ẩn giá trị; (B) một dự án chi thấp hơn kế hoạch; (O) chi vượt 100 % ngân sách (thước dài thêm tới 150 %, có vạch 100 % nét đứt); (C) người xem không có quyền xem chi phí (số lớn là thời gian, câu nói rõ lý do, ẩn khối sức khoẻ và hàng NCR); (N) dự án chưa có ngày (trạng thái rỗng của thước). Tài khoản QT. 1280px sáng và tối: đọc rõ, vùng tô và mốc thấy được. 375px sáng: hero xếp trên, "Cần chú ý" xếp dưới, `scrollWidth` = 375, ba giá trị xếp dọc. Ở 1280px: tiêu điểm bàn phím ở hàng "Việc chờ tôi" có vòng 2px, hàng cao 58px (CSS đặt tối thiểu 44px, chưa đo lại ở 375px). Không lỗi console (trừ 401 trước khi đăng nhập). **Chưa thử:** 375px tối, dữ liệu thật có báo cáo kỳ (số liệu ở trên là giả), vai theo phòng (chỉ thấy mã của phòng) bằng tài khoản thật, tắt chuyển động bằng cài đặt hệ điều hành (đã có test tĩnh `test_home_hero_static.py` giữ khối `no-preference`).

## Băng chuyền từng dự án ở hero Trang chủ (03/12/2026; đã bỏ nền 3D)
Nền 3D đã thử rồi bỏ theo lão đại (còn lại băng chuyền và thước phẳng). Dựng bằng số liệu giả (4 dự án: ổn, vượt, quá hạn, chưa chốt kỳ) trên CSDL tạm, tài khoản QT. **Băng chuyền** (kiểm trước khi bỏ nền, phần này không đổi): 5 slide (tổng + 4 dự án), tự sang slide kế sau 7 giây, nút Tạm dừng giữ nguyên slide (đợi 8 giây), mũi tên và chấm chuyển được, slide không hiện có `aria-hidden` và `inert`, slide dự án chưa chốt kỳ báo rõ lý do. Giả lập "giảm chuyển động": không tự chạy (đợi 8,5 giây vẫn ở slide đầu), vẫn bấm mũi tên để chuyển. 375px sáng: `scrollWidth` = 375, thước và ba giá trị xếp dọc, hàng điều khiển gọn (nút Tạm dừng hàng riêng cao 44px). **Sau khi gỡ nền 3D:** chạy toàn bộ test (xanh) và mở lại Trang chủ ở 1280px sáng bằng số liệu giả: không canvas, không nút Tắt 3D, băng chuyền 4 slide và thước phẳng nguyên vẹn, thư viện Three.js trả 404 (đã xoá), không lỗi console nào ngoài 404 do chính lần dò đó. **Chưa thử:** 375px tối, bàn phím (Tab, mũi tên trái/phải) bằng tay, nhiều dự án (hơn 10 chấm có thể xuống dòng), cài đặt "giảm chuyển động" thật của hệ điều hành, dữ liệu thật.

## Ảnh đại diện dự án, slide chỉ còn chấm, Cần chú ý nhỏ lại (03/12/2026)
CSDL tạm, tài khoản QT, 3 dự án có ảnh mẫu (nạp bằng `services.projects.set_cover`), cộng số chi phí giả chèn vào bảng tổng thật. **1280px sáng:** nền ảnh hiện ở phần phải slide, mờ dần về trái và về phía dưới, chữ và nhãn thước đọc rõ (đã chỉnh lớp phủ hai lần: ảnh đầu quá mờ, rồi nhãn thước khó đọc); slide tổng và dự án chưa có ảnh nền trơn; không còn nút mũi tên hay Tạm dừng; rê chuột dừng (`is-paused`) và thả ra chạy tiếp; khối Cần chú ý nhỏ hơn và không kéo cao bằng hero. **Tối:** ảnh hạ sáng bằng `filter`, đã xem một slide. **Tạo dự án:** hộp thoại có ô Ảnh đại diện, xem trước hiện (lần đầu hỏng vì CSP chặn `blob:`, đã đổi sang `data:`), tạo xong dự án có ảnh (`GET cover` = 200). **Thông tin dự án:** đổi ảnh, bỏ ảnh (404 sau khi bỏ), tệp .pdf bị chặn ngay ở trình duyệt với câu tiếng Việt, bấm Lưu sau khi đổi ảnh không báo xung đột phiên bản. **375px sáng:** `scrollWidth` = 375, lớp phủ đều và đậm hơn để chữ đọc rõ (đã thêm sau khi thấy ảnh làm rối chữ), dấu chấm vẫn bấm được (cao 44px). **Chưa thử:** 375px tối, ảnh rất lớn (gần 5 MB) trên đường truyền chậm, ảnh JPG thật từ máy ảnh có xoay (EXIF), nhiều dự án (hơn 10 chấm), tải ảnh bằng PM/SM thật qua giao diện (đã thử bằng test API), dữ liệu thật.

## Hero Trang chủ: slide đủ mọi dự án, chữ gọn, mốc mới, Cần chú ý hẹp ngang (03/12/2026)
CSDL tạm, 5 dự án (3 dự án thử có ảnh mẫu, dự án vừa tạo, và một dự án giả chưa có ngày và chưa chốt kỳ như DN-04, HN-03 của lão đại), số chi phí giả chèn vào bảng tổng. **1280px sáng:** 6 slide (tổng + 5 dự án), dự án chưa có số liệu hiện ảnh và dòng nhắn gọn; kết luận là viên thuốc nhỏ có mũi tên; mốc vòng rỗng, vạch đứng cam, chấm đặc xanh ngọc đọc rõ kể cả khi sát nhau ở gần 0 %; Cần chú ý rộng 236 px và cao tự nhiên. **Tối:** đã xem một slide có ảnh. **375px sáng:** `scrollWidth` = 375, Cần chú ý xếp dưới hero và đủ rộng (343 px). Lần đầu mock chi phí thiếu giá trị cho dự án thứ tư nên ra "NaN", đó là lỗi của mock thử chứ không phải của mã (đã sửa mock rồi xem lại). **Chưa thử:** dữ liệu thật của lão đại sau khi khởi động lại (4 dự án MAU01, HN-03, DN-04, VISION), 375px tối, bàn phím trên slide.

## Thông tin dự án, B4, B7, B5 dùng thước và dải số tiền (03/12/2026)
Dựng bằng số liệu giả (đưa vào `/dashboard/portfolio`, `/dashboard`, `/reports`, `/settlement`, `/change-requests/1`) trên CSDL tạm, tài khoản QT. **Thông tin dự án**: có báo cáo kỳ (chi cao hơn kế hoạch 10 điểm, khung "Vượt, Kỳ 3") và chưa chốt kỳ (chỉ có mốc thời gian, không còn dải chân trùng chữ). **B4**: hero hai mốc, khối mã ổn/chú ý/vượt, dải bốn khoản tiền, hai biểu đồ và bảng vẫn đúng chỗ. **B7**: lãi dương nhưng thấp hơn kế hoạch (thanh thực tế ngắn hơn) và lãi âm (−50 tỷ, số và thanh đỏ, vạch 0, khung cảnh báo). **B5**: bảng Trước/Sau/Chênh ba hàng. 1280px sáng: đọc rõ, không lỗi. 375px sáng: cả ba trang `scrollWidth` = 375, hero xếp dọc, thanh lãi gập hai dòng. Chủ đề tối đã đo màu ở B7 (nền dải, thanh kế hoạch cam, thanh âm đỏ, số lớn hồng nhạt). **Chưa thử:** 375px tối, B5 ở 375px, B4 ở 375px bằng ảnh chụp (mới đo `scrollWidth`), dữ liệu thật, bàn phím (Tab) trên ba trang này, chuyển động bị tắt bằng cài đặt hệ điều hành (có test tĩnh).

## Trang chủ gọn lại (02/12/2026)
Bỏ lưới thẻ dự án, hai ô số liệu một dòng, cột Tình hình trong bảng, khối tiến độ thu gọn. Dữ liệu thử 4 dự án (CSDL tạm, tài khoản QT) cộng bảng dựng bằng số liệu giả có báo cáo kỳ và NCR quá hạn. Khổ 1280px sáng: không tràn, cột Tình hình đủ thanh màu, chữ và NCR. 375px tối: `scrollWidth` bằng `clientWidth` (375), hai ô số liệu xếp dọc, bảng cuộn ngang trong khung, ba thẻ đo xếp dọc. Chưa thử 375px sáng và dự án thật có nhiều báo cáo.

## Thao tác nhiều dự án (03/12/2026, spec 021)
Dựng trên CSDL tạm 27 dự án, tài khoản QT, cổng 8765. **Xem gộp theo bước**: không tràn ngang ở 375px; bộ lọc xếp hai cột, ô tìm kiếm chiếm cả hàng; mỗi nhóm thu gọn; bảng trong nhóm là bảng cuộn ngang trong khung (chưa chuyển thành thẻ xếp dọc như plan nói, ghi vào "việc còn dở"). **Ghi nhiều dự án**: hộp 360px, mỗi dòng thành khối hai cột (dự án, mã, đối tượng chiếm cả hàng), nút Thêm dòng và Ghi tất cả bấm được; sáng và tối đều đủ tương phản, dòng lỗi có vạch đỏ và lý do bên dưới. **Nhập Excel nhiều dự án**: hộp vừa màn hình, bảng tóm tắt từng dự án cuộn trong khung, không tràn ngang. Chưa kiểm bằng điện thoại thật.

## Thao tác ngay trên danh sách nhiều dự án (04/12/2026, spec 022)
CSDL thử riêng (cổng 8122), tài khoản QS. **Chốt kỳ nhiều dự án** (hộp bảng kiểm): ở 375px hộp rộng 335px, không tràn ngang, mỗi dự án là một thẻ (mã, tên xuống dòng, kỳ), ô tick cảnh báo cao 44px, số kỳ sẽ chốt cập nhật khi tick; sáng và tối đều đọc được (viền cam ở thẻ có cảnh báo). **Thanh chọn dòng** `.xv-sel` thành lưới hai cột ở khổ nhỏ, nút cao 44px. Hộp xác nhận duyệt hàng loạt và bảng kết quả dùng chung hộp có sẵn. Chưa kiểm ở 375px: hộp sửa B5/B7 và hộp nhập Excel nhiều dự án B1/B2 (kiểm ở khổ rộng).

## Dòng tiền theo tiến độ (04/12/2026, spec 023)
CSDL thử riêng (cổng 8123), tài khoản QT, sáng và tối. Ở 375px: không tràn ngang (scrollWidth 375), hero, dải số tiền, biểu đồ (trục có vạch 0, chấm đáy) hiển thị đủ; ba bảng cuộn ngang trong khung của chính nó; nút Nhập/Tải/Xuất xuống hàng; trạng thái rỗng (dự án chưa nhập) hiện đúng. Chưa kiểm hộp nhập file ở 375px bằng file lỗi thật.
