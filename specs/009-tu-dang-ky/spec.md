# 009 – Tự đăng ký tài khoản, chờ Quản trị viên duyệt

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt, làm xong, nghiệm thu và gộp `main` ngày 26/11/2026** · Phụ thuộc: 001
- Lý do: lão đại (26/11/2026) thấy bất tiện khi chỉ Quản trị viên (QT) mới tạo được tài khoản; trang đăng nhập hiện không có lối nào cho người mới. Chọn kiểu "đăng ký rồi chờ duyệt" để vẫn giữ nguyên tắc phân quyền của 001 và 000 mục 6–7.
- Sửa 001 mục 1 và mục 2: "Không có tự đăng ký" đổi thành "tự đăng ký chỉ tạo **yêu cầu**, không tạo quyền" (xem bên dưới).

## 1. Phạm vi
**Trong:** nút "Đăng ký" ở trang đăng nhập; trang đăng ký; danh sách "Yêu cầu đăng ký" cho QT duyệt hoặc từ chối; thông báo trạng thái cho người đăng ký.

**Ngoài:** xác minh email bằng thư (chờ Q11, chưa có email hệ thống); đăng nhập một lần (SSO); tự gán vai trò; đăng ký cho email ngoài công ty.

## 2. Hành vi
- Trang đăng ký có: họ tên, email công ty, phòng ban (chọn từ danh mục), mật khẩu và nhập lại mật khẩu. Mật khẩu theo đúng chính sách ở 001 mục 4.
- **Chỉ nhận email đúng tên miền công ty** (mặc định `@azb.com.vn`, QT chỉnh được trong cấu hình).
- Đăng ký xong, tài khoản ở trạng thái **chờ duyệt**: chưa đăng nhập được, chưa có vai trò, chưa thấy dự án nào. Người đăng ký thấy thông báo "Yêu cầu đã gửi, chờ quản trị viên duyệt".
- Đăng nhập khi đang chờ duyệt báo rõ "Tài khoản đang chờ duyệt" (không nhầm với sai mật khẩu). Bị từ chối thì báo "Yêu cầu đăng ký chưa được chấp nhận, liên hệ quản trị viên".
- QT thấy danh sách yêu cầu (họ tên, email, phòng, thời điểm). **Duyệt** = kích hoạt tài khoản, **chưa có vai trò**, QT gán vai trò ở trang người dùng như thường lệ. **Từ chối** kèm lý do tuỳ chọn. Duyệt và từ chối đều ghi nhật ký.
- Người dùng mới duyệt không bị buộc đổi mật khẩu (họ tự đặt lúc đăng ký).
- Email đã có tài khoản (kể cả đang chờ, bị từ chối hoặc vô hiệu): trả cùng một thông báo trung tính "Yêu cầu đã gửi" để không lộ email nào có trong hệ thống; chỉ ghi nhật ký.
- Chống lạm dụng: giới hạn số lần đăng ký theo địa chỉ máy trong một khoảng thời gian (đề xuất 5 lần/giờ); mật khẩu và nội dung form không ghi vào nhật ký.

## 3. Tiêu chí chấp nhận
- **TC1** Đăng ký hợp lệ tạo tài khoản chờ duyệt, không đăng nhập được, không có vai trò, không thấy dự án.
- **TC2** Email ngoài tên miền công ty bị từ chối với thông báo rõ.
- **TC3** Mật khẩu yếu bị từ chối theo chính sách 001 mục 4.
- **TC4** Email đã tồn tại cho cùng một thông báo thành công như email mới, và không tạo thêm bản ghi.
- **TC5** Chỉ QT xem, duyệt, từ chối được yêu cầu; người khác bị 403.
- **TC6** Duyệt xong người đó đăng nhập được nhưng chưa có vai trò; từ chối thì không đăng nhập được và báo đúng lý do.
- **TC7** Đăng ký, duyệt, từ chối đều có dòng nhật ký, không chứa mật khẩu.
- **TC8** Vượt giới hạn số lần đăng ký thì bị chặn tạm thời.
- **TC9** Trang đăng ký đạt khổ 375px, không dùng hộp thoại gốc, có nhãn và lỗi theo từng ô (theo `giao-dien-azb.md`).

## 4. Hướng dẫn cần viết
Cập nhật `docs/huong-dan/01-dang-nhap-va-viec-cho-toi.md` (cách đăng ký) và `02-quan-tri-nguoi-dung.md` (duyệt yêu cầu).

## 5. Câu hỏi còn mở (đang dùng mặc định)
- Q-A: tên miền cho phép, mặc định `azb.com.vn`.
- Q-B: yêu cầu chờ quá 30 ngày có tự hết hạn không, mặc định **không**.
- Q-C: QT có nhận thông báo khi có yêu cầu mới không, mặc định hiện ở trang "Việc chờ tôi" của QT, chưa gửi email.
