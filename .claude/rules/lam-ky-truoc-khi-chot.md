# Làm kỹ, kiểm mọi trường hợp rồi mới chốt (lão đại dặn 27/11/2026)

Áp dụng cho **mọi việc** sửa mã, dữ liệu hoặc tài liệu của CCM. Mục tiêu: không để lão đại là người phát hiện lỗi sau khi đã báo xong.
Cách làm từng bước nằm ở skill `kiem-truoc-khi-chot` (`.claude/skills/kiem-truoc-khi-chot/SKILL.md`); quy tắc cứng ở dưới.

## 1. Tra skill trước, thiếu thì tạo
- Đầu mỗi việc, rà skill có sẵn (dự án `.claude/skills/`, plugin, toàn máy; có thể tìm bằng `SearchSkills`). Dùng cái khớp và **nói một dòng đã dùng skill nào**.
- Không có skill khớp mà việc sẽ lặp lại thì **tạo skill dự án** trong `.claude/skills/<tên>/SKILL.md` (có `name`, `description` nói rõ khi nào dùng), rồi ghi vào bảng skill ở `CLAUDE.md`. Việc làm một lần thì ghi "không có skill khớp", không bỏ qua im lặng.

## 2. Liệt kê mọi trường hợp trước khi viết mã
Lập bảng ngắn các trục sau, mỗi ô khả dĩ phải có một test hoặc một lần thử thật:
| Trục | Ví dụ phải kiểm |
|---|---|
| Vai trò | QT, từng vai có quyền, vai chỉ xem, vai theo phòng (chỉ thấy mã của phòng), người gửi tự duyệt bản mình gửi |
| Trạng thái dự án và phiên bản | Bàn giao, Lập ngân sách, Lập kế hoạch, Thực hiện, Đã đóng; Nháp, Chờ duyệt, Đã duyệt, bị trả về |
| **Nguồn gốc dữ liệu** | Rev lập ở B1 và Rev **sinh từ B5** (không có bước phòng xác nhận); kế hoạch v1 và v2+; kỳ đã chốt và kỳ đang mở; bản đã bỏ trong Thùng rác |
| Dữ liệu | Trống, có ít, có rất nhiều; số 0, số âm, rất lớn; ngày quá khứ, hôm nay, tương lai; mã đã ngừng dùng; mã cha và mã lá |
| Thứ tự thao tác | Làm lại sau khi bị từ chối, hai người cùng sửa (xung đột phiên bản), phiên hết hạn giữa chừng |
| Giao diện | Sáng và tối, khổ 375px, danh sách rỗng, đang tải, lỗi |

Lỗi từng gặp vì bỏ sót một ô (đừng lặp lại): khối "Phòng cần xác nhận" hiện "chờ" ở Rev02 sinh từ B5; cây mã xếp lộn cha-con khi `sort_order` chạy lại theo từng cấp; kế hoạch tuần lệch với ngày bắt đầu kỳ nên báo cáo B4 báo "vượt kế hoạch (bằng 0)"; chi phí ngày tương lai bị chặn.

## 3. Kiểm thật, không chỉ chạy test
1. Test toàn bộ xanh (`scripts\test.bat`); mỗi lỗi tìm thấy phải thêm test giữ lỗi đó.
2. Sửa giao diện hoặc luồng nghiệp vụ thì **chạy app và thao tác thật** bằng trình duyệt trong app, đủ các vai liên quan; chụp hoặc đọc lại màn hình để xác nhận, không suy từ mã.
3. App đang chạy dùng mã cũ cho tới khi khởi động lại: nói rõ cho lão đại khi cần tắt và chạy lại `scripts\run.bat`.
4. Đọc lại diff trước khi commit; tài liệu (`docs/`, `README.md`, `CLAUDE.md`, hướng dẫn tập huấn) sửa **trong cùng commit**.

## 4. Dữ liệu thử và việc không đảo ngược
- Dữ liệu thử chạy trên CSDL của worktree (cổng khác 8100). **Chỉ nạp vào CSDL thật khi lão đại nói rõ**, và khi xong chuyển tài khoản/dự án mẫu vào Thùng rác (người dùng chỉ vô hiệu hoặc thùng rác, không xoá cứng).
- Tài khoản mẫu: mật khẩu mẫu không chép vào mã, tài liệu hay commit; chạy xong thì bỏ.
- **Hỏi trước khi làm bước không đảo ngược**: duyệt cuối Rev, chốt kỳ, đóng dự án (B7), khoá bản đã duyệt, xoá. Hệ thống chặn lệnh nào thì **dừng và báo**, không tìm đường vòng.
- Không tự tạo tài khoản, phân quyền hoặc đổi mật khẩu thật nếu lão đại chưa cho phép.

## 5. Chốt việc
Chỉ báo "xong" khi: bảng trường hợp đã kiểm, test xanh, đã thử trên app (hoặc nói rõ phần **chưa** thử và vì sao), tài liệu đã sửa. Báo cáo phải nêu: đã làm gì, đã kiểm gì, **chưa kiểm gì**, còn việc dọn nào (tài khoản mẫu, server thử). Sau đó dùng skill `commit-merge`.
