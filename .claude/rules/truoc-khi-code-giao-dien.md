---
paths:
  - "frontend/**"
  - "specs/**"
---
# Cổng trước khi code giao diện (lão đại dặn 27/11/2026)

**Chưa qua cổng này thì chưa được viết dòng HTML/CSS/JS nào có người dùng nhìn thấy.** Mục tiêu: giao diện đẹp, đồng nhất, không làm ẩu. Áp dụng cho màn mới, đổi diện mạo, sửa giao diện đáng kể; sửa nhỏ một chỗ thì làm bước 1, 2, 5 và 6.

## Bước 0 – Tự tra skill, không chờ lão đại gọi tên
Đầu mỗi việc giao diện, rà danh sách skill đang có (skill của dự án trong `.claude/skills/`, skill của plugin, skill toàn máy), chọn cái nào dùng được thì dùng và **nói một dòng đã dùng skill nào, bỏ skill nào vì sao**. Không có skill khớp thì ghi rõ "không có skill khớp", không bỏ qua im lặng.

| Việc | Skill dùng (nếu có trong phiên) |
|---|---|
| Tìm mẫu sẵn có trong CCM (thẻ, bảng, biểu mẫu, hộp thoại) | `ui-consistency:finding-patterns` |
| Lên kế hoạch màn, chốt bố cục | `ui-consistency:planning`, `ui-consistency:design` |
| Hướng thẩm mỹ, chữ, màu | `frontend-design`, `ui-ux-pro-max` |
| Token, khoảng cách, bo góc | `ui-design-system`, `ui-consistency:values` |
| Ô chọn, ô nhập, nút, ô ngày | `ui-controls` (nạp **trước** khi viết form) |
| Hành vi: bảng, form, hộp thoại, tab, trạng thái rỗng/lỗi/đang tải | `ui-ux-behaves:ui-ux` và các `ui-ux-behaves:ui-ux-table/form/dialog/tabs/date/active/passive` khớp với màn |
| Chữ nút, thông báo lỗi, trạng thái rỗng | `design:ux-copy` |
| Biểu đồ, thẻ số liệu | `ui-ux-behaves:ui-ux-chart`, `dataviz` |
| Màn có 3D | `3d-web-experience` (mặc định **không** dùng, xem `thiet-ke-giao-dien.md`) |

## Bước 1 – Đọc cái đã có
Đọc `thiet-ke-giao-dien.md`, `giao-dien-azb.md`, `tokens.css`, `skin.css` và **một màn tương tự đã làm** trước khi tạo cái mới. Dùng lại lớp CSS, hàm dựng, hộp thoại đã có; không chép một biến thể mới của cùng một thứ.

## Bước 2 – Chốt kế hoạch ngắn rồi mới code
Viết (trong câu trả lời hoặc `plan.md`) đủ 6 ý, mỗi ý một dòng:
1. Người dùng làm gì ở màn này, vai trò nào, việc chính là việc gì.
2. Bố cục và thứ tự thông tin (cái quan trọng nhất ở đâu).
3. Dùng lại thành phần nào có sẵn; thành phần nào phải làm mới và vì sao.
4. Đủ trạng thái: đang tải, rỗng, lỗi, không có quyền, nhiều dữ liệu.
5. Chữ trên màn (nút, nhãn, lỗi) bằng tiếng Việt, câu ngắn, nút ghi động từ cụ thể.
6. Điểm nhấn duy nhất của màn (chỉ một chỗ táo bạo, phần còn lại yên tĩnh).

Yêu cầu mơ hồ hoặc nhiều hướng thì dùng `hoi-nguoc-lam-ro`, không đoán.

## Bước 3 – Dựng theo token
Màu, cỡ chữ, khoảng cách, bo góc lấy từ token; không màu cứng, không `style=`, không `<script>` nội tuyến, không `alert/confirm/prompt`. Đổi diện mạo thì sửa token và `skin.css` trước. Dùng dữ liệu thật dạng (số dài, tên dài, nhiều dòng), không chỉ dữ liệu mẫu ngắn.

## Bước 4 – Tự soi trước khi báo xong
Chạy máy chủ thử (cổng khác 8100, CSDL tạm), mở bằng trình duyệt trong app hoặc `playwright-cli`, rồi kiểm:
- Sáng **và** tối (`data-theme`), khổ 375px (skill `mobile-check`), không tràn ngang, không lỗi console.
- Tương phản chữ 4,5:1, vùng chạm ≥ 44px, tiêu điểm bàn phím thấy rõ, Esc đóng hộp thoại, `prefers-reduced-motion` được tôn trọng.
- Trạng thái rỗng, lỗi, đang tải thật sự hiện ra (ép lỗi để xem), không chỉ trường hợp thành công.
- Rà bằng `ui-consistency:verifying` hoặc `ui-ux-behaves:review` / `ui-design-review:review`, **sửa những điểm đáng sửa** rồi mới báo.
- Chụp màn hình sáng/tối/375px làm bằng chứng cho lão đại.

## Bước 5 – Đóng việc
Tăng `?v=` trong html, cập nhật `giao-dien-azb.md` / `docs/kiem-tra-375px.md` nếu diện mạo hoặc kết quả kiểm đổi, chạy toàn bộ test (`scripts\test.bat`), rồi `commit-merge`.

## Bước 6 – Không làm
- Không "làm cho chạy trước, đẹp sau".
- Không tải font, thư viện, ảnh từ ngoài khi chưa hỏi lão đại (tên tệp, nguồn, dung lượng).
- Không báo xong khi chưa tự nhìn màn hình thật.
