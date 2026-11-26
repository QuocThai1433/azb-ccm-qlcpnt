# 001 – Nền tảng: đăng nhập, người dùng, phân quyền, nhật ký, thùng rác, khung giao diện

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Phụ thuộc: 000
- Mục tiêu: có chỗ đứng chung (người dùng, quyền, nhật ký, giao diện) để mọi tính năng sau cắm vào, không tính năng nào phải tự lo đăng nhập hay kiểm quyền.

## 1. Phạm vi
**Trong:** đăng nhập và đăng xuất, quản lý người dùng, phòng ban, vai trò theo dự án, phạm vi nhóm code, đổi và đặt lại mật khẩu, nhật ký hoạt động, thùng rác, trang "Việc chờ tôi", khung giao diện dùng chung (000 mục 10) và các thành phần giao diện dùng lại.

**Ngoài:** đăng nhập một lần (SSO), tự đăng ký có hiệu lực ngay không qua duyệt (tự đăng ký chờ duyệt làm ở spec 009), quên mật khẩu qua email (chờ Q11), xác thực hai lớp.

## 2. Người dùng và phòng ban
- Người dùng: họ tên, email công ty (duy nhất, dùng để đăng nhập), phòng ban (một hoặc nhiều), trạng thái (hoạt động, vô hiệu). Không xoá người dùng; chỉ vô hiệu để giữ nguyên nhật ký và dữ liệu cũ.
- Phòng ban là danh mục do QT quản lý (VT, CCM, HSSE, Thiết bị, Biện pháp, HCNS, Dự thầu, Kế toán…). Đổi tên được; ngừng dùng được; không xoá.
- Tự đăng ký chỉ tạo yêu cầu chờ duyệt, không cấp quyền (bổ sung 26/11/2026, xem `specs/009-tu-dang-ky/spec.md`; đã duyệt và làm xong). QT tạo tài khoản và đặt **mật khẩu tạm dùng một lần**; người dùng đăng nhập lần đầu bị buộc đổi mật khẩu trước khi làm gì khác.
- **Khởi tạo lần đầu (bổ sung 26/11/2026 khi lập plan):** không có tài khoản mặc định kiểu admin/admin. Người quản lý máy chủ chạy **một lệnh dòng lệnh** để tạo QT đầu tiên (hỏi email, họ tên, mật khẩu tạm), lệnh chỉ chạy được khi chưa có QT nào hoặc có cờ xác nhận rõ. **Luôn còn ít nhất một QT đang hoạt động:** không vô hiệu hoá hay gỡ vai trò QT cuối cùng.

## 3. Vai trò và phạm vi quyền
- Vai trò cố định như 000 mục 6. QT gán cho từng người: (vai trò, dự án). Một người có nhiều dòng gán.
- Nhóm code: với vai trò TP/NV/CT, QT gắn thêm danh sách phòng; quyền thấy và sửa code suy ra từ bảng "code ↔ phòng" của dự án (002). P.CCM thấy mọi code.
- Quyền chi tiết theo hành động là bảng ở 000 mục 7. Quyền kiểm **ở máy chủ** (R14).
- Người không được gán vào dự án không thấy dự án đó trong danh sách, kể cả tên và mã.
- Gán hoặc gỡ quyền có hiệu lực ngay ở lần gọi tiếp theo, không cần người kia đăng nhập lại.

## 4. Đăng nhập, phiên, mật khẩu
Các thông số dưới đây là đề xuất, QT chỉnh được trong cấu hình.
- Mật khẩu tối thiểu 10 ký tự, không trùng email, không nằm trong danh sách mật khẩu phổ biến đi kèm phần mềm.
- Sai mật khẩu 5 lần liên tiếp trong 15 phút: khoá đăng nhập tài khoản đó 15 phút. Thông báo luôn giống nhau dù email có tồn tại hay không ("Email hoặc mật khẩu chưa đúng").
- Phiên hết hạn sau 60 phút không thao tác hoặc tối đa 12 giờ kể từ lúc đăng nhập; hết hạn thì giao diện đưa về trang đăng nhập và giữ lại nội dung đang gõ nếu có thể.
- Người dùng đổi mật khẩu cần nhập mật khẩu cũ; đổi xong các phiên khác của họ bị đăng xuất.
- QT đặt lại mật khẩu cho người khác bằng mật khẩu tạm dùng một lần. QT **không bao giờ xem được** mật khẩu của ai.
- Mọi lần đăng nhập thành công hoặc thất bại đều ghi vào nhật ký.

## 5. Nhật ký hoạt động
- Theo R8. Có trang xem cho QT (toàn hệ thống) và PM/SM (trong dự án mình): lọc theo thời gian, người, đối tượng, hành động; xem được giá trị trước/sau của từng thay đổi.
- Chỉ thêm, không sửa, không xoá. Không ghi mật khẩu, không ghi nội dung tệp đính kèm.
- Lưu tối thiểu 5 năm (đề xuất).

## 6. Thùng rác
- Xoá bất kỳ bản ghi nghiệp vụ = đặt dấu "đã xoá" kèm người xoá, thời điểm, lý do (tuỳ chọn). Bản ghi đã xoá biến mất khỏi danh sách và báo cáo, nhưng còn trong thùng rác.
- Trang "Thùng rác" theo dự án: liệt kê, tìm, khôi phục. Người khôi phục phải có quyền sửa loại bản ghi đó. QT khôi phục được mọi thứ.
- Không có nút xoá vĩnh viễn trong ứng dụng (R7).
- Không xoá được bản ghi mà bản ghi khác còn đang dùng (ví dụ mã chi phí đã có dòng thực tế); giao diện báo "Mã này đang được dùng ở N dòng, chỉ có thể ngừng dùng".

## 7. Việc chờ tôi
Trang riêng của mỗi người, gom ở mọi dự án họ có quyền: phiếu bàn giao chờ nhận, Rev chờ ý kiến/duyệt, KH chi tiết chờ duyệt, dòng thực tế chờ kiểm tra, NCR chờ giải trình hoặc chờ đóng. Mỗi dòng ghi tên việc, dự án, ai gửi, từ khi nào, và bấm vào đi thẳng tới màn hình xử lý. Số việc hiện trên menu. Đợt 1 không gửi email (R13).

## 8. Khung giao diện dùng chung
Theo 000 mục 10. Spec này chịu trách nhiệm dựng khung và các thành phần để mọi tính năng dùng lại:
- Trang đăng nhập, trang đổi mật khẩu bắt buộc, khung chính (thanh trên, menu, thanh dự án, thanh bước B0–B7, chân trang).
- Thành phần: toast, `confirmBox`, `ask`, `askChoice`, bảng có phân trang/tìm/lọc/sắp xếp, ô chọn tuỳ biến (có ô tìm trong danh sách), ô ngày tuỳ biến, nút chọn tệp tuỳ biến có kéo-thả, thẻ trạng thái (ổn/chú ý/vượt), trạng thái rỗng, trạng thái đang tải, trang lỗi 403/404/500 bằng tiếng Việt.
- Thanh chọn dự án chỉ liệt kê dự án người đó có quyền.
- Mọi chữ giao diện nằm ở một nơi tập trung (000 mục 10).

## 9. Tiêu chí chấp nhận
- **TC1** Đăng nhập đúng email và mật khẩu vào được; sai một trong hai trả cùng một thông báo, không tiết lộ email có tồn tại hay không.
- **TC2** Sai 5 lần liên tiếp trong 15 phút thì lần thứ 6 bị từ chối kể cả khi nhập đúng; sau 15 phút đăng nhập lại được. Mỗi lần đều có nhật ký.
- **TC3** Tài khoản mới hoặc vừa được đặt lại mật khẩu: mọi trang và API ngoài "đổi mật khẩu" bị chặn tới khi đổi xong; mật khẩu mới ngắn hơn 10 ký tự hoặc trùng email bị từ chối kèm lý do.
- **TC4** Phiên hết hạn đúng theo cấu hình (60 phút không thao tác, 12 giờ tuyệt đối); gọi API sau khi hết hạn trả 401.
- **TC5** Đổi mật khẩu làm mọi phiên khác của người đó mất hiệu lực.
- **TC6** QT tạo người dùng, đặt lại mật khẩu, gán và gỡ quyền được; người không phải QT làm các việc này nhận 403. Không API nào trả mật khẩu hay mã băm.
- **TC7** Người dùng chưa được gán vào dự án X: dự án X không có trong danh sách, tìm kiếm không thấy, gọi thẳng trả 403/404, thanh chọn dự án không hiện.
- **TC8** Người dùng thuộc P.VT chỉ thấy và sửa được code gắn với P.VT; không thấy dòng của code khác; người thuộc P.CCM thấy tất cả code của dự án.
- **TC9** Gỡ quyền một người đang đăng nhập có hiệu lực ngay ở yêu cầu kế tiếp của họ.
- **TC10** Vô hiệu một người dùng: họ không đăng nhập được, các dữ liệu và nhật ký họ tạo vẫn còn nguyên và hiện đúng tên.
- **TC11** Trang nhật ký lọc được theo người, dự án, thời gian, hành động; hiện giá trị trước/sau; không có API sửa hay xoá nhật ký.
- **TC12** Xoá một bản ghi đưa vào thùng rác kèm người xoá và thời điểm; khôi phục đưa về đúng vị trí cũ; người không có quyền sửa loại bản ghi đó khôi phục bị từ chối.
- **TC13** Xoá một bản ghi đang được bản ghi khác dùng bị từ chối với thông báo nêu số nơi đang dùng.
- **TC14** "Việc chờ tôi" chỉ liệt kê việc thuộc dự án và nhóm code người đó có quyền; số trên menu khớp số dòng; bấm vào đi đúng màn hình xử lý.
- **TC15** Khung giao diện ở 375px: menu thu thành ☰, thanh bước cuộn ngang, hộp thoại vừa màn hình, không tràn ngang (kế thừa TC-G4).
- **TC16** Có test chứng minh `confirmBox` và `ask` là bất đồng bộ và không có trường hợp gọi thiếu `await` (kế thừa TC-G1).
- **TC17** Không vô hiệu hoá được và không gỡ được vai trò của QT hoạt động cuối cùng; thông báo nêu cách xử lý (tạo QT khác trước).
- **TC18** Lệnh khởi tạo tạo được QT đầu tiên khi hệ thống chưa có QT; chạy lại khi đã có QT bị từ chối trừ khi có cờ xác nhận; không có tài khoản hay mật khẩu mặc định nào trong mã, dữ liệu mẫu hay tài liệu.

## 10. Hướng dẫn cần viết
Người dùng: đăng nhập, đổi mật khẩu, "Việc chờ tôi". Quản trị: tạo người dùng, gán vai trò, đặt lại mật khẩu, xem nhật ký, khôi phục từ thùng rác. Lập trình viên: cách thêm một quyền mới.

## 11. Câu hỏi còn mở riêng của tính năng
Q11 (HTTPS, email, diệt virus) ở 000 mục 14. Hiện chưa có email nên "quên mật khẩu" phải qua QT.
