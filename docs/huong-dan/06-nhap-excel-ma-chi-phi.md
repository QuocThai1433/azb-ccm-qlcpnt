# Hướng dẫn 6: Nhập cây mã và ánh xạ từ Excel

Dành cho **QT, QS và P.CCM** (nhập cho dự án), và **QT, P.CCM** (nhập danh mục mã chuẩn).
Cập nhật: 26/11/2026 · Phiên bản phần mềm: spec 002.

> **Lưu ý quan trọng:** các cột dưới đây là **cột tạm**, vì công ty chưa gửi file mẫu (câu hỏi Q4). Khi có file mẫu thật, cột sẽ đổi cho khớp và hướng dẫn này cập nhật theo. Cách làm (xem trước rồi mới nhập) giữ nguyên.

## 1. Nguyên tắc: xem trước rồi mới nhập
1. **Chọn tệp** → hệ thống đọc và kiểm tra, **chưa ghi gì**.
2. **Xem trước:** hệ thống cho biết đọc được bao nhiêu dòng và liệt kê **mọi lỗi theo dòng** (số dòng, tên cột, lỗi kèm cách sửa).
3. **Nhập:** nút chỉ bấm được khi **không còn lỗi**. Bấm nhập thì ghi **tất cả hoặc không ghi gì**: không có chuyện nhập được một nửa.

Hệ thống ghi vào nhật ký một mục cho cả lô (tên tệp, mã băm của tệp, số dòng, người nhập) và từng mã được tạo ra cũng có nhật ký riêng như thêm tay.

## 2. Chuẩn bị tệp
Bấm **Tải tệp mẫu** ngay trong hộp thoại nhập: máy chủ tạo cho bạn tệp `.xlsx` có sẵn hàng tiêu đề và một trang hướng dẫn. Điền dữ liệu vào **trang đầu tiên**, hàng 1 là tiêu đề cột.

### 2.1. Cây mã (cho dự án hoặc danh mục chuẩn)
| Cột | Bắt buộc | Nội dung |
|---|---|---|
| Mã | Có | Mã nút, tối đa 30 ký tự, không trùng |
| Tên | Có | Tên mã |
| Mã cha | Không | Mã của nút cha, để trống nếu là cấp 1. Cha có thể là mã **có sẵn trong cây** hoặc **một dòng khác trong cùng tệp** (dòng cha đứng trước hay sau dòng con đều được) |
| Đơn vị tính | Không | Chỉ cấp 3 và 4: m, m2, m3, kg, tấn, cái, bộ, ca, giờ, công, tháng, trọn gói |
| Phòng | Không | Mã phòng ban (ví dụ VT, CCM, HSSE), nhiều phòng cách nhau dấu chấm phẩy. Để trống thì kế thừa từ mã cha |

- **Dự án không nhập được cấp 1**: Mã cha để trống sẽ báo lỗi. Mã cha phải là mã có sẵn hoặc có trong tệp.
- **Danh mục chuẩn** nhập được cấp 1 (mã số 10 đến 80; mã ngoài dải chỉ quản trị viên).
- Nhập **thêm** vào cây hiện có: không sửa, không xoá mã nào đã có. Mã đã có thì báo lỗi.

### 2.2. Ánh xạ mã
| Cột | Bắt buộc | Nội dung |
|---|---|---|
| Nguồn | Có | Bravo, Excel công trường, Mã cũ của công ty, hoặc Nguồn khác (cũng nhận BRAVO, CONG_TRUONG, MA_CU, KHAC) |
| Mã nguồn | Có | Mã của nguồn đó, tối đa 50 ký tự |
| Mã chi phí của dự án | Có | Mã phải **có sẵn** trong cây mã của dự án và đang dùng |

### 2.3. Mẹo
- Tên cột không phân biệt hoa thường, dấu, và cột có thể đứng thứ tự khác; chỉ cần đủ cột bắt buộc.
- **Định dạng cột Mã là Chữ (Text)** để Excel không đổi "30.10" thành "30.1". Tệp mẫu đã đặt sẵn.
- Dòng trống được bỏ qua. Ô bắt đầu bằng dấu `=` được lưu như chữ thường, không chạy thành công thức.

## 3. Các lỗi thường gặp và cách sửa
| Thông báo | Nghĩa là | Cách sửa |
|---|---|---|
| Mã '…' đã có trong cây / đang nằm trong thùng rác | Mã trùng với mã đã có (không phân biệt hoa thường) | Dùng mã khác, hoặc bỏ dòng; mã trong thùng rác thì khôi phục hoặc dùng mã khác |
| Mã '…' bị trùng với dòng N trong tệp | Hai dòng cùng mã | Giữ một dòng |
| Mã cha '…' không có trong tệp hay trong cây hiện tại | Sai chính tả mã cha, hoặc cha chưa tồn tại | Sửa mã cha, hoặc thêm dòng cha vào tệp |
| Mã cha '…' tạo thành vòng lặp | A là cha của B và B là cha của A | Sửa lại quan hệ cha con |
| Cây mã chỉ có tối đa 4 cấp | Nhánh sâu quá 4 cấp | Đưa lên nhánh cao hơn |
| Nút cấp 2 chỉ thuộc các code từ 10 đến 70 / cấp 4 chỉ thuộc code 10 đến 60 | Đặt sai chỗ theo quy tắc mã | Chọn cha trong code phù hợp |
| Mã cấp 1 phải là số từ 10 đến 80 | Cấp 1 của danh mục chuẩn sai dải | Dùng số trong dải |
| Dự án không thêm được nút cấp 1 | Để trống Mã cha khi nhập cho dự án | Điền Mã cha |
| Đơn vị tính '…' chưa có trong danh sách / chỉ dùng cho cấp 3 và 4 | Đơn vị lạ hoặc sai cấp | Chọn đơn vị có sẵn, hoặc bỏ trống |
| Phòng '…' không có trong danh sách phòng ban đang dùng | Sai mã phòng | Xem mã phòng ở Quản trị → Phòng ban |
| Nguồn '…' không có trong danh sách | Sai tên nguồn | Dùng một trong bốn nguồn |
| Mã chi phí '…' không có trong cây mã của dự án hoặc đã ngừng dùng | Ánh xạ về mã không tồn tại | Thêm mã vào cây trước, hoặc sửa mã đích |
| Mã nguồn '…' đã được ánh xạ | Mã nguồn đã có ánh xạ | Sửa ánh xạ cũ ở trang Ánh xạ mã, hoặc bỏ dòng |
| Hàng tiêu đề thiếu cột: … | Tệp thiếu cột bắt buộc | Dùng tệp mẫu |

![Xem trước có lỗi](anh/nhap-excel-loi.jpg)

Sửa tệp trong Excel, lưu lại, rồi **chọn lại tệp** để xem trước. Khi hết lỗi, nút **Nhập … dòng** sáng lên.

## 4. Giới hạn của tệp
| Giới hạn | Giá trị | Nếu vượt |
|---|---|---|
| Loại tệp | `.xlsx` hoặc `.xlsm` (macro chỉ bị bỏ qua, không chạy); không nhận `.xls`, `.csv` | "Tệp tải lên không phải tệp Excel .xlsx hoặc .xlsm": mở bằng Excel, Lưu thành `.xlsx` |
| Dung lượng | Tối đa 25 MB | "Tệp lớn quá 25 MB": tách thành nhiều tệp |
| Số dòng dữ liệu | Tối đa 5.000 dòng mỗi tệp | Tách thành nhiều tệp |
| Nội dung bên trong tệp | Tối đa 100 MB khi giải nén | Bỏ ảnh và các trang tính thừa rồi lưu lại |

Hệ thống **không lưu tệp** của bạn lên máy chủ: tệp chỉ được đọc trong lúc xử lý. Nhập hai lần là hai lần chọn tệp; ở bước nhập hệ thống kiểm lại tệp (đúng tệp vừa xem trước, nếu bạn chọn tệp khác thì báo "Tệp đã khác với bản bạn vừa xem trước").

## 5. Khi công ty gửi file mẫu
Lão đại hoặc người quản lý gửi file mẫu (đã ẩn số liệu thật) vào thư mục `docs/mau/`. Lập trình viên đổi bảng cột trong `backend/services/excel_import.py` (hai danh sách `TREE_COLUMNS` và `MAP_COLUMNS`), cập nhật tệp mẫu và hướng dẫn này. Không phải sửa quy trình nhập.

## 6. Tệp có nhiều dự án (03/12/2026)
Riêng tệp **chi phí thực tế** có bản nhập nhiều dự án một tệp: thêm cột **Công trình** (mã hoặc tên dự án) ở đầu mỗi dòng, cột này tạm như các cột khác cho tới khi có file Bravo thật (Q21-2). Cách dùng ở [hướng dẫn 22](22-nhieu-du-an.md).

**04/12/2026:** Rev nháp (B1) và kế hoạch nháp (B2) cũng nhập được nhiều dự án một tệp, cột **Công trình** đứng đầu; chỉ vào bản nháp, xem [hướng dẫn 22](22-nhieu-du-an.md) mục 3b.
