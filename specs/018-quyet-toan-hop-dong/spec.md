# 018 – Quyết toán hợp đồng thầu phụ

Ngày lập: 01/12/2026 · Duyệt gộp theo lệnh "làm 018"; **đã code xong 01/12/2026** · Phụ thuộc: 013, 016, 017 · Nguồn: sổ tay QLTC mục quyết toán (36 trường), `specs/013-.../doi-chieu-so-tay.md` mục I.

## 1. Mục tiêu
Sau khi mọi đợt thanh toán của một hợp đồng thầu phụ đã duyệt, lập **quyết toán hợp đồng**: chốt giá trị thực tế, trừ các đợt đã thanh toán, giữ lại bảo hành (hoặc ghi bảo lãnh), tính ngày hết bảo hành và số tiền phải thanh toán lần cuối. Qua quy trình duyệt loại `QT` của spec 013.

## 2. Quy tắc
1. Mỗi hợp đồng đã duyệt có **tối đa một** hồ sơ quyết toán (xoá vào Thùng rác rồi lập lại được).
2. Chỉ lập khi hợp đồng có **ít nhất một** đợt thanh toán và **mọi đợt đã duyệt xong**.
3. Bill quyết toán **tải từ đợt thanh toán cuối**; dòng tải bị khoá, chỉ sửa **khối lượng quyết toán**; không có chức năng xoá dòng (muốn giảm thì thêm dòng âm). Công thức tự áp như bảng đơn giá.
4. Chỉ sửa hồ sơ **do mình lập** và chưa gửi duyệt (QT làm được mọi hồ sơ); gửi duyệt thì khoá; bị trả về thì sửa lại; đã duyệt thì không sửa, không xoá.
5. Có điều chỉnh khi trình lãnh đạo: sổ tay yêu cầu sửa lại và gửi duyệt lại từ bước đầu: bị trả về, sửa, gửi lại là đủ.
6. Dự án đã đóng (B7) thì không lập hay sửa.

## 3. Các giá trị (đánh số theo sổ tay; không lưu, tính khi đọc)
| STT | Giá trị | Cách tính |
|---|---|---|
| 18 | Giá trị hợp đồng chưa VAT | bảng đơn giá hợp đồng |
| 20 | Giá trị các phụ lục chưa VAT | cộng điều chỉnh các phụ lục **đã duyệt** |
| 21 | Phát sinh tăng giảm chưa VAT | giá trị quyết toán − (18 + 20) |
| 24 | Giá trị quyết toán chưa VAT | tổng thành tiền bill quyết toán |
| 26 | Thuế | thuế của hợp đồng |
| 28 (22) | Giá trị quyết toán gồm VAT | 24 + thuế |
| 23 | Trừ các đợt thanh toán trước | tổng giá trị thanh toán đến kỳ cuối đã duyệt (`payment.last_approved_total`, gồm tạm ứng chưa hoàn) |
| 25 | Giữ lại bảo hành | % bảo hành của hợp đồng × 28; **bằng 0 khi có bảo lãnh** |
| 27, 29 | Bảo lãnh bảo hành, giá trị bảo lãnh | tick; giá trị = % của phương thức thanh toán đánh dấu bảo lãnh (không có thì % bảo hành) × 28 |
| 30 | Ngày bắt đầu bảo hành | **nhập** (ngày nghiệm thu bàn giao), bắt buộc để gửi duyệt |
| 31, 33 | Thời hạn, ngày kết thúc bảo hành | số tháng của hợp đồng; ngày bắt đầu + số tháng (cuối tháng nếu tháng đích ngắn hơn) |
| 32 | Số tiền phải thanh toán đợt này | 28 − 23 − 25 |

Trường tự theo hợp đồng: 04–11 (hợp đồng, lĩnh vực, loại, công việc, đối tác, tài khoản, địa chỉ, ngân hàng), 12–15 (đại diện ký, chức vụ, ủy quyền: mặc định theo hợp đồng, sửa được), 16 (tiền tệ).

## 4. Chặn khi gửi duyệt (nêu rõ lý do)
Thiếu quy trình duyệt; chưa có bill; chưa nhập ngày bắt đầu bảo hành; hợp đồng không còn đã duyệt; còn đợt thanh toán chưa duyệt xong; **số tiền phải thanh toán đợt này âm**.

## 5. Quyền
Dùng chung nhóm thanh toán: xem `payment.view`; lập, sửa `payment.edit`; gửi duyệt `payment.submit`; bản quyết toán đã ký do phòng CCM đính kèm (`contract.attach`) khi hồ sơ đã duyệt.

## 6. Ngoài phạm vi (ghi rõ)
Nhập Excel bill quyết toán; quyết toán riêng cho phụ lục; in Thông báo quyết toán, Biên bản quyết toán và xuất Excel (spec 019); thanh toán số tiền giữ lại khi hết bảo hành.

## 7. Tiêu chí nghiệm thu
TC1 điều kiện lập (chưa có đợt, còn đợt chưa duyệt) · TC2 mỗi hợp đồng một hồ sơ · TC3 bill từ đợt cuối, khoá dòng, không xoá · TC4 các giá trị, bảo lãnh thay giữ lại, cộng tháng · TC5 chặn gửi duyệt · TC6 gửi duyệt, khoá, bản đã ký, chỉ sửa hồ sơ của mình · TC7 quyền · TC8 thùng rác · TC9 mọi thao tác ghi có nhật ký (`tests/audited_routes.py`) · TC10 giao diện (khổ 375px, tối).
Mã test: `tests/test_018_settlement.py`.
