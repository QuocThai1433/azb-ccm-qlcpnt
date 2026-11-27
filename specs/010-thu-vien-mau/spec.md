# 010 – Thư viện mẫu: thư mục và file mẫu theo từng bước

- Ngày lập: 27/11/2026 · Trạng thái: **đã duyệt (spec, plan, tasks) và làm xong 27/11/2026, chờ gộp `main`**; đối chiếu ở `nghiem-thu.md` · Phụ thuộc: 001 (đăng nhập, quyền, nhật ký, thùng rác), 000 R10 (tệp)
- Lý do: chị ở Phòng dự thầu nhắn (Zalo, 27/11/2026) nhờ tạo thư mục theo từng bước để chị bỏ file mẫu vào (bước HĐ CĐT bàn giao: BOQ chủ đầu tư, điều kiện thanh toán, hợp đồng + BOQ). Lão đại chốt: làm **ngay trên giao diện phần mềm**, người dùng tự dùng, không qua ổ chung.
- Khác với tệp đính kèm của B0 (003): đó là hồ sơ thật của **một dự án**; thư viện mẫu là file mẫu **dùng chung cả hệ thống**, để biết "mẫu nào dùng dựng phần nào của bước nào".

## 1. Phạm vi
**Trong:** một cây thư mục dùng chung; tạo, đổi tên, xoá thư mục; tải file lên, tải về, xoá file; ghi chú cho từng file; xem lịch sử ai tải gì.

**Ngoài:** thư mục riêng từng dự án (làm sau nếu cần); xem trước nội dung file trong trình duyệt; sửa file trực tuyến; phiên bản file (tải bản mới thì thêm file mới, bản cũ giữ nguyên); thư mục chia sẻ theo người hay theo phòng; tìm kiếm trong nội dung file.

## 2. Cây thư mục
- Hệ thống **tạo sẵn 8 thư mục gốc theo bước**: `B0 Hợp đồng & bàn giao`, `B1 KH tổng thể`, `B2 KH chi tiết`, `B3 Ghi nhận thực tế`, `B4 So sánh, đánh giá`, `B5 Kiểm soát thay đổi ngân sách`, `B6 Điều chỉnh KH chi tiết`, `B7 Đóng dự án & quyết toán`. Tên theo `docs/nghiep-vu.md`.
- 8 thư mục gốc **không đổi tên, không xoá, không di chuyển**. Bên trong, người có quyền ghi tạo thêm thư mục con, đổi tên, xoá. Sâu tối đa **4 cấp** kể cả cấp gốc.
- Tên thư mục: 1–100 ký tự, không chứa `\ / : * ? " < > |` hay `..`; **không trùng tên** trong cùng thư mục cha (không phân biệt hoa thường).
- Không tạo sẵn thư mục con (kể cả trong B0): để người dùng tự đặt tên cho khớp cách làm của phòng.

## 3. File trong thư mục
- Tải lên được nhiều file một lần (kéo thả hoặc nút "Chọn tệp"), mỗi file ghi chú tuỳ chọn tới 500 ký tự.
- Loại file theo **R10** (pdf, xlsx, xls, docx, doc, dwg, png, jpg, tối đa 50 MB, kiểm theo nội dung, lưu ngoài thư mục web, tên ngẫu nhiên, SHA-256) **và thêm `.xlsm`** (BOQ của chủ đầu tư thực tế là `.xlsm`). Chỉ lưu và cho tải về, **máy chủ không bao giờ mở hay chạy macro**. Chỉ thư viện mẫu nhận `.xlsm`; các nơi khác vẫn như R10.
- Trùng mã băm với file đã có ở **bất kỳ** thư mục nào: cảnh báo "Tệp này đã có ở thư mục X" kèm hai nút "Vẫn tải" và "Huỷ".
- Xem danh sách: tên, loại, dung lượng, ghi chú, người tải, ngày giờ. Sắp xếp theo tên hoặc ngày tải. Tải về chỉ qua API có kiểm đăng nhập.
- **Xoá file** = chuyển vào Thùng rác (R7), khôi phục được. **Xoá thư mục** = chuyển thư mục và mọi thứ bên trong vào Thùng rác; hộp xác nhận nêu số file và số thư mục con bị ảnh hưởng. Khôi phục thư mục cha thì khôi phục cả con; khôi phục khi tên đã bị thư mục khác dùng thì báo lỗi nói rõ phải đổi tên.
- Đổi tên file không làm (tải lại nếu cần); chỉ sửa được ghi chú.

## 4. Quyền
| Hành động | Ai |
|---|---|
| Xem cây, xem danh sách, tải file về | Mọi người dùng đã đăng nhập và có ít nhất một vai trò |
| Tạo, đổi tên, xoá thư mục; tải lên, sửa ghi chú, xoá file | **QT**; người có vai trò **DT** (Phòng dự thầu) ở ít nhất một dự án; **người thuộc phòng CCM** (mã phòng `CCM`, `Access.in_ccm`) |
- DT là vai trò gán theo dự án (000 mục 6); vì thư viện là chung cả hệ thống nên chỉ cần có DT ở một dự án nào đó. **Phòng CCM** là phòng ban (không phải vai trò): thuộc phòng CCM là có quyền ghi, không cần gán vai trò. Thêm quyền mới vào `permissions.py` và kiểm cả ba nhóm QT, DT, CCM (QT làm được mọi thứ).
- Người dùng không có quyền ghi **không thấy** các nút ghi (không phải thấy nút rồi báo lỗi); gọi thẳng API bị 403.
- Tài khoản chờ duyệt, hoặc chưa có vai trò và không thuộc phòng CCM: không thấy mục "Thư viện mẫu".

## 5. Giao diện
- Mục **"Thư viện mẫu"** ở nhóm "Chung" của thanh bên trái. Trang chia hai phần: bên trái cây thư mục (có đếm số file), bên phải danh sách file của thư mục đang chọn; trên khổ 375px hai phần xếp dọc, cây thu lại thành ô chọn.
- Một dòng nhắc cố định phía trên ô tải lên: "Chỉ tải file mẫu đã ẩn số liệu thật (giá, tên đối tác, thông tin cá nhân)." (theo tinh thần `docs/mau/`).
- Không dùng hộp thoại gốc, không `style=""` nội tuyến; ô nhập tên, nút chọn file, hộp xác nhận theo `giao-dien.md` và skill `ui-controls`. Chữ nút, lỗi, trạng thái rỗng viết bằng skill `design:ux-copy`; thư mục rỗng ghi rõ "Chưa có file. Kéo file vào đây hoặc bấm Chọn tệp." (chỉ hiện gợi ý tải lên cho người có quyền ghi).
- Lỗi báo tiếng Việt nói rõ cách sửa (loại file không được nhận, quá 50 MB, trùng tên thư mục, không đủ quyền).

## 6. Dữ liệu và nhật ký
- Ghi nhật ký (001): tạo, đổi tên, xoá thư mục; tải lên, xoá file; khôi phục từ thùng rác. Không ghi nội dung file. Tải về không ghi nhật ký (tránh ồn), trừ khi lão đại muốn khác (Q-C).
- Mỗi thư mục và file có số phiên bản (R9): hai người cùng đổi tên một thư mục thì người lưu sau bị báo "Người khác vừa sửa, hãy tải lại".

## 7. Tiêu chí chấp nhận
- **TC1** Khởi tạo CSDL có đủ 8 thư mục gốc B0–B7; chạy migrate lại không tạo trùng.
- **TC2** QT, DT và người thuộc phòng CCM tạo được thư mục con; vai trò khác bị 403 khi ghi nhưng đọc được; người chưa có vai trò và không thuộc CCM không đọc, không ghi được.
- **TC3** Không đổi tên, xoá, di chuyển được 8 thư mục gốc; tên trùng trong cùng thư mục cha, tên có ký tự cấm, hoặc sâu quá 4 cấp bị từ chối.
- **TC4** Tải lên file `.pdf`, `.xlsx`, `.xlsm` hợp lệ thành công, ghi người tải và thời điểm.
- **TC5** File đổi đuôi (`.exe` thành `.pdf`), quá 50 MB, tên chứa ký tự đường dẫn, loại không được nhận đều bị từ chối.
- **TC6** Tải lên file trùng mã băm: có cảnh báo nêu thư mục đang chứa và cho phép huỷ hoặc vẫn tải.
- **TC7** Tải về qua API có kiểm quyền; người chưa đăng nhập bị 401; tệp không nằm trong thư mục web và không đoán được đường dẫn.
- **TC8** Xoá file và xoá thư mục chuyển vào Thùng rác, không xoá cứng; khôi phục thư mục cha khôi phục cả cây con; khôi phục trùng tên báo lỗi rõ.
- **TC9** Tạo, đổi tên, xoá thư mục, tải lên, xoá file đều có dòng nhật ký, không chứa nội dung file.
- **TC10** Người không có quyền ghi không thấy nút tạo, tải lên, xoá trên giao diện.
- **TC11** Trang đạt khổ 375px, không hộp thoại gốc, không `style=""`, hộp xác nhận xoá nêu số file bị ảnh hưởng (`test_no_native_dialogs` vẫn xanh).
- **TC12** Hai người cùng đổi tên một thư mục: người lưu sau bị báo xung đột, không mất dữ liệu.

## 8. Hướng dẫn cần viết
`docs/huong-dan/12-thu-vien-mau.md` (cách tạo thư mục, tải file, khôi phục từ thùng rác; vì sao chỉ tải mẫu đã ẩn số liệu). Cập nhật `01-nguoi-dung` (mục menu mới), `02-quan-tri` (quyền DT/QT), `04-lap-trinh-vien` (bảng và API mới), `docs/nghiep-vu.md` (một dòng về thư viện mẫu), `README.md`, `specs/000` mục 9 R10 (ghi ngoại lệ `.xlsm`).

## 9. Câu hỏi còn mở (đang dùng mặc định)
- Q-A: thêm `.xlsm` có chấp nhận được về bảo mật không (file chứa macro, chỉ lưu và tải về, không chạy)? Mặc định **có**, và dung lượng 50 MB là đủ cho file 214 KB của chị.
- Q-B: file mẫu thật có số liệu nhạy cảm thì ai chịu trách nhiệm ẩn? Mặc định người tải, nhắc bằng dòng cảnh báo; hệ thống không tự quét.
- Q-C: có ghi nhật ký mỗi lần tải về không? Mặc định **không**.
- Q-D: sau này cần thư mục riêng từng dự án (hợp đồng, BOQ thật) không? Mặc định **để spec sau**; tệp B0 hiện có đã phục vụ phần này.
