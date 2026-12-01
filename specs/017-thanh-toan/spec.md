# 017 – Thanh toán

- Ngày lập: 01/12/2026 · Duyệt gộp spec, plan, tasks theo lệnh "làm 017"; **đã code xong 01/12/2026** · Phụ thuộc: 013, 014, 016 · Nguồn: sổ tay QLTC mục 5–8, 11, 12, 13; từng trường ở `specs/013-.../doi-chieu-so-tay.md` mục F, G, H.
- Mục tiêu: lập **thanh toán nhiều đợt** cho hợp đồng thầu phụ/nhà cung cấp/đội nhóm, thanh toán **không có hợp đồng**, thanh toán **mua hàng tập trung** và **chi phí ban chỉ huy (BCH)**; qua quy trình duyệt của 013; chặn vượt dự trù (KHKK) và vượt giá trị hợp đồng.

## 1. Phạm vi và các loại
| `kind` | Sổ tay | Đặc điểm |
|---|---|---|
| `NTP` | 5 (đội nhóm, TP/NCC) và 8 (không có hợp đồng) | Có hợp đồng đã duyệt: bảng khối lượng thanh toán (bill), tạm ứng, hoàn ứng, hạn mức. Không có hợp đồng: chọn đối tác, loại thanh toán "04", bill nhập tay. |
| `MH` | 6 | Mua hàng tập trung: dòng chi tiết nhập tay/Excel; do phòng mua hàng lập |
| `BCH` | 7 | Chi phí BCH: đối tượng là người giữ quỹ; dòng chi tiết nhập tay/Excel |
**Ngoài 017:** thanh toán của phòng/ban **không thuộc dự án** (PB) chưa làm (câu hỏi Q25); in Thông báo thanh toán bằng Word (019); quyết toán (018). Đội nhóm và thầu phụ/NCC dùng chung một màn hình (khác nhau ở loại đối tác).

## 2. Hồ sơ thanh toán có hợp đồng (25 trường theo sổ tay mục 5.2)
01 Ngày · 02 Số thanh toán (tự `TT-<mã dự án>-<nnn>`) · 03 Gói thầu · 04 Hợp đồng (chỉ hợp đồng **đã duyệt**; hoặc "Thanh toán không có hợp đồng") · 05 Đội nhóm/Thầu phụ/NCC (tự theo hợp đồng; chọn tay nếu không hợp đồng) · 06 Yêu cầu thanh toán số (tự: 1 hoặc số trước + 1) · 07 Công việc (chọn nhiều) · 08 Loại thanh toán · 09 Loại HĐ (tự) · 10 Giá trị HĐ ban đầu gồm VAT (tự) · 11 Điều chỉnh hợp đồng gồm VAT (tự: các phụ lục **đã duyệt**) · 12 Giá trị HĐ điều chỉnh gồm VAT (tự = 10 + 11) · 13 Bảng khối lượng thanh toán · 14 Bill thanh toán (tự gắn khi có bảng) · 15 Tổng giá trị khoán thi công (tự) · 16 Giá trị thực hiện đến kỳ này (tự) · 17 Giá trị tạm ứng (tự theo hợp đồng, sửa được) · 18 Giá trị hoàn ứng (tự, sửa được) · 19 Tổng GTTT đến kỳ này (tự) · 20 Tổng GTTT đến kỳ trước (tự) · 21 Giá trị đề nghị thanh toán (tự) · 22 Quy trình duyệt · 23 Ghi chú · 24 Xem hợp đồng · 25 Đã gởi duyệt (tự).

## 3. Công thức (tính khi đọc, không lưu)
Gọi **W** = tổng thành tiền bill (khối lượng thi công × đơn giá, theo cây STT và công thức như bảng đơn giá 016), **thuế** lấy từ hợp đồng. Bill là **lũy kế đến kỳ này**.
- 15 = tổng (khối lượng hợp đồng × đơn giá) của bill.
- 16 = W (chưa VAT) và W gồm VAT = W + VAT.
- Với đợt thứ i của cùng một hợp đồng: `tạm ứng_i` = giá trị nhập, nếu bỏ trống thì đợt 1 = giá trị phương thức "Tạm ứng" của hợp đồng (gồm VAT), đợt sau = 0; `hoàn ứng_i` = giá trị nhập, nếu bỏ trống = min(số tạm ứng còn chưa hoàn, tỉ lệ tạm ứng × phần W gồm VAT tăng thêm trong kỳ).
- **19** = W gồm VAT + Σ tạm ứng (đến kỳ này) − Σ hoàn ứng (đến kỳ này). **20** = mục 19 của đợt trước (đợt 1 = 0). **21** = 19 − 20.
Giữ lại bảo hành chưa trừ ở thanh toán; làm ở quyết toán (018).

## 4. Bảng khối lượng thanh toán (bill)
Dòng: STT, Hạng mục, Đơn vị, **Khối lượng hợp đồng** và **Đơn giá** (khoá, không sửa), **Khối lượng thi công** (nhập), Công thức tự áp, Thành tiền (tự = khối lượng thi công × đơn giá). Ba cách có dòng:
1. nhập tay (dòng thêm tay sửa được mọi cột);
2. **nhập từ Excel** mẫu (cho bill lần đầu; dòng nhập là dòng tay);
3. **Tải** bảng đơn giá của hợp đồng (đợt 1) hoặc bill đợt trước (đợt sau, giữ khối lượng thi công lũy kế); dòng tải bị **khoá** chỉ sửa khối lượng thi công.
**Dòng không được xoá** (không có chức năng xoá); muốn giảm thì thêm dòng giá trị âm tương ứng. Chỉ tải được khi bill chưa có dòng.

## 5. Mua hàng tập trung (6) và chi phí BCH (7)
Đầu hồ sơ: ngày · số thanh toán · loại thanh toán (MH tự "Thanh toán hàng kỳ") · gói thầu · yêu cầu thanh toán số (đợt đầu nhập, sau đó tự) · BCH: **đối tượng = người giữ quỹ** · quy trình · Tổng GTTT đến kỳ trước gồm VAT (đợt đầu **nhập theo số liệu kế toán**, sau đó tự) · Tổng GTTT kỳ này (tự = tổng dòng) · Tổng GTTT đến kỳ này (tự = trước + này) · ghi chú · đã gởi duyệt. Dòng: STT, Nội dung, Số tiền (gồm VAT), Ghi chú; nhập tay hoặc Excel.

## 6. Quy tắc
1. Chỉ lập thanh toán khi **hợp đồng đã duyệt**; **đợt sau chỉ lập khi đợt trước đã duyệt xong** (theo hợp đồng; hoặc theo đối tác khi không hợp đồng; MH theo gói thầu; BCH theo người giữ quỹ).
2. Không hợp đồng ⇒ loại thanh toán "04"; có hợp đồng ⇒ không dùng "04".
3. **Giá trị thực hiện (gồm VAT) không vượt dự trù thanh toán** của đối tác trong KHKK đã duyệt.
4. **Không vượt giá trị hợp đồng (gồm VAT, kể cả phụ lục đã duyệt) quá hạn mức:** hợp đồng giao khoán (`GK`): tổng dưới 500 triệu thì +10%, từ 500 triệu thì +5%; hợp đồng khác: dưới 1 tỷ +10%, từ 1 tỷ +5%. Hợp đồng "theo thực tế thi công" không bị chặn mục này. (Hạn mức là hằng số trong mã, ghi ở quyết định; Q21.)
5. Chỉ sửa hồ sơ **do mình lập** và **chưa gửi duyệt**; gửi xong khoá (bill, dòng, đầu hồ sơ, xoá). Bản scan Thông báo thanh toán có chữ ký CHT và Giám sát do người có quyền gửi duyệt (QS...) đính kèm trước khi gửi, kể cả khi không phải người lập.
6. Gửi duyệt cần: quy trình; có dòng (trừ thanh toán loại “02: tạm ứng” có giá trị tạm ứng); mục 21 không âm; không vi phạm quy tắc 3, 4; có bản scan Thông báo (loại NTP).
7. Dự án đã đóng: chỉ xem. Xoá nháp vào Thùng rác; đã duyệt không xoá.

## 7. Quyền (spec 000 mục 7)
| Hành động | Vai trò |
|---|---|
| Xem | QS, CHT, PM/SM, TGĐ, GS, TK, CTDA, TP, NV, KT, MH |
| Lập, sửa `NTP` và `BCH` (chỉ hồ sơ do mình lập, chưa gửi) | QS, CHT, CTDA, GS, TK, TP, NV |
| Lập, sửa, gửi duyệt `MH` | Mua hàng (MH) |
| Gửi duyệt `NTP`, `BCH`; đính kèm bản scan Thông báo | QS, CTDA, NV |
QT làm mọi việc.

## 8. Tiêu chí chấp nhận
- **TC1** Tạo thanh toán có hợp đồng: chỉ hợp đồng đã duyệt; số tự sinh; đối tác, loại HĐ, giá trị hợp đồng gồm VAT, điều chỉnh theo phụ lục đã duyệt tự điền; yêu cầu số 1 rồi tăng.
- **TC2** Đợt sau chỉ lập khi đợt trước đã duyệt (theo hợp đồng); loại thanh toán "04" chỉ khi không hợp đồng và ngược lại.
- **TC3** Bill: tải từ hợp đồng (đợt 1) khoá khối lượng hợp đồng và đơn giá; tải từ đợt trước giữ khối lượng thi công; dòng tay thêm/sửa; **không xoá dòng**; thành tiền, nhóm, công thức đúng; dòng âm được.
- **TC4** Nhập Excel bill: mẫu, xem trước báo lỗi từng dòng, nhập tất cả hoặc không gì; chỉ khi bill còn chống hoặc cộng thêm không trùng STT.
- **TC5** Công thức: W, VAT, tạm ứng (đợt 1 theo hợp đồng, sửa được), hoàn ứng tự và sửa được, 19, 20, 21 đúng qua nhiều đợt.
- **TC6** Hạn mức: vượt dự trù KHKK, vượt giá trị hợp đồng quá hạn mức (từng ngưỡng 500 triệu/1 tỷ, giao khoán và khác) bị chặn khi gửi, nêu số; "theo thực tế thi công" không bị chặn.
- **TC7** Gửi duyệt: điều kiện thiếu bị chặn có liệt kê; gửi xong khoá; chọn người duyệt đúng vai trò; chỉ người lập sửa nháp; người gửi (QS) đính kèm bản scan được dù không phải người lập.
- **TC8** Duyệt xong: "Đã duyệt", không sửa/xoá; đợt sau lập được và lấy đợt trước làm "đến kỳ trước"; bị trả về thì sửa lại gửi lại.
- **TC9** Không hợp đồng: chọn đối tác, loại "04", bill nhập tay, không có dòng hợp đồng/hạn mức; đợt sau cùng đối tác.
- **TC10** Mua hàng tập trung: chỉ vai trò mua hàng; dòng nhập tay và Excel; đợt đầu nhập yêu cầu số và tổng đến kỳ trước, đợt sau tự; tổng kỳ này/đến kỳ này đúng.
- **TC11** Chi phí BCH: chọn người giữ quỹ; dòng nhập; tương tự mua hàng.
- **TC12** Quyền theo bảng mục 7; người ngoài dự án 404; tải tệp theo quyền.
- **TC13** Dự án đã đóng chặn; xoá nháp vào Thùng rác và khôi phục; đã duyệt không xoá.
- **TC14** Mọi route ghi có nhật ký; giao diện không hộp thoại gốc, không `style=`.
- **TC15** `payment_status_summary` cho quyết toán (018): `last_approved_total(db, contract_id)` trả tổng GTTT đến kỳ này của đợt đã duyệt mới nhất.

## 9. Thiết kế
Bảng `payments` (đầu hồ sơ, `kind`), `payment_lines` (dòng bill hoặc dòng chi tiết). Thành tiền và mọi tổng **không lưu**, tính khi đọc theo chuỗi các đợt. Tài liệu dùng `attachments` (`owner_type = 'payment'`, loại `TAI_LIEU`, `THONG_BAO`). Tái dùng `subcontract.amounts` cho cây STT và công thức. Dịch vụ `services/payment.py`, route `routes/payment.py`, trang `pages/payments.js`, `pages/payment-detail.js`. Cải tiến được phép: bill tính lại tức thì, báo lỗi Excel từng dòng, hiện sẵn các điều kiện còn thiếu để gửi.
