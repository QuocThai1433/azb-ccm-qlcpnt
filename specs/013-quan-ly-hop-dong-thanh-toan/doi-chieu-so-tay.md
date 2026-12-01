# Đối chiếu từng trường với sổ tay QLTC V2 (nguyên tắc "y chang")

Ngày lập: 01/12/2026. Lão đại dặn: **tính năng y chang sổ tay; làm thêm được, bớt thì không.**
Quy ước: số thứ tự = số STT trong sổ tay. Cột "Kiểu": `Nhập` (người dùng nhập/chọn), `Tự` (hệ thống tự điền/tính), `Duyệt` (tick tự động khi gửi), `CCM` (do phòng CCM nhập sau khi nhận bản cứng). **Mọi dòng dưới đây phải có trong màn và có test**; thêm cột/trường ngoài danh sách là "cải tiến", ghi riêng ở cuối mỗi spec con.
Phần "Cải tiến được phép" là chỗ ta làm hơn sổ tay (không đổi nghiệp vụ); phần còn lại không được đổi.

## A. Quy trình duyệt (dùng chung, mỗi hồ sơ)
Cột bước duyệt: Bộ phận duyệt (Tự theo quy trình) · Cấp bậc duyệt (Tự) · Mã nhân viên (Nhập, chọn; riêng KHKK/BCTC dự án nhiều CHT) · Tên nhân viên (Tự) · Số ngày xử lý (Tự) · Được trả hồ sơ (Tự) · Trả về cấp bậc (Tự).
Hai cách duyệt: (1) mục "Hồ sơ cần xử lý", bấm đúp hồ sơ; (2) từ danh mục từng loại hồ sơ, bấm vào bước đang duyệt (dùng cho duyệt lại), có nút "Tổng hợp hồ sơ của tất cả các gói".
Danh sách loại quy trình (theo gói XD/ME/TK/Phòng ban) ở sổ tay mục 1.4, 2.4, 3.4, 5.4, 9.3: AZB đặt tên riêng (Q20), **số lượng nhóm quy trình giữ tương ứng**: KHKK (4 XD, 4 ME, 3 TK), BCTC (3 mỗi gói), HĐ/PLHĐ (3 XD, 2 ME, 1 TK, 1 PB), thanh toán (4 XD, 4 ME, 2 TK, 3 PB), quyết toán (1 mỗi gói + PB).

## B. Kế hoạch ký kết hợp đồng (KHKK) – 11 trường + chi tiết
01 Ngày (Nhập, mặc định hôm nay; là ngày ký HĐ) · 02 Số kế hoạch (Tự) · 03 Gói thầu (Nhập) · 04 Chủ đầu tư (Tự) · 05 Giai đoạn (Nhập) · 06 Địa chỉ (Tự) · 07 Quy trình duyệt (Nhập) · 08 Tổng giá trị ký kết dự kiến (Tự, từ chi tiết) · 09 Tổng giá trị thanh toán dự kiến (Tự) · 10 Đính kèm KHKK HĐ đã ký (CCM) · 11 Đã gởi duyệt (Duyệt, CHT gửi).
Chi tiết: nhập từng dòng **hoặc** nhập từ Excel mẫu. Cập nhật = tạo bản mới, tải bản trước, bổ sung đơn vị dự kiến ký. Luồng: CHT kiểm tra → gửi → phòng/ban duyệt → CCM scan lưu.

## C. Kế hoạch doanh thu chi phí (BCTC) – 11 trường + chi tiết
01 Ngày · 02 Số kế hoạch (Tự) · 03 Gói thầu · 04 Hạng mục (Nhập) · 05 Quy trình duyệt · 06 Doanh thu (Tự) · 07 Chi phí (Tự) · 08 Lợi nhuận (Tự) · 09 Tỉ suất LN % (Tự) · 10 Đính kèm BCTC đã ký (CCM) · 11 Đã gởi duyệt (Duyệt, CHT).
Cập nhật: sửa trực tiếp cột "Giá trị dự trù" của đơn vị đã có; thêm đối tượng mới ở **dòng cuối theo đúng STT**, Lưu xong hệ thống tự sắp xếp lại thứ tự.

## D. Hợp đồng – 34 trường + phương thức thanh toán
01 Ngày (ngày ký) · 02 Số hợp đồng (Tự) · 03 Gói thầu · 04 Nội dung · 05 Lĩnh vực (chọn nhiều) · 06 Loại hợp đồng · 07 Công việc (chọn nhiều) · 08 Đối tác (**chỉ đối tác đã duyệt trong KHKK**) · 09 Địa chỉ (Tự) · 10 Đại diện ký HĐ · 11 Chức vụ · 12 Ủy quyền số · 13 Ngày ủy quyền · 14 Tài khoản · 15 Ngân hàng (Tự) · 16 Bảng đơn giá khối lượng (Phụ lục A; lập sau khi lưu) · 17 Phụ lục A (chọn bảng) · 18 Mã tiền tệ · 19 Giá trị HĐ chưa VAT (Tự theo PL A) · 20 Giá trị HĐ theo thực tế thi công (tick: HĐ nguyên tắc/chỉ đơn giá không khối lượng) · 21 Thuế · 22 Giá trị HĐ (Tự, theo PL A và thuế) · 23 % bảo hành · 24 Giá trị bảo hành chưa VAT (Tự) · 25 Thời hạn bảo hành (tháng) · 26 Quy trình duyệt · 27 Bộ phận xử lý · 28 Ngày nhận · 29 Từ ngày · 30 Đến ngày · 31 Trình ký file cứng · 32 Phân phối · 33 Ngày phân phối (27–33 do CCM) · 34 Đã gởi duyệt (Duyệt, QS gửi).
Phương thức thanh toán (bảng): Phương thức (chọn) · Diễn giải (Tự) · Tỉ lệ % · Giá trị (Tự) · Thời hạn (ngày) · Bảo lãnh (tick) · % bảo lãnh (Tự nếu tick).
Quy trình 13 bước: tạo → nhập → lưu → lập bảng đơn giá (trực tiếp hoặc Excel) → chọn PL A → xuất Bản điều kiện riêng → đính kèm (mẫu công ty ban hành **không** cần đính kèm) → QS gửi → duyệt → thống nhất, đối tác ký → in Chấp thuận HĐ (Word) → QS gửi bản cứng về CCM → CCM scan.
Lưu ý: chỉ lập HĐ khi đối tượng đã duyệt trong KHKK; sửa bảng đơn giá thì cập nhật lại giá trị HĐ (ta làm **tự động**, cải tiến).

## E. Phụ lục hợp đồng – 41 trường
01 Ngày · 02 Số phụ lục (Tự) · 03 Gói thầu · 04 Hợp đồng (chỉ HĐ đã duyệt xong) · 05 Loại HĐ (Tự) · 06 Lĩnh vực · 07 Công việc · 08 Đối tác (Tự) · 09 Tài khoản (Tự) · 10 Địa chỉ (Tự) · 11 Ngân hàng (Tự) · 12 Đại diện ký · 13 Chức vụ · 14 Ủy quyền số · 15 Ngày ủy quyền · 16 Mã tiền tệ (Tự) · 17 Giá trị HĐ chưa VAT (Tự) · 18 Giá trị PL trước (Tự, hoặc 0) · 19 Giá trị PLHĐ (Tự theo PL A) · 20 Giá trị điều chỉnh (Nhập, tăng +/giảm −) · 21 Bảng đơn giá khối lượng · 22 Phụ lục A · 23 Giá trị PLHĐ theo thực tế thi công (tick) · 24 Tổng giá trị HĐ chưa VAT (Tự) · 25 Thuế (Tự) · 26 Giá trị HĐ gồm VAT (Tự) · 27 % bảo hành · 28 Giá trị bảo hành chưa VAT (Tự) · 29 Thời hạn bảo hành (Tự) · 30 Được lập thanh toán (tick; giao thầu trọn gói cho công ty thành viên) · 31 Quy trình duyệt · 32–38 Bộ phận xử lý, Ngày nhận, Từ ngày, Đến ngày, Trình ký file cứng, Phân phối, Ngày phân phối (CCM) · 39 Nội dung phụ lục · 40 Điều chỉnh phương thức thanh toán (tick, kèm cập nhật PTTT) · 41 Đã gởi duyệt (QS).

## F. Thanh toán đội nhóm / thầu phụ, nhà cung cấp – 25 trường
01 Ngày · 02 Số thanh toán (Tự) · 03 Gói thầu/PB · 04 Hợp đồng · 05 Đội nhóm/Thầu phụ/NCC · 06 Yêu cầu thanh toán số (Tự: 1 hoặc số trước + 1) · 07 Công việc (chọn nhiều) · 08 Loại thanh toán · 09 Loại HĐ (Tự) · 10 Giá trị HĐ ban đầu gồm VAT (Tự) · 11 Điều chỉnh hợp đồng gồm VAT (Tự theo PL) · 12 Giá trị HĐ điều chỉnh gồm VAT (Tự) · 13 Bảng khối lượng thanh toán (lập sau) · 14 Bill thanh toán (chọn bảng) · 15 Tổng giá trị khoán thi công (Tự) · 16 Giá trị thực hiện đến kỳ này (Tự) · 17 Giá trị tạm ứng (Tự, sửa được) · 18 Giá trị hoàn ứng (Tự, sửa được) · 19 Tổng GTTT đến kỳ này (Tự) · 20 Tổng GTTT đến kỳ trước (Tự) · 21 Giá trị đề nghị thanh toán (Tự) · 22 Quy trình duyệt · 23 Ghi chú · 24 Xem Hợp đồng · 25 Đã gởi duyệt.
Bảng khối lượng: **3 cách nhập** (trực tiếp / Excel mẫu / tải bảng đơn giá HĐ cho đợt 1 hoặc bảng đợt trước cho đợt sau); mỗi loại thanh toán một mẫu bảng. Cột "Khối lượng hợp đồng" và "Đơn giá" khoá; thành tiền theo "Khối lượng thi công"; không xoá dòng, giảm thì chèn dòng âm.
Luồng: lập → đính kèm tài liệu → lưu → in **Thông báo thanh toán** → CHT và Giám sát ký → QS đính bản scan, gửi → duyệt.
Điều kiện: hợp đồng đã duyệt; HĐ nguyên tắc do CCM lập sẵn nên công trường làm thanh toán theo đó; thực hiện ≤ dự trù KHKK/BCTC; vượt hợp đồng theo ngưỡng (spec 013 mục 4.5); **đợt sau chỉ lập khi đợt trước duyệt xong**.
Thanh toán không có hợp đồng: Hợp đồng = "Thanh toán không có hợp đồng"; Loại thanh toán = "04: Thanh toán đơn hàng không có hợp đồng"; chọn đối tượng thầu phụ/NCC.

## G. Thanh toán mua hàng tập trung – 10 trường
01 Ngày lập · 02 Số thanh toán (Tự) · 03 Loại thanh toán (Tự "Thanh toán hàng kỳ") · 04 Gói thầu/PB · 05 Yêu cầu thanh toán số (đợt đầu nhập, sau đó tự) · 06 Quy trình duyệt (phòng/ban) · 07 Tổng GTTT đến kỳ trước gồm VAT (Tự; kỳ đầu công trường nhập theo số kế toán) · 08 Tổng GTTT kỳ này (Tự) · 09 Tổng GTTT đến kỳ này (Tự) · 10 Ghi chú · Đã gởi duyệt. Chi tiết nhập theo mẫu Excel.

## H. Thanh toán chi phí BCH / phòng ban – 10 trường
01 Ngày · 02 Yêu cầu thanh toán số (Tự) · 03 Gói thầu/PB · 04 Đối tượng (nhân viên giữ quỹ công trường/phòng/ban/trung tâm) · 05 Quy trình duyệt · 06–08 Tổng GTTT đến kỳ trước / kỳ này / đến kỳ này (như G) · 09 Ghi chú · 10 Đã gởi duyệt. Chi tiết theo mẫu Excel.

## I. Quyết toán hợp đồng – 36 trường
01 Ngày · 02 Số quyết toán (Tự) · 03 Gói thầu/PB · 04 Hợp đồng/PL · 05 Lĩnh vực · 06 Loại HĐ · 07 Công việc · 08 Đối tác · 09 Tài khoản · 10 Địa chỉ · 11 Ngân hàng (05–11 Tự theo HĐ/PLHĐ) · 12 Đại diện ký QT · 13 Chức vụ · 14 Ủy quyền số · 15 Ngày UQ (12–15 Tự, kiểm tra điều chỉnh) · 16 Mã tiền tệ · 17 Bảng khối lượng quyết toán · 18 Giá trị HĐ chưa VAT · 19 Bill quyết toán · 20 GT các PLHĐ chưa VAT (Tự, cộng PL đã ký) · 21 PS tăng/giảm chưa VAT · 22 Tổng số tiền thanh toán · 23 Trừ các đợt thanh toán trước · 24 GT quyết toán chưa VAT · 25 Số tiền giữ lại bảo hành (Tự theo % giữ lại) · 26 Thuế · 27 Bảo lãnh bảo hành (tick) · 28 Giá trị quyết toán gồm VAT · 29 Giá trị bảo lãnh (Tự theo % bảo lãnh HĐ) · 30 Ngày bắt đầu bảo hành (Nhập: ngày nghiệm thu bàn giao) · 31 Thời hạn bảo hành (Tự) · 32 Số tiền phải thanh toán đợt này (Tự) · 33 Ngày kết thúc bảo hành (Tự) · 34 Quy trình duyệt · 35 Đã gửi duyệt · 36 Đính kèm QT đã ký (CCM).
Bảng khối lượng quyết toán: tải từ **đợt thanh toán cuối**. In **Thông báo quyết toán** và **Biên bản quyết toán**. Có điều chỉnh khi trình lãnh đạo: cập nhật lại Version 1 và gửi duyệt lại từ bước đầu.

## J. Quy định chung và mẫu nhập liệu
Hồ sơ đợt sau chỉ lập khi đợt trước duyệt xong · chỉ sửa hồ sơ do mình lập và chưa gửi duyệt · STT đúng, chỉ dùng dấu "." phân cách · file nhập không dòng trống · **công thức tự lập**: bắt đầu "=", chỉ tiêu trong ngoặc vuông (`=[1]*0.07+[2]*0.07`, `=[A]*0.05`), áp cho dòng nào thì tick cột "Tự áp công thức" · mẫu Excel: giữ 2 dòng vàng trên cùng, không thêm/xoá/đổi chỗ cột, thành tiền làm tròn không thập phân, % thực hiện dạng thập phân (75% = 0,75).

## K. Cải tiến được phép (không đổi nghiệp vụ)
Tự cập nhật giá trị khi đổi bảng đơn giá/bill; kiểm tra file Excel và báo lỗi từng dòng bằng tiếng Việt; giao diện AZB, sáng/tối, dùng được trên điện thoại; dòng thời gian duyệt; không dùng hộp thoại gốc.
