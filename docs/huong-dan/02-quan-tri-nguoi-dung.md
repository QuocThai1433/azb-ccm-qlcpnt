# Hướng dẫn 2: Quản trị người dùng, phòng ban, vai trò, nhật ký

Dành cho **quản trị viên hệ thống (QT)**. Người không có vai trò QT không thấy mục QUẢN TRỊ, và nếu gõ thẳng địa chỉ sẽ nhận "Bạn không có quyền xem trang này". Quyền luôn được máy chủ kiểm lại, không chỉ ẩn nút.
Cập nhật: 26/11/2026 · Ảnh dùng dữ liệu thử.

## 1. Nguyên tắc
- Người dùng có thể **tự đăng ký**, nhưng việc đó chỉ tạo một **yêu cầu chờ duyệt**: chưa đăng nhập được, chưa có vai trò. Chỉ QT duyệt yêu cầu, tạo tài khoản và gán vai trò (mục 2b).
- **Không xoá người dùng**, chỉ **vô hiệu hoá** (để giữ nguyên lịch sử và dữ liệu họ đã tạo). Cũng không xoá phòng ban, chỉ ngừng dùng.
- Mọi thao tác của bạn đều ghi vào **nhật ký** và không sửa được.
- Luôn phải còn **ít nhất một QT đang hoạt động**.

## 2. Thêm người dùng
QUẢN TRỊ → **Người dùng** → **Thêm người dùng**.

![Danh sách người dùng](anh/nguoi-dung-danh-sach.jpg)

1. Nhập **email công ty** (dùng để đăng nhập, không đổi được sau này), **họ tên**, và (không bắt buộc) tick các **phòng ban**.

![Thêm người dùng](anh/nguoi-dung-them.jpg)

2. Bấm **Tạo tài khoản**. Hệ thống sinh **mật khẩu tạm** ngẫu nhiên 14 ký tự và hiện **đúng một lần**.

![Mật khẩu tạm](anh/nguoi-dung-mat-khau-tam.jpg)

3. Bấm **Sao chép** và gửi cho người đó qua kênh an toàn (nhắn trực tiếp, không gửi vào nhóm chung). Bấm **Đã ghi lại**.

**Mật khẩu tạm không xem lại được**, vì hệ thống không lưu bản gốc, và nó không có trong nhật ký. Lỡ mất thì dùng **Đặt lại mật khẩu** để cấp mật khẩu tạm mới. Người dùng mới sẽ thấy nhãn "Chờ đổi mật khẩu tạm" cho tới khi họ đăng nhập và đổi.

## 2b. Duyệt yêu cầu đăng ký
QUẢN TRỊ → **Yêu cầu đăng ký**. Mỗi yêu cầu đang chờ cũng hiện thành một dòng ở **Việc chờ tôi** của QT.

- Bảng có họ tên, email, phòng ban, thời điểm gửi; ba tab **Đang chờ**, **Đã duyệt**, **Đã từ chối**; ô tìm theo tên hoặc email.
- **Duyệt**: tạo tài khoản ngay với email và mật khẩu người đó đã đặt (không cần cấp mật khẩu tạm). Người này **chưa có vai trò nào**: vào **Người dùng** để gán vai trò và dự án, nếu không họ đăng nhập được nhưng không thấy dự án nào.
- **Từ chối**: nhập lý do (có thể bỏ trống). Người đó đăng nhập sẽ thấy "chưa được chấp nhận" và **không tự đăng ký lại bằng email đó**; nếu sau này cần cho vào, dùng **Thêm người dùng** ở mục 2.
- Trước khi duyệt, **đối chiếu họ tên và phòng ban với người thật**: hệ thống chưa xác minh email bằng thư, nên ai biết một email công ty đều có thể gửi yêu cầu mang tên email đó.
- Hai QT bấm cùng lúc thì chỉ một người được tính; người sau thấy thông báo "đã được người khác xử lý".

## 3. Quản lý một người dùng
Bấm **Quản lý** ở dòng người đó.

![Quản lý người dùng](anh/nguoi-dung-quan-ly.jpg)

### Thông tin và phòng ban
Sửa họ tên, tick hoặc bỏ tick phòng ban, bấm **Lưu thông tin**. Phòng ban quyết định người đó thấy phần "code" nào của dự án (phòng VT thấy code vật tư của phòng mình, phòng CCM thấy tất cả).

Nếu có người khác vừa sửa cùng người dùng này, bạn nhận "Người khác vừa sửa dòng này, hãy tải lại" và không có gì bị ghi đè.

### Vai trò
Vai trò gán **theo từng dự án** (trừ quản trị hệ thống).

| Vai trò | Làm gì (tóm tắt) |
|---|---|
| Quản trị hệ thống | Quản lý người dùng, phòng ban, vai trò. Toàn hệ thống, không gán theo dự án |
| Phòng dự thầu | Lập hồ sơ bàn giao dự án (B0) |
| QS dự án | Lập ngân sách và kế hoạch, chốt kỳ |
| Chỉ huy trưởng | Lập và điều chỉnh kế hoạch chi tiết, nhập thực tế |
| PM/SM | Nhận bàn giao, duyệt kế hoạch, đóng NCR, xem nhật ký dự án mình |
| Trưởng phòng, Nhân viên phòng ban | Làm việc trên các "code" của phòng mình |
| Kế toán, Mua hàng | Nhập chi phí thực tế |
| Công trường | Nhập sản lượng, kho, chấm công |
| Tổng Giám đốc | Duyệt cuối ngân sách, xem tổng quan |

Cách gán: chọn **vai trò** (ô bắt đầu trống để tránh bấm nhầm), chọn **dự án**, bấm **Gán vai trò**.

![Chọn vai trò](anh/nguoi-dung-chon-vai-tro.jpg)

- Gán **Quản trị hệ thống** phải qua một hộp xác nhận, vì đó là quyền cao nhất.
- **Gỡ** một vai trò: bấm **Gỡ** rồi xác nhận. Người đó mất quyền **ngay ở thao tác kế tiếp**, kể cả đang đăng nhập; bạn có thể gán lại sau.
- Một người có thể có nhiều vai trò, ở nhiều dự án. Gán trùng cùng vai trò cùng dự án bị từ chối.
- **PM/SM của dự án** gán được ở **hai nơi**: ở trang này (gán vai trò PM/SM cho một dự án), hoặc khi **tạo dự án / sửa thông tin dự án** (chọn "PM/SM phụ trách"; hệ thống tự gán luôn vai trò PM/SM ở dự án đó). Đổi "PM/SM phụ trách" sang người khác **không tự gỡ** vai trò của PM/SM cũ (có thể người đó vẫn cần quyền duyệt). Muốn gỡ, vào trang này bấm **Gỡ**.
- **Thư viện mẫu** (hướng dẫn 14): ai có ít nhất một vai trò, hoặc thuộc phòng CCM, đều xem và tải file về được. Quyền **ghi** (tạo thư mục, tải file lên, xoá) chỉ có **QT**, người có vai trò **DT ở ít nhất một dự án**, và **mọi người thuộc phòng CCM** (phòng ban, không cần vai trò). Muốn cho ai đó tải mẫu lên: đưa vào phòng CCM hoặc gán vai trò DT.
- Vai trò DT (dự thầu), KT (kế toán), MH (mua hàng) thấy **toàn bộ cây mã chi phí** của dự án (chỉ tên mã). CT, trưởng phòng và nhân viên phòng ban chỉ thấy code của **phòng mình**; người thuộc phòng CCM thấy tất cả.

> Danh sách dự án để gán sẽ có khi spec 002 (tạo dự án) hoàn thành. Hiện dự án chỉ được tạo trực tiếp trong cơ sở dữ liệu khi thử nghiệm.

### Tài khoản
- **Đặt lại mật khẩu**: dùng khi người dùng quên mật khẩu hoặc bị khoá. Mật khẩu cũ hết hiệu lực, **mọi phiên đang mở của người đó bị đăng xuất**, hệ thống cấp mật khẩu tạm mới (hiện một lần) và họ phải đổi lại.
- **Vô hiệu hoá**: người đó không đăng nhập được nữa và phiên đang mở bị đăng xuất ngay. Dữ liệu và lịch sử giữ nguyên, tên vẫn hiện đúng ở các bản ghi cũ. **Kích hoạt lại** bất cứ lúc nào.
- Không vô hiệu hoá được **QT hoạt động cuối cùng**: hệ thống báo "Hãy tạo hoặc gán vai trò quản trị cho một người khác trước".

## 4. Phòng ban
QUẢN TRỊ → **Phòng ban**. Có sẵn 8 phòng: VT, CCM, HSSE, Thiết bị, Biện pháp, HCNS, Dự thầu, Kế toán.
- **Thêm phòng ban**: mã 2 đến 30 chữ hoa, số hoặc dấu gạch dưới (ví dụ `ATLD`), cùng tên.
- **Sửa**: đổi tên, hoặc bỏ tick "Đang dùng" để **ngừng dùng** (không chọn được cho người dùng mới, dữ liệu cũ giữ nguyên).
- Mã phòng **CCM** được hệ thống coi là phòng tổng hợp (thấy mọi code của dự án). Đừng đổi mã này.

## 5. Nhật ký hoạt động
QUẢN TRỊ → **Nhật ký hoạt động**. QT thấy toàn hệ thống; **PM/SM** thấy nhật ký của dự án mình làm PM/SM.

![Nhật ký hoạt động](anh/nhat-ky.jpg)

Lọc theo mô tả, nhóm hành động, dự án, khoảng ngày (gõ `dd/mm/yyyy` hoặc chọn trên lịch).

![Chọn ngày trên lịch](anh/nhat-ky-lich-chon-ngay.jpg)

Bấm **Xem thay đổi** để thấy giá trị **trước** và **sau** của một thay đổi. Dòng nào đổi được tô nền vàng. Mật khẩu và mã phiên không bao giờ nằm trong nhật ký.

![Xem thay đổi](anh/nhat-ky-xem-thay-doi.jpg)

Nhật ký **chỉ thêm, không sửa, không xoá** (kể cả sửa tay trong cơ sở dữ liệu cũng bị chặn). Hệ thống cũng ghi cả đăng nhập sai và đăng nhập bị chặn vì đang khoá, để bạn phát hiện việc dò mật khẩu.

## 6. Thùng rác
Giống hướng dẫn 1 mục 5, nhưng QT khôi phục được **mọi** mục ở mọi dự án và xem được thùng rác không cần chọn dự án.

## 7. Việc thường gặp
| Tình huống | Cách làm |
|---|---|
| Nhân viên nghỉ việc | Vô hiệu hoá tài khoản. Không xoá |
| Nhân viên chuyển dự án | Gỡ vai trò dự án cũ, gán vai trò dự án mới |
| Nhân viên chuyển phòng | Quản lý → bỏ tick phòng cũ, tick phòng mới |
| Quên mật khẩu | Đặt lại mật khẩu, gửi mật khẩu tạm mới |
| Người mới đăng ký nhưng không thấy dự án sau khi duyệt | Duyệt chỉ tạo tài khoản; gán vai trò và dự án ở trang Người dùng |
| Không muốn cho tự đăng ký | Đặt `CCM_SELF_REGISTER=0` (hướng dẫn 3), khởi động lại |
| Nghi có người dò mật khẩu | Xem Nhật ký, lọc nhóm "Đăng nhập, đăng xuất", tìm nhiều dòng "Đăng nhập thất bại" cùng email |
| Ai đã sửa cái này? | Nhật ký, gõ tên hoặc email vào ô tìm, xem "Xem thay đổi" |
