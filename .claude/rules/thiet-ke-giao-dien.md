---
paths:
  - "frontend/**"
  - "specs/**"
---
# Quy trình thiết kế giao diện (lão đại dặn 27/11/2026, khỏi gõ lại)

Mỗi khi làm màn mới, đổi diện mạo hoặc sửa giao diện đáng kể, **tự tra cứu và dùng triệt để các skill thiết kế**, không chờ lão đại gọi tên:

1. **`frontend-design`** (`.claude/skills/`): chốt hướng thẩm mỹ cụ thể cho CCM, tránh mặc định chung chung (chữ hoa toàn bộ, một chữ đổi màu trong tiêu đề, thẻ giống hệt nhau, bóng xám, vệt sáng gradient). Lập kế hoạch ngắn (màu, chữ, bố cục) rồi tự soi lại trước khi code; chỉ dồn "độ táo bạo" vào **một** chỗ.
2. **`ui-ux-pro-max`**: chạy `python -X utf8 .claude/skills/ui-ux-pro-max/scripts/search.py "<từ khoá>" --design-system -p CCM` rồi tra thêm `--domain ux|style|typography|color`. Làm theo checklist cuối skill (tương phản 4,5:1, vùng chạm 44px, tiêu điểm bàn phím, `prefers-reduced-motion`, không emoji làm biểu tượng).
3. **`ui-design-system`**: mọi màu, cỡ chữ, khoảng cách, bo góc đi qua token trong `tokens.css`; không viết màu cứng ở nơi khác.
4. **`3d-web-experience`**: chỉ dùng khi một màn thật sự cần 3D. CCM là phần mềm dữ liệu nên **mặc định không dùng 3D**; Three.js/Spline là thư viện ngoài, cần hỏi lão đại trước khi tải (xem CLAUDE.md).
5. Skill sẵn có của dự án: `ui-controls` (nạp trước khi đụng form), `design:ux-copy` (chữ nút, lỗi, trạng thái rỗng), `mobile-check` (375px), `ui-ux-behaves:*` / `ui-design-review:*` (rà soát).

## Ngoại lệ: băng chuyền tự chạy ở hero Trang chủ (03/12/2026); 3D đã thử và BỎ
Quy tắc "mặc định không 3D" **vẫn nguyên**. Cùng ngày 03/12/2026 lão đại đã thử 3D hai lần và bỏ cả hai: (1) dựng thước tiến độ bằng Three.js, lão đại chê người dùng không đọc được (mốc chồng nhau) nên trả về thước phẳng; (2) dựng 3D làm nền phía sau hero, lão đại bảo bỏ. Thư viện Three.js (three@0.187.0) đã tải rồi **xoá khỏi dự án**; ai muốn thử lại phải hỏi lão đại trước (còn trong lịch sử git ở các commit `dca2d55` và `0b1a323`). Test `test_khong_con_nen_3d_lao_dai_da_bo` giữ điều này. **Bài học:** trang số liệu cho Tổng Giám đốc ưu tiên đọc được; hiệu ứng trang trí nặng không đáng đổi lấy sự rõ ràng.

Ngoại lệ còn lại về chuyển động tự chạy là **băng chuyền hero Trang chủ** (`ui/hero-slides.js`), lão đại yêu cầu ("cho chạy slide từng dự án"):
- Slide đầu là tổng mọi dự án (từ hai dự án trở lên), rồi từng dự án có số liệu; mỗi slide giữ nguyên thước phẳng, số lớn, kết luận và giá trị.
- Tự chạy sau 7 giây; **thanh tiến trình trong chấm đang chọn là animation CSS hữu hạn và chính nó báo hết giờ** (`animationend`), nên tạm dừng chỉ cần dừng animation.
- **Không có nút Tạm dừng và mũi tên** (lão đại bỏ 03/12/2026). Tự dừng khi **rê chuột vào khối (thả ra thì chạy tiếp)**, có tiêu điểm bàn phím trong khối, khối ra khỏi màn hình hoặc tab ẩn; chuyển tay bằng chấm hoặc phím trái/phải. **Máy bật "giảm chuyển động" thì không tự chạy.**
- Trợ năng: vùng `role=region` + `aria-roledescription=carousel`, mỗi slide là nhóm "i / n", slide không hiện có `aria-hidden` và `inert`, phím trái/phải. (Không còn nút Tạm dừng riêng nên WCAG 2.2.2 dựa vào dừng khi rê chuột/tiêu điểm; lão đại chọn như vậy.)
- **Ảnh đại diện làm nền slide (03/12/2026):** `<img class="hm-cover" alt="">` trong lớp `.hm-covers` (`aria-hidden`, `pointer-events: none`) dưới nội dung hero; lớp phủ `::after` dùng màu `--panel` (đặc ở trái, mờ dần sang phải và về phía dưới; khổ ≤ 768px phủ đều đậm hơn; tối hạ sáng ảnh bằng `filter`). Slide tổng và dự án chưa có ảnh thì không có nền ảnh. Ảnh phóng nhẹ 9 giây (`hm-kb`) chỉ trong `no-preference`.
- Không có CSS `infinite` mới (`test_021_motion_static.py` vẫn đúng); test giữ ràng buộc: `tests/test_home_hero_static.py`.
- Trang khác (Thông tin dự án, B4, B7) **chưa** dùng băng chuyền; muốn thêm phải hỏi lại.

## Ràng buộc kỹ thuật không đổi
HTML/JS/CSS thuần, không build, không CDN, font Roboto cục bộ (đổi font phải hỏi trước vì là tải tệp); CSP cấm `style=` và `<script>` nội tuyến; cấm `alert/confirm/prompt`; tăng `?v=` khi sửa CSS/JS.

## Cách làm
- Đổi diện mạo thì sửa **token và lớp `skin.css`** (nạp cuối cùng, sau `dark.css`) trước; chỉ đụng HTML/JS khi CSS không đủ.
- Phải đẹp ở **cả sáng lẫn tối** (`data-theme`), kiểm bằng trình duyệt: chạy máy chủ thử cổng khác 8100 với CSDL tạm, đăng nhập, chụp cả hai chủ đề và khổ 375px, không tràn ngang, không lỗi console.
- Xong thì cập nhật `giao-dien-azb.md` (mô tả diện mạo hiện tại), chạy toàn bộ test, rồi `commit-merge`.

## Diện mạo hiện tại: "Bản vẽ thi công" (27/11/2026)
Phẳng, viền mảnh, nền giấy kẻ ô mờ. **Cam an toàn `#f47a20` = "bạn đang ở đây"**: thanh cam bên trái mục thanh bên đang mở, chấm cam trên đường ray bước hiện tại, thanh bên trái khung tên đầu trang. Không dùng cam làm nền nút hay chữ nhỏ. Tiêu đề chữ thường, không chữ hoa toàn bộ. Bỏ vệt sáng lục lam, kính mờ, chuyển động nền.

**Bố cục (27/11/2026, bản thanh bên; gọn lại 01/12/2026):** thanh bên trái cố định, luôn tối. **Trục chính luôn mở**: việc chung (Trang chủ, Dự án, Việc chờ tôi, Thư viện mẫu) → *Dự án đang chọn* (thẻ dự án, **bấm vào là sang Thông tin dự án**, rồi đường ray B0–B7, NCR là mục con thụt vào dưới B4). **Nhóm phụ gập được** (`<details>`, `sideGroup()` ở `shell.js`): *Dữ liệu nền* (Mã chi phí, Ánh xạ mã), *Hợp đồng & thanh toán* (7 mục chính + nhãn phụ *Thiết lập*: Đối tác, Danh mục dùng chung, Quy trình duyệt), *Quản trị*. Mặc định gập; nhớ lựa chọn người dùng ở `localStorage` (`ccm.navgroups`); trang đang mở nằm trong nhóm thì nhóm tự bung và thanh bên cuộn tới mục đó (không ghi đè lựa chọn đã lưu). **Thùng rác ghim ở chân** thanh bên; vùng menu tự cuộn riêng. Lý do: 6 nhóm với ~27 mục luôn mở làm thanh bên dài, khó tìm (lão đại phản ánh 01/12/2026). Thanh trên chỉ có ô chọn dự án, nút đổi giao diện, tài khoản. Điện thoại (≤ 860px): thanh bên trượt ra từ trái bằng nút ☰, có lớp mờ, Esc hoặc bấm ra ngoài để đóng. Mã ở `shell.js` (`renderNavbar`, `renderTopbar`, `renderProjectbar`), CSS ở cuối `skin.css`. Thêm trang mới thì thêm mục vào đúng nhóm trong `navLinks()`.

**Đường ray theo vai trò (27/11/2026):** ai cũng thấy đủ B0–B7. Bước mà vai trò của người này ở dự án đang chọn chỉ được xem thì chữ mờ nhẹ (cỡ 14px), ghi "Chỉ xem" (`.flow-note`), vẫn là liên kết bấm được; bước có việc làm giữ chữ sáng. Dữ liệu từ `step_access` của dự án, vẽ bằng `flowSteps()` / `paintFlow()` ở `shell.js`, vẽ lại khi đổi dự án.

**Chuyển động (chỉ chỗ đáp lại thao tác hoặc báo nội dung mới; hiệu ứng hiện vào dùng `animation-fill-mode: backwards`, không dùng `both`, vì giữ `transform` sau khi chạy sẽ làm menu chọn `position: fixed` bên trong bị lệch và đẩy thân hộp thoại dài ra, lỗi 27/11/2026 ở hộp "Đính kèm tệp"):** chuyển trang hiện nhẹ 0,22s; đường ray quy trình vẽ xuống một lần khi tải; thanh cam mục đang mở trượt vào; biểu tượng menu nhích khi rê chuột; số đếm nảy khi hiện; hộp thoại nảy vào 0,2s; dòng bảng và ô số liệu hiện lần lượt; màu chuyển mượt khi đổi sáng/tối; thanh trên đổ bóng khi cuộn; thanh bên điện thoại trượt 0,25s. Tự tắt khi hệ điều hành bật "giảm chuyển động" (`base.css`). Không thêm chuyển động tự chạy lặp mãi (ngoại lệ duy nhất từ 02/12/2026: vòng sóng báo ở số việc chờ trên thanh bên, `ring` trong `skin.css`).

**Học từ cuongmeai.com (02/12/2026, lão đại yêu cầu):** lấy 4 hiệu ứng đáp lại thao tác, viết lại bằng CSS/JS thuần (không chép mã nguồn trang đó, không tải thư viện): (1) thanh tiến độ cuộn cam 3px ở mép trên (`body::before`, `animation-timeline: scroll(root)`, trình duyệt cũ không hỗ trợ thì không hiện); (2) thẻ số liệu `.stat`, `a.tile` nhấc 3px khi rê chuột kèm góc nhấn và vệt sáng theo con trỏ (`spotlight()` ở `ui/motion.js`; chỉ khi thiết bị có chuột `hover: hover`); (3) nút `.cb-btn` nhấc 1px khi rê, co 0,97 khi ấn; (4) khối `.panel` nằm dưới màn hình hiện dần khi cuộn tới (`initMotion()` ở `ui/motion.js`, lớp `.rv`/`.rv-in`, xong thì gỡ hết lớp và `transition-delay` để không giữ `transform`). **Cố ý không lấy** các hiệu ứng chạy lặp của trang đó (băng chuyền logo, chữ bay lơ lửng, chớp con trỏ, nhịp xung) vì trái quy tắc "không chạy lặp mãi". Giảm chuyển động thì `initMotion()` không chạy và thanh cam ẩn.

**Đợt 2 (02/12/2026, lão đại: "cần animation nhiều vào", dùng skill `web-animation-design` và `make-interfaces-feel-better`):** đường cong `--ease-out` (cubic-bezier 0.23,1,0.32,1) và `--ease-spring`; thanh bên vào lần lượt từ trái lúc mở app (`.nav-intro` do `initMotionExtras()` gắn 1,5 giây rồi gỡ) và nền quét khi rê chuột; tiêu đề trang trượt vào; các khối con của `.stack` hiện lần lượt; `.panel` đổ bóng khi rê (không dùng transform để khỏi lệch menu chọn `position: fixed` bên trong); nút chính có ánh quét, mọi nút `.cb-btn` có gợn sóng từ chỗ bấm (`.cb-ripple`); ô nhập nở vòng sáng khi chọn; dòng bảng có vạch cam trượt vào; nhãn trạng thái bật ra; số nguyên trần ở `.stat-n`/`.tile-num` đếm từ 0; thẻ đăng nhập nổi lên và từng dòng hiện lần lượt. Hover chỉ bật trên thiết bị có chuột (`@media (hover: hover)`); giảm chuyển động thì tắt hết. Bản này nới quy tắc cũ về chuyển động nhưng vẫn không chạy lặp ngoài vòng sóng ở số việc chờ.
