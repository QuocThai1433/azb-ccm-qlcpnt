# 016 – Hợp đồng và phụ lục hợp đồng thầu phụ

- Ngày lập: 01/12/2026 · Duyệt gộp spec, plan, tasks theo lệnh "làm 016"; **đã code xong 01/12/2026** · Phụ thuộc: 013, 014 · Nguồn: sổ tay QLTC mục 3, 4, 11, 12; từng trường ở `specs/013-.../doi-chieu-so-tay.md` mục D, E.
- Mục tiêu: lập **hợp đồng** với đối tác đã có trong kế hoạch ký kết đã duyệt (014), kèm **bảng đơn giá khối lượng (Phụ lục A)**, **phương thức thanh toán**, bảo hành, tài liệu; sau đó lập **phụ lục** điều chỉnh. Cả hai qua quy trình duyệt của 013. Giá trị hợp đồng và phương thức thanh toán là đầu vào của thanh toán (017) và quyết toán (018).

## 1. Phạm vi
**Trong:** hợp đồng (34 trường), phụ lục (41 trường), bảng đơn giá khối lượng (nhập tay, nhập Excel, công thức tự lập), phương thức thanh toán, tài liệu đính kèm, bản đã ký, nhập liệu của phòng CCM (trường 27–33), gửi duyệt, khoá, xoá nháp.
**Ngoài:** in Chấp thuận HĐ/PLHĐ và xuất Bản điều kiện riêng bằng Word (019); lập thanh toán (017).
Hợp đồng và phụ lục dùng **chung một bảng dữ liệu** (`kind` = `HD` hoặc `PL`) nên cùng quy trình duyệt loại "Hợp đồng, phụ lục", cùng khoá, cùng tài liệu.

## 2. Hợp đồng (sổ tay 3.2, giữ nguyên STT)
01 Ngày (ngày ký; mặc định hôm nay) · 02 Số hợp đồng (tự: `HD-<mã dự án>-<nnn>`) · 03 Gói thầu · 04 Nội dung · 05 Lĩnh vực (chọn nhiều) · 06 Loại hợp đồng · 07 Công việc (chọn nhiều) · 08 Đối tác (**chỉ đối tác có trong KHKK đã duyệt**) · 09 Địa chỉ (tự theo đối tác) · 10 Đại diện ký · 11 Chức vụ · 12 Ủy quyền số · 13 Ngày ủy quyền · 14 Tài khoản (của đối tác) · 15 Ngân hàng (tự theo tài khoản) · 16 Bảng đơn giá, khối lượng (Phụ lục A) · 17 Phụ lục A (tự gắn khi có bảng) · 18 Mã tiền tệ · 19 Giá trị HĐ chưa VAT (tự theo bảng) · 20 Giá trị HĐ theo thực tế thi công (tick) · 21 Thuế · 22 Giá trị HĐ (gồm VAT, tự) · 23 % bảo hành · 24 Giá trị bảo hành chưa VAT (tự) · 25 Thời hạn bảo hành (tháng) · 26 Quy trình duyệt · 27–33 do phòng CCM nhập (Bộ phận xử lý, Ngày nhận, Từ ngày, Đến ngày, Trình ký file cứng, Phân phối, Ngày phân phối) · 34 Đã gởi duyệt (tự).
**Phương thức thanh toán** (bảng): Phương thức (chọn) · Diễn giải (tự theo phương thức) · Tỉ lệ % · Giá trị (tự = tỉ lệ × giá trị HĐ gồm VAT) · Thời hạn (ngày) · Bảo lãnh (tick) · % bảo lãnh (tự bằng tỉ lệ nếu tick).

## 3. Phụ lục (sổ tay 4.2, giữ nguyên STT)
01 Ngày · 02 Số phụ lục (tự: `<số HĐ>/PLnn`) · 03 Gói thầu · 04 Hợp đồng (**chỉ hợp đồng đã duyệt xong**) · 05 Loại hợp đồng (tự) · 06 Lĩnh vực · 07 Công việc · 08 Đối tác (tự) · 09 Tài khoản (tự) · 10 Địa chỉ (tự) · 11 Ngân hàng (tự) · 12 Đại diện ký · 13 Chức vụ · 14 Ủy quyền số · 15 Ngày ủy quyền · 16 Mã tiền tệ (tự) · 17 Giá trị HĐ chưa VAT (tự) · 18 Giá trị PL trước (tự: tổng điều chỉnh các phụ lục đã duyệt trước, hoặc 0) · 19 Giá trị PLHĐ (tự theo bảng của phụ lục) · 20 Giá trị điều chỉnh (nhập, tăng + hoặc giảm −) · 21 Bảng đơn giá, khối lượng · 22 Phụ lục A · 23 Giá trị PLHĐ theo thực tế thi công (tick) · 24 Tổng giá trị HĐ chưa VAT (tự = 17 + 18 + 20) · 25 Thuế (tự theo HĐ) · 26 Giá trị HĐ gồm VAT (tự) · 27 % bảo hành · 28 Giá trị bảo hành chưa VAT (tự) · 29 Thời hạn bảo hành (tự theo HĐ) · 30 Được lập thanh toán (tick, giao thầu trọn gói cho công ty thành viên) · 31 Quy trình duyệt · 32–38 do phòng CCM nhập · 39 Nội dung phụ lục · 40 Điều chỉnh phương thức thanh toán (tick, nếu tick thì có bảng phương thức riêng) · 41 Đã gởi duyệt (tự).

## 4. Bảng đơn giá khối lượng (Phụ lục A)
Mỗi hợp đồng hoặc phụ lục có **một** bảng. Dòng: STT, Hạng mục, Đơn vị, Khối lượng, Đơn giá, Công thức (tuỳ chọn), Thành tiền (tự).
- STT đúng định dạng (013): chữ/số, cấp cách nhau dấu chấm; không trùng. **Dòng có dòng con** (ví dụ `1` có `1.1`, `1.2`) là **dòng nhóm**, thành tiền = tổng các dòng con.
- Dòng lá: thành tiền = khối lượng × đơn giá, làm tròn đồng. **Tự áp công thức** (sổ tay 12.1): dòng có công thức `=[1]*0.07+[2]*0.07` lấy thành tiền từ công thức; chỉ tiêu `[x]` là thành tiền của dòng STT x. Không công thức vòng, không chỉ tiêu thiếu.
- **Giá trị bảng** = tổng thành tiền các dòng cấp cao nhất. Giá trị hợp đồng chưa VAT **tự cập nhật** theo bảng mỗi khi bảng đổi (cải tiến so với sổ tay: không phải xoá và chọn lại Phụ lục A).
- Nhập tay hoặc từ Excel (cột: STT, Hạng mục, Đơn vị, Khối lượng, Đơn giá, Công thức); Excel xem trước, báo lỗi từng dòng, nhập tất cả hoặc không gì, cộng thêm vào dòng đang có.

## 5. Luồng và quy tắc
1. `Nháp → Chờ duyệt → Đã duyệt` (trạng thái suy từ lần duyệt 013), trả về người lập thì sửa và gửi lại.
2. Chỉ lập hợp đồng với đối tác **có trong kế hoạch ký kết đã duyệt** (014).
3. Chỉ lập phụ lục khi hợp đồng **đã duyệt xong**; **phụ lục sau chỉ lập khi phụ lục trước đã duyệt xong**.
4. Chỉ sửa hồ sơ **do mình lập** và **chưa gửi duyệt**; gửi xong là khoá (hợp đồng đã duyệt không sửa, không xoá).
5. Gửi duyệt cần: quy trình; **ít nhất một phương thức thanh toán** (hợp đồng, hoặc phụ lục có tick điều chỉnh PTTT); **có dòng bảng đơn giá** (trừ khi tick "theo thực tế thi công"); phụ lục thì có dòng bảng hoặc giá trị điều chỉnh khác 0.
6. Tổng tỉ lệ các phương thức thanh toán không quá 100%.
7. Tài liệu đính kèm: người lập đính kèm khi còn nháp; **bản đã ký** do phòng CCM đính kèm sau khi duyệt xong. Mẫu công ty ban hành không cần đính kèm.
8. Trường 27–33 do phòng CCM nhập sau khi nhận bản cứng, được sửa cả khi hồ sơ đã khoá.
9. Dự án đã đóng: chỉ xem. Xoá nháp vào Thùng rác; hợp đồng đã có phụ lục không xoá được.
10. Giá trị hiệu lực của hợp đồng cho thanh toán (017) = giá trị HĐ + điều chỉnh các phụ lục **đã duyệt** (`effective_value`).

## 6. Quyền (spec 000 mục 7)
| Hành động | Vai trò |
|---|---|
| Xem hợp đồng, phụ lục | QS, CHT, PM/SM, TGĐ, GS, TK, CTDA, TP, NV |
| Lập, sửa (hồ sơ do mình lập, chưa gửi) | QS, CHT, CTDA, TP, NV |
| Gửi duyệt | QS, CHT, CTDA |
| Nhập trường 27–33, đính kèm bản đã ký | TP/NV của phòng CCM |
QT làm mọi việc.

## 7. Tiêu chí chấp nhận
- **TC1** Tạo hợp đồng: số tự sinh và tăng; chỉ đối tác trong KHKK đã duyệt (không có thì từ chối); đối tác ngoài KHKK, loại/lĩnh vực/công việc/chức vụ/thuế/tiền tệ sai bị từ chối; tài khoản phải của đúng đối tác; địa chỉ và ngân hàng tự điền.
- **TC2** Bảng đơn giá: thêm/sửa/xoá dòng; STT sai/trùng bị từ chối; dòng nhóm bằng tổng con; dòng lá = khối lượng × đơn giá làm tròn; công thức đúng; công thức vòng, thiếu chỉ tiêu, cú pháp lạ bị từ chối; giá trị hợp đồng tự cập nhật theo bảng.
- **TC3** Nhập Excel bảng đơn giá: tệp mẫu; xem trước báo lỗi từng dòng; nhập tất cả hoặc không gì; sai mã băm bị từ chối; công thức trong tệp kiểm sau khi nhập đủ dòng.
- **TC4** Giá trị: chưa VAT, VAT theo thuế, gồm VAT, bảo hành (% và giá trị) đúng; làm tròn đồng; "theo thực tế thi công" không đòi bảng.
- **TC5** Phương thức thanh toán: thêm/sửa/xoá; giá trị = tỉ lệ × giá trị HĐ gồm VAT; bảo lãnh tự bằng tỉ lệ; tổng quá 100% bị từ chối; diễn giải tự theo danh mục.
- **TC6** Gửi duyệt: thiếu quy trình / phương thức thanh toán / dòng bảng bị chặn (kèm câu nói rõ); gửi xong khoá mọi thứ (đầu hồ sơ, dòng bảng, phương thức, tài liệu, xoá) kể cả người lập; chọn người duyệt sai vai trò bị từ chối.
- **TC7** Chỉ người lập (hoặc QT) sửa nháp; người khác dù có quyền sửa bị từ chối.
- **TC8** Phụ lục: chỉ khi hợp đồng đã duyệt; không lập khi còn phụ lục chưa duyệt xong; số tự sinh; đối tác, tài khoản, loại, thuế, thời hạn bảo hành tự theo hợp đồng; giá trị PL trước = tổng điều chỉnh các phụ lục đã duyệt trước; tổng = HĐ + PL trước + điều chỉnh (điều chỉnh âm được); PTTT riêng chỉ khi tick.
- **TC9** Duyệt xong: hồ sơ "Đã duyệt", không sửa/xoá; `effective_value` = HĐ + điều chỉnh các phụ lục đã duyệt (phụ lục chưa duyệt không tính).
- **TC10** Phòng CCM nhập trường 27–33 (kể cả khi khoá); người khác bị từ chối; bản đã ký chỉ phòng CCM, chỉ sau khi duyệt xong; tải về được; loại tệp sai bị từ chối.
- **TC11** Tài liệu đính kèm của người lập: thêm, tải về, gỡ khi còn nháp; khoá sau khi gửi.
- **TC12** Quyền theo bảng mục 6; người ngoài dự án không thấy hồ sơ (404) kể cả danh sách, tải tệp.
- **TC13** Dự án đã đóng: tạo, sửa, gửi bị từ chối. Xoá nháp vào Thùng rác, khôi phục được; đã duyệt, hoặc hợp đồng có phụ lục, không xoá được.
- **TC14** Mọi route ghi có nhật ký; giao diện không hộp thoại gốc, không `style=`.

## 8. Thiết kế
Bảng `subcontracts` (hợp đồng và phụ lục, `kind`, `parent_id`), `subcontract_lines` (bảng đơn giá), `payment_terms`; tài liệu dùng `attachments` (`owner_type = 'subcontract'`). Thành tiền, giá trị, tổng **không lưu** mà tính khi đọc (TC-G6) nên không bao giờ lệch. Dịch vụ `services/subcontract.py`; route `routes/subcontract.py`; trang `pages/subcontracts.js`, `pages/subcontract-detail.js`. Cải tiến được phép: tự cập nhật giá trị khi đổi bảng, báo lỗi Excel từng dòng, tệp mẫu một dòng tiêu đề.
