# Hướng dẫn 5: Dự án, mã chi phí và ánh xạ mã

Dành cho **quản trị viên, PM/SM, QS và P.CCM** (tạo dự án, quản lý mã), và cho **mọi người dùng** muốn xem dự án và mã chi phí của mình.
Cập nhật: 26/11/2026 · Phiên bản phần mềm: spec 002. Ảnh minh hoạ dùng **dữ liệu thử**, không phải dữ liệu thật.
Muốn nhập nhiều dòng một lúc từ Excel: xem Hướng dẫn 6.

## 1. Ai làm được gì
| Việc | Ai làm được |
|---|---|
| Xem danh sách dự án, thông tin dự án | Người có vai trò ở dự án đó (quản trị viên thấy tất cả) |
| Tạo dự án, đặt PM/SM | Quản trị viên (QT) |
| Sửa thông tin, ngưỡng, kỳ, hạn NCR của dự án | QT và PM/SM của dự án đó |
| Sửa cây mã chi phí và ánh xạ mã của dự án | QT, QS, trưởng phòng và nhân viên **P.CCM** |
| Sửa **danh mục mã chuẩn** của công ty | QT, trưởng phòng và nhân viên **P.CCM** (QS không sửa được danh mục chuẩn) |
| Xem cây mã của dự án | Mọi người có vai trò ở dự án. Chi tiết ở mục 3 |

Nút nào bạn không có quyền dùng thì không hiện. Máy chủ vẫn kiểm lại quyền ở mọi thao tác.

## 2. Dự án
### 2.1. Xem và chọn dự án
Menu **DỰ ÁN** hiện danh sách dự án bạn được thấy: mã, tên, địa điểm, PM/SM và bước hiện tại. Bấm **Mở dự án** để chọn dự án làm việc (dự án đang chọn hiện ở thanh phía trên mọi trang).

![Danh sách dự án](anh/du-an-danh-sach.jpg)

Dự án chưa có PM/SM hiện nhãn vàng **Chưa có PM/SM**. Quản trị viên còn thấy việc này ở **Việc chờ tôi**.

### 2.2. Tạo dự án (quản trị viên)
Bấm **Tạo dự án**. Hộp thoại có ba mục (cuộn xuống để xem hết):

![Hộp thoại tạo dự án](anh/du-an-tao.jpg)

| Ô | Quy tắc |
|---|---|
| Mã dự án | 2 đến 20 ký tự: chữ không dấu, số, gạch ngang, gạch dưới hoặc dấu chấm. Tự đổi sang chữ hoa. Không phân biệt hoa thường (HN-01 và hn-01 là một). **Không đổi được sau khi tạo** |
| Tên dự án | Bắt buộc |
| Địa điểm, chủ đầu tư | Tuỳ chọn |
| Ảnh đại diện (từ 03/12/2026) | Tuỳ chọn. Bấm **Chọn ảnh**, chọn tệp PNG hoặc JPG (tối đa 5 MB; ảnh ngang tỷ lệ 2:1 như 1600 × 800 đẹp nhất), xem trước ngay trong hộp thoại; bấm **Bỏ ảnh** để chọn lại. Ảnh được tải lên ngay sau khi dự án tạo xong; nếu ảnh lỗi thì dự án vẫn được tạo và hệ thống báo để lão đại tải lại ở trang Thông tin dự án. Đổi hoặc bỏ ảnh sau này ở mục **Ảnh đại diện** của trang Thông tin dự án (QT và PM/SM của dự án; có hiệu lực ngay, không cần bấm Lưu). Ảnh làm nền slide của dự án ở Trang chủ. Ảnh mẫu để thử nằm ở `docs/mau/anh-du-an/` |
| Ngày khởi công, ngày hoàn thành dự kiến | Ngày hoàn thành không được trước ngày khởi công |
| PM/SM phụ trách | Gõ tên hoặc email để tìm, rồi chọn. Có thể bỏ trống lúc tạo nhưng phải đặt trước khi bàn giao |
| Ngày bắt đầu kỳ 1 | Phải là **thứ Hai** (kỳ gồm hai tuần). Chọn sai thì hộp thoại cảnh báo ngay |
| Ngưỡng ⑤ và ⑥ | Hộp tạo dự án không hỏi (từ 03/12/2026); dự án mới nhận mặc định 5 %. ⑤ là ngưỡng đổi ngân sách, ⑥ là ngưỡng điều chỉnh kế hoạch chi tiết. Muốn đổi thì sửa ở Thông tin dự án (phần trăm từ 0 đến 100, tối đa hai chữ số thập phân) |
| Hạn giải trình NCR | Từ 1 đến 90 ngày, mặc định 7 |

Dự án mới luôn ở bước **Bàn giao**. Bước chỉ do hệ thống chuyển theo quy trình, không sửa tay được.
Hệ thống tự **sao chép** mọi nhánh đang dùng của danh mục chuẩn vào dự án (từ 03/12/2026 hộp tạo dự án không còn ô chọn nhánh; nhánh không cần thì ngừng dùng ở cây mã của dự án). Sau đó sửa danh mục chuẩn **không làm đổi** mã của dự án đã tạo (để số liệu cũ không bị đổi bất ngờ).

### 2.3. Sửa thông tin dự án
Menu **DỰ ÁN ĐANG CHỌN → Thông tin dự án**. QT và PM/SM của dự án sửa được tên, địa điểm, ngày, ngưỡng, hạn NCR. Mã dự án chỉ đọc.

![Thông tin dự án](anh/du-an-thong-tin.jpg)

- **Đặt hoặc đổi PM/SM:** chỉ QT (nút **Đặt PM/SM**). Người được chọn được gán luôn vai trò PM/SM ở dự án. **Đổi sang người khác không tự gỡ vai trò của PM/SM cũ**; muốn gỡ, vào Quản trị → Người dùng.
- **Người khác vừa sửa:** nếu hai người cùng sửa, người lưu sau nhận thông báo, trang tải lại bản mới để bạn kiểm tra rồi lưu lại.
- **Ngày bắt đầu kỳ 1** sẽ bị khoá khi dự án đã có kỳ chốt (từ các tính năng sau).

## 3. Cây mã chi phí
Menu **DỰ ÁN ĐANG CHỌN → Mã chi phí**. Cây có tối đa **4 cấp**: cấp 1 là các code 10 đến 80; cấp 2 là mã con trong code 10 đến 70; cấp 3 là danh mục công việc; cấp 4 là vật tư, thiết bị trong code 10 đến 60.

![Cây mã chi phí](anh/ma-chi-phi-cay.jpg)

### 3.1. Đọc cây
- Bấm mũi tên (hoặc bấm vào hàng) để mở, thu nhánh. Bấm mã để xem chi tiết ở bên phải (ở điện thoại, chi tiết nằm **dưới** cây).
- **Ô tìm kiếm** tìm theo mã hoặc tên, không cần gõ dấu ("vat tu" tìm ra "Vật tư"); các nhánh chứa kết quả tự mở.
- Tích **Hiện cả mã đã ngừng dùng** để xem hay ẩn các mã ngừng dùng.
- Nhãn **Ngừng dùng**, **Riêng dự án** (mã do dự án tự thêm) đều có chữ, không chỉ màu.

**Bạn thấy những mã nào?**
| Vai trò | Thấy |
|---|---|
| QT, QS, PM/SM, chỉ huy trưởng, Tổng GĐ, dự thầu, kế toán, mua hàng, người thuộc P.CCM | Toàn bộ cây (chỉ thấy tên mã; số liệu thì theo quyền riêng) |
| Công trường, trưởng phòng và nhân viên các phòng khác | Chỉ code gắn với **phòng của mình**, cùng các nhánh cha **chỉ để biết mã đó nằm ở đâu** (chữ nghiêng, ghi "Chỉ để hiện đường dẫn", không bấm xem chi tiết được) |

Ví dụ: trưởng phòng Vật tư thấy code 30 và các mã con của nó, không thấy code 40.

### 3.2. Bàn phím
Tab vào cây rồi dùng: **↑ ↓** đi lên xuống, **→** mở nhánh (hoặc xuống mã con), **←** thu nhánh (hoặc lên mã cha), **Home / End** về đầu và cuối, **Enter** hoặc **Space** chọn.

### 3.3. Thêm, sửa mã (QT, QS, P.CCM)
Chọn một mã, các nút hiện ở dưới phần chi tiết:

![Thêm mã con](anh/ma-chi-phi-them.jpg)

| Nút | Làm gì |
|---|---|
| **Thêm mã con** | Thêm mã vào dưới mã đang chọn. Mã tối đa 30 ký tự, không phân biệt hoa thường, không trùng trong dự án. Đơn vị tính chỉ cho cấp 3 và 4 |
| **Sửa mã** | Đổi mã, tên, đơn vị tính |
| **Chuyển nhánh** | Đưa mã (cùng các mã con) sang nút cha khác. Không chuyển vào chính nhánh của nó, không vượt 4 cấp |
| **Đổi phòng** | Tích các phòng phụ trách. Để trống thì kế thừa từ mã cha |
| **Ngừng dùng / Bật lại** | Ngừng dùng một mã là ngừng **cả nhánh dưới nó**: không hiện ở ô chọn mã khi nhập dữ liệu mới, báo cáo cũ vẫn giữ nguyên |
| **Xoá vào thùng rác** | Chuyển vào thùng rác, khôi phục được. Mã vẫn được giữ chỗ nên chưa dùng lại cho mã khác. Mã còn mã con thì phải xử lý mã con trước |

![Sau khi thêm](anh/ma-chi-phi-sau-khi-them.jpg)

**Dự án không thêm được mã cấp 1**: cấp 1 lấy từ danh mục chuẩn.
**Mã đã có số liệu** (đã dùng trong ngân sách, kế hoạch hay chi phí thực tế ở các tính năng sau) thì **không đổi mã, không chuyển nhánh, không xoá**; vẫn đổi được tên, phòng và ngừng dùng. Phần chi tiết ghi rõ khi mã bị khoá.

![Cây mã ở điện thoại](anh/dien-thoai-ma-chi-phi.jpg)

## 4. Ánh xạ mã
Mỗi nguồn dữ liệu khác (Bravo, Excel công trường, mã cũ của công ty, nguồn khác) có thể dùng mã khác mã chuẩn. **Ánh xạ** là bảng quy mã của nguồn về mã chi phí của dự án. Menu **DỰ ÁN ĐANG CHỌN → Ánh xạ mã**.

![Ánh xạ mã](anh/anh-xa-ma.jpg)

- **Thêm ánh xạ:** chọn nguồn, nhập mã nguồn, chọn mã chi phí của dự án.
- **Một mã nguồn chỉ về một mã chi phí** (không phân biệt hoa thường). Nhiều mã nguồn cùng về một mã chi phí thì được. Thêm trùng thì hệ thống nói mã đó đang trỏ tới mã nào.
- **Gỡ** ánh xạ rồi thêm lại cùng mã nguồn được.
- Chỉ nhận mã chi phí đang dùng thật (không nằm trong nhánh ngừng dùng).
- Người chỉ thấy một phần cây mã thì chỉ thấy các ánh xạ trỏ vào phần đó.
- Khi nhập dữ liệu mà gặp mã chưa có trong cây và chưa ánh xạ, hệ thống báo lỗi và gợi ý **Thêm vào ánh xạ** (các tính năng nhập dữ liệu sau này dùng chức năng này).

## 5. Danh mục mã chuẩn (QT và P.CCM)
**Từ 03/12/2026 mục này đã bị gỡ khỏi menu** (lão đại thay bằng Danh mục đối tượng và Danh mục công việc, xem hướng dẫn 15); trang `/quan-tri/danh-muc-ma` không còn. Máy chủ (API `/api/cost-code-catalog`) và dữ liệu cây chuẩn vẫn giữ nên tạo dự án mới vẫn sao được cây mã; phần dưới là mô tả cũ.
Menu cũ **QUẢN TRỊ → Danh mục mã chuẩn** (chỉ hiện với người có quyền). Cách dùng giống cây mã của dự án, thêm nút **Thêm mã cấp 1** và **chú thích**: sửa ở đây không đổi dự án đã tạo.

![Danh mục mã chuẩn](anh/danh-muc-chuan.jpg)

- Mã cấp 1 là số từ **10 đến 80**. Chỉ quản trị viên được tích **Cho phép mã ngoài dải 10–80**.
- Mỗi mã chuẩn có **phòng phụ trách mặc định**; khi tạo dự án, phòng này được sao thành phòng của mã trong dự án.
- Danh mục có sẵn 8 code cấp 1 theo tài liệu của team. **Code 80 chưa có tên** và code 60 tạm giao P.CCM, vì tài liệu chưa nêu; sửa ngay trong trang này khi đã rõ.
- Mã xoá vào thùng rác thì người sửa danh mục chuẩn xem và khôi phục ở **Thùng rác**.

## 6. Việc thường gặp
| Tình huống | Cách làm |
|---|---|
| Dự án có mã chi phí riêng không có trong chuẩn | Ở cây mã của dự án, **Thêm mã con** vào nhánh phù hợp |
| Một mã không dùng nữa | **Ngừng dùng** (giữ nguyên báo cáo cũ), đừng xoá |
| Thêm nhầm mã | **Xoá vào thùng rác** nếu chưa có số liệu; có số liệu rồi thì chỉ ngừng dùng |
| Bravo xuất mã "A12" mà cây không có | Thêm ánh xạ Bravo A12 → mã chi phí đúng |
| Muốn thêm hàng trăm mã | Nhập từ Excel (Hướng dẫn 6) |
| Quên đặt PM/SM khi tạo dự án | Thông tin dự án → **Đặt PM/SM** |
| Báo "Mã đã có (có thể đang nằm trong thùng rác)" | Mã nút bị xoá vẫn giữ chỗ. Khôi phục nút cũ ở Thùng rác hoặc dùng mã khác |
| Không khôi phục được mã con | Khôi phục mã cha trước |

## 7. Chưa có
Đồng bộ lại mã của dự án đã tạo theo danh mục chuẩn mới (cố ý chưa làm để dự án không bị đổi bất ngờ); thêm nguồn ánh xạ hay đơn vị tính ngay trên giao diện (hiện nhờ lập trình viên thêm một dòng cấu hình, xem Hướng dẫn 4); số tiền trên cây mã (từ các tính năng ngân sách trở đi).
