# 002 – Dự án và cây mã chi phí

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026; bổ sung A1–A6 từ plan được duyệt cùng ngày** · Phụ thuộc: 001
- Mục tiêu: có "dự án" và một **cây mã chi phí 4 cấp** thống nhất cho cả công ty, để ngân sách, kế hoạch, thực tế và báo cáo cùng nói chung một ngôn ngữ mã. Team ghi rõ hiện đang dùng mã khác với mẫu ngân sách và cần "đồng bộ hoá mã": spec này giải quyết bằng bảng ánh xạ mã.

## 1. Phạm vi
**Trong:** tạo và sửa dự án, danh mục mã chuẩn của công ty, bản sao mã cho từng dự án, gắn mã với phòng phụ trách, ánh xạ mã nguồn khác sang mã chuẩn, nhập cây mã từ Excel.

**Ngoài:** đóng dự án (B7), nhiều hợp đồng một dự án.

## 2. Dự án
| Trường | Quy tắc |
|---|---|
| Mã dự án | Duy nhất không phân biệt hoa thường, 2–20 ký tự, tự đổi sang chữ hoa, chỉ nhận chữ cái không dấu, chữ số, `-`, `_`, `.`; không đổi sau khi tạo (Q12) |
| Tên, địa điểm, chủ đầu tư | Văn bản, tên bắt buộc |
| Ngày khởi công, ngày hoàn thành dự kiến | Ngày hoàn thành không trước ngày khởi công |
| PM/SM | Một người dùng có vai trò PM/SM; bắt buộc để chuyển bước |
| Ngày bắt đầu kỳ 1 | Phải là thứ Hai (R6) |
| Ngưỡng ⑤ | Phần trăm 0,00 đến 100,00 (hai chữ số thập phân), mặc định 5,00, chỉnh được (Q9) |
| Ngưỡng ⑥ | Phần trăm 0,00 đến 100,00 (hai chữ số thập phân), mặc định 5,00, chỉnh được (Q9) |
| Hạn giải trình NCR | Số ngày, mặc định 7 |
| Trạng thái | Do hệ thống chuyển theo 000 mục 8; không sửa tay |
| Ảnh đại diện (03/12/2026) | Tuỳ chọn. PNG hoặc JPG thật (kiểm theo nội dung), tối đa 5 MB và 8000 điểm ảnh mỗi cạnh; đặt khi tạo dự án hoặc ở Thông tin dự án; QT và PM/SM đặt, thay, bỏ; mọi người thấy được dự án thì xem được. Làm nền slide của dự án ở Trang chủ |

- QT tạo dự án (000 mục 7). Tạo xong dự án ở trạng thái `BAN_GIAO`.
- QT và PM/SM sửa được thông tin. Đổi ngưỡng ⑤/⑥ chỉ có hiệu lực từ kỳ chưa chốt trở đi; báo cáo kỳ đã chốt giữ nguyên ngưỡng lúc chốt (007).
- Đổi ngày bắt đầu kỳ 1 chỉ khi chưa có kỳ nào được chốt.

## 3. Danh mục mã chuẩn của công ty
- Cây có tối đa 4 cấp: cấp 1 (10–80), cấp 2 (mã con trong 10–70), cấp 3 (danh mục công việc con), cấp 4 (vật tư, thiết bị thuộc 10–60).
- Mỗi nút: mã, tên, cấp, nút cha, đơn vị tính (tuỳ chọn, cho cấp 3–4), ngừng dùng (có/không), **phòng phụ trách mặc định** (tuỳ chọn, nhiều phòng; được sao sang dự án khi tạo, xem mục 4).
- Mã duy nhất trong cùng cây, ≤ 30 ký tự, không có dấu cách đầu cuối. Định dạng chi tiết của cấp 2–4 chờ file mẫu (Q3). Cấp 1 chỉ nhận mã số trong dải 10–80 và có thể thêm mã ngoài dải nếu QT cho phép.
- **Chỉ QT và TP/NV của P.CCM** quản lý danh mục chuẩn (QS không sửa được danh mục chuẩn, chỉ sửa cây mã của dự án mình). Ý nghĩa của mã là dữ liệu sửa được (000 mục 5).
- Chưa có file mẫu thì phần mềm khởi tạo sẵn 8 nút cấp 1 theo bảng ở 000 mục 5 (tên theo tài liệu, code 80 đặt tên "(Chưa đặt tên)" và không có phòng), kèm phòng mặc định theo bảng ở 000 mục 5 (code 60 giao P.CCM theo mặc định Q1), phần còn lại nhập sau.

## 4. Mã của từng dự án
- Khi tạo dự án, hệ thống **sao chép** nhánh được chọn của danh mục chuẩn vào dự án (mặc định chọn tất cả). Phòng phụ trách mặc định của nút chuẩn được sao thành phòng khai riêng của nút dự án. Sửa danh mục chuẩn sau đó **không** thay đổi dự án đã tạo. Lý do: dự án cũ không bị đổi số bất ngờ.
- Dự án thêm được nút riêng ở cấp 2–4; không xoá được nút khi đã có dữ liệu dùng nó, chỉ ngừng dùng.
- Mỗi nút của dự án có thể gắn với một hoặc nhiều phòng (bảng code ↔ phòng); nút con kế thừa phòng của nút cha nếu không khai riêng. P.CCM mặc định thấy mọi nút. Bảng này quyết định ai thấy và sửa code nào (001 mục 3).
- Sau khi mã đã được dùng trong Rev đã duyệt hoặc dòng thực tế: **không đổi mã, không đổi nút cha, không xoá**; chỉ đổi tên, ngừng dùng hoặc đổi phòng, có nhật ký. Lý do: giữ số liệu cũ đúng mã.
- Tổng ở nút cha luôn là tổng các nút con, tính khi hiển thị, không lưu thêm một bản số riêng có thể lệch (TC-G6).

## 5. Ánh xạ mã ("đồng bộ hoá mã")
- Nguồn dữ liệu khác (Bravo, file công trường, mã cũ) dùng mã khác mã chuẩn. Mỗi dự án có bảng ánh xạ: (nguồn, mã nguồn) → nút mã của dự án.
- QT, QS, TP/NV của P.CCM sửa bảng (cây mã dự án và ánh xạ). Nguồn lấy từ danh sách: Bravo, Excel công trường, mã cũ của công ty, nguồn khác. Một mã nguồn chỉ ánh xạ tới một nút; nhiều mã nguồn có thể về cùng một nút.
- Khi nhập Excel (003, 004, 006) gặp mã không có trong cây và không có trong ánh xạ: dòng bị báo lỗi kèm gợi ý "Thêm vào ánh xạ" bấm được ngay trên màn hình kiểm tra.
- Nhập bảng ánh xạ từ Excel có màn hình xem trước (mục 6).

## 6. Nhập cây mã và ánh xạ từ Excel
Cột chi tiết **chờ file mẫu (Q4)**. Cột **tạm** để chạy được: cây mã gồm `Mã`, `Tên`, `Mã cha`, `Đơn vị tính`, `Phòng`; ánh xạ gồm `Nguồn`, `Mã nguồn`, `Mã chi phí của dự án`. Máy chủ tự sinh tệp mẫu để người dùng tải về. Có file mẫu thì đổi cột, quy trình không đổi. Quy trình cố định:
1. Chọn tệp (xlsx, ≤ 10 MB) → hệ thống đọc, **chưa ghi gì**.
2. Màn hình xem trước: số dòng đọc được, danh sách lỗi theo dòng (tiếng Việt, nêu cách sửa).
3. Lỗi bắt buộc kiểm: mã trùng, nút cha không tồn tại, độ sâu quá 4 cấp, mã cấp 1 ngoài dải, mã để trống, đơn vị tính lạ.
4. Chỉ cho xác nhận khi không còn lỗi. Xác nhận = ghi tất cả hoặc không ghi gì.
5. Lưu một bản ghi lô nhập (tên tệp, mã băm, người, lúc nào, số dòng) trong nhật ký.

## 7. Tiêu chí chấp nhận
- **TC1** Tạo dự án thiếu tên, mã trùng hoặc ngày bắt đầu kỳ 1 không phải thứ Hai bị từ chối, thông báo nêu rõ trường sai.
- **TC2** Dự án mới có trạng thái `BAN_GIAO` và đã có bản sao cây mã chuẩn; người không phải QT không tạo được dự án.
- **TC3** Sửa danh mục chuẩn sau khi tạo dự án không làm đổi cây mã của dự án đã tạo.
- **TC4** Cây mã chấp nhận tối đa 4 cấp; thêm nút cấp 5 bị từ chối. Mã trùng trong cùng dự án bị từ chối.
- **TC5** Nút đã có dòng ngân sách hoặc thực tế dùng: không đổi mã, không đổi nút cha, không xoá; đổi tên và ngừng dùng được và có nhật ký.
- **TC6** Nút ngừng dùng không xuất hiện ở ô chọn mã khi nhập dữ liệu mới, nhưng vẫn hiện ở báo cáo cũ.
- **TC7** Gắn code 30 với P.VT: người của P.VT thấy code 30 và nút con; không thấy code 40; người của P.CCM thấy tất cả (kế thừa TC-G3).
- **TC8** Ánh xạ: mã nguồn "A12" gắn tới nút X; nhập dòng có mã "A12" được ghi vào nút X; mã nguồn chưa ánh xạ bị báo lỗi kèm nút "Thêm vào ánh xạ".
- **TC9** Một mã nguồn không thể ánh xạ tới hai nút; hai mã nguồn có thể cùng về một nút.
- **TC10** Nhập cây mã từ Excel có lỗi: không ghi gì, báo lỗi đủ theo dòng; sửa hết lỗi mới ghi được và ghi đủ tất cả.
- **TC11** Tổng của nút cha bằng tổng các nút con trên báo cáo dùng cây này (kế thừa TC-G6).
- **TC12** Đổi ngưỡng ⑤ không làm đổi mức cảnh báo của kỳ đã chốt (kiểm ở 007).
- **TC13** Tệp tải lên sai loại (không phải .xlsx), quá 10 MB, giải nén quá 100 MB hoặc quá 5.000 dòng bị từ chối trước khi đọc kỹ, thông báo nêu cách sửa; không để lại tệp tạm.
- **TC14** Đặt PM/SM: người phải đang hoạt động; vai trò PM/SM ở dự án được gán cùng lúc; đổi PM/SM không gỡ PM/SM cũ; chỉ QT đặt được.
- **TC15** Ngừng dùng một nút thì cả nhánh dưới nó không còn "đang dùng"; bật lại thì trở lại.
- **TC16** Chuyển nút sang cha khác: chặn vòng lặp, chặn vượt 4 cấp, chặn chuyển vào nhánh của chính nó.
- **TC17** Nút xoá vào thùng rác khôi phục đúng chỗ, đúng quyền; mã của nút trong thùng rác vẫn được giữ chỗ.
- **TC18** Danh mục chuẩn chỉ QT và TP/NV của P.CCM sửa được; QS, PM/SM, người phòng khác nhận 403.

- **TC-C1..C5 (ảnh đại diện, 03/12/2026, lão đại yêu cầu)** — C1: QT và PM/SM đặt được ảnh PNG, JPG; `GET /projects/{id}` và bảng tổng `/dashboard/portfolio` có `cover_url`; tải về đúng byte, kiểu ảnh, `nosniff`. C2: vai chỉ xem không đặt hoặc bỏ được (403) nhưng xem được ảnh; người không thấy dự án nhận 404; chưa đăng nhập bị chặn. C3: chỉ nhận PNG, JPG thật: tệp đổi đuôi, tệp khác loại (PDF, SVG), quá 5 MB, quá 8000 điểm ảnh, tiêu đề hỏng đều bị từ chối bằng lỗi tiếng Việt nêu cách sửa. C4: thay ảnh đổi đường dẫn (`?v=`), ảnh cũ không bị xoá khỏi đĩa. C5: bỏ ảnh thì hết `cover_url` và xem trả 404; nhật ký ghi `project.cover_set`, `project.cover_remove` (chỉ ghi mã băm và dung lượng, không ghi nội dung ảnh). Test: `tests/test_023_project_cover.py`; migration `0023`.

## 8. Hướng dẫn cần viết
Quản trị: tạo dự án, quản lý danh mục mã chuẩn, gắn phòng. QS/CCM: ánh xạ mã, nhập cây mã từ Excel, bảng cột mẫu. Kỹ thuật: cách thêm cấp mã.

## 9. Câu hỏi còn mở riêng của tính năng
Q1 (code 80, code 60), Q3 (định dạng mã), Q4 (file mẫu), Q9 (ngưỡng ⑥), Q12 (mã dự án), **Q17 (DT, KT, MH thấy toàn bộ cây mã, đã duyệt theo đề nghị), Q18 (nguồn ánh xạ và đơn vị tính dùng đề xuất ở plan mục 16)** ở 000 mục 14.
