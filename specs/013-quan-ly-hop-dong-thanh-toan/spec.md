# 013 – Quản lý hợp đồng thầu phụ và thanh toán (mô-đun QLTC): spec gốc

- Ngày lập: 01/12/2026 · Trạng thái: **duyệt gộp theo lệnh "làm 013 luôn" (01/12/2026); phần nền 013 đã code xong** · Phụ thuộc: 001, 002, 003 · Là gốc của 014–019.
- Nguồn nghiệp vụ: "Sổ tay hướng dẫn phần mềm QLTC – V2 (Quản lý)", 29 trang, lão đại cung cấp 01/12/2026.

## 0.1 Nguyên tắc "y chang sổ tay" (lão đại dặn 01/12/2026)
Mọi trường, quy tắc, luồng và mẫu nhập liệu trong sổ tay phải có đủ, đúng thứ tự STT. Làm thêm (cải tiến) được, **bớt hoặc đổi nghiệp vụ thì không**. Danh sách đối chiếu từng trường: `doi-chieu-so-tay.md`; mỗi spec con lấy mục tương ứng làm tiêu chí nghiệm thu (mỗi STT một dòng kiểm).

## 0. Lưu ý về nguồn
Sổ tay là tài liệu nội bộ của một doanh nghiệp khác (ghi rõ "chỉ ban hành cho cá nhân được cấp quyền"). Ta chỉ dùng làm **mô tả quy trình nghiệp vụ**. Không dùng tên, logo, địa chỉ web, hình chụp màn hình của họ; tên quy trình duyệt, tên phòng ban trong sổ tay chỉ là ví dụ, AZB tự đặt. Giao diện theo AZB (`giao-dien-azb.md`, xanh `#004c97`, cam `#f47a20`), bố cục và chữ do ta thiết kế lại, không sao chép màn hình gốc.

## 1. Mục tiêu và ranh giới
CCM đợt 1 trả lời "dự án chi bao nhiêu so với ngân sách" (B0–B7, hợp đồng **với chủ đầu tư**, 1 dự án = 1 hợp đồng). Sổ tay mô tả nửa còn lại: **hợp đồng với đội thi công, nhà thầu phụ, nhà cung cấp** và dòng tiền chi ra: kế hoạch ký kết → hợp đồng/phụ lục → thanh toán nhiều đợt → quyết toán hợp đồng, mỗi bước qua quy trình duyệt nhiều cấp.
Spec 011 đã loại "quyết toán từng thầu phụ, công nợ" khỏi đợt 1; spec này là phần mở rộng đó. Cùng một ứng dụng, cùng đăng nhập, dự án, phòng ban, nhật ký, thùng rác; thêm nhóm mục "Hợp đồng và thanh toán" ở thanh bên.

## 2. Đối chiếu sổ tay với CCM hiện có
| Mục sổ tay | Tình trạng | Dùng lại / làm mới |
|---|---|---|
| Đăng nhập, người dùng, nhật ký, thùng rác, phân quyền theo dự án | **Có** (001) | Dùng nguyên |
| Dự án, phòng ban | **Có** (002) | Dùng nguyên; "Gói thầu" của sổ tay = dự án (hoặc nhóm) |
| Hợp đồng với chủ đầu tư, BOQ | **Có** (003) | Giữ; hợp đồng thầu phụ là bảng riêng |
| Kế hoạch doanh thu chi phí (BCTC công trường) | **Một phần**: B1 có ngân sách Rev theo code, duyệt 3 cấp | 015 thêm doanh thu, lợi nhuận, tỷ suất LN theo hạng mục, nối với Rev |
| Việc chờ xử lý, duyệt trên hộp thư | **Một phần** (`inbox`) | Mở rộng nhận hồ sơ mới |
| Đính kèm tệp, nhập Excel theo mẫu, thư viện mẫu | **Có** (`files`, `excel_import`, 012) | Dùng lại; thêm mẫu Excel mới |
| Danh mục đối tác (NTP/NCC/ĐTC), số tài khoản, ngân hàng | **Chưa** | 013 mới |
| Quy trình duyệt cấu hình được (nhiều cấp, số ngày xử lý, quyền trả hồ sơ về cấp nào) | **Chưa** (mỗi bước đang cố định PM→TGĐ) | 013 mới: bộ máy duyệt dùng chung |
| Kế hoạch ký kết hợp đồng | **Chưa** | 014 |
| Hợp đồng/phụ lục thầu phụ, bảng đơn giá khối lượng, phương thức thanh toán, bảo hành | **Chưa** | 016 |
| Thanh toán (đội nhóm, NTP/NCC, chi phí BCH/PB, mua hàng tập trung, không hợp đồng) | **Chưa** | 017 |
| Quyết toán hợp đồng, bảo hành, bảo lãnh | **Đã làm ở 018** (B7 là quyết toán dự án, khác) | 018 |
| In Chấp thuận, Thông báo thanh toán, Biên bản quyết toán (Word); xuất Excel | **Đã làm ở 019** (mẫu Word tạm, chờ mẫu AZB) | 019 |
| Công thức tự lập `=[1]*0.07+[A]*0.05` trong bảng khối lượng | **Chưa** | 013 (bộ tính công thức an toàn, không dùng `eval`) |
| Vai trò: Giám sát, Thư ký, Chủ trì dự án, Giám đốc trung tâm, P. Mua hàng-Giao thầu/Thiết bị | **Một phần** (có QS, CHT, PM, TP, NV, KT, MH, TGĐ) | 013 thêm vai trò thiếu (xem mục 5) |

## 3. Chia việc (mỗi spec làm xong, test xanh mới sang spec sau)
| Số | Nội dung | Phụ thuộc |
|---|---|---|
| 013 | Nền: danh mục đối tác + tài khoản, danh mục lĩnh vực/loại hợp đồng/công việc/loại thanh toán, **bộ máy quy trình duyệt**, vai trò mới, bộ tính công thức và kiểm STT (nhập Excel bảng khối lượng dời sang 016) | 001–003 |
| 014 | Kế hoạch ký kết hợp đồng (KHKK): dòng đối tác dự kiến, giá trị ký và dự trù thanh toán, cập nhật bản mới, duyệt | 013 |
| 015 | Kế hoạch doanh thu chi phí (BCTC): doanh thu, chi phí, lợi nhuận, tỷ suất LN, duyệt; nối với Rev của B1 | 013, 004 |
| 016 | Hợp đồng và phụ lục thầu phụ: bảng đơn giá khối lượng (Phụ lục A), phương thức thanh toán, bảo hành, ủy quyền, tài liệu, duyệt | 014 |
| 017 | Thanh toán: đội nhóm, NTP/NCC, chi phí BCH/PB, mua hàng tập trung, không hợp đồng; bill khối lượng; tạm ứng, hoàn ứng; hạn mức vượt | 016 |
| 018 | Quyết toán hợp đồng: bill quyết toán, giữ lại bảo hành, bảo lãnh, ngày hết bảo hành | 017 |
| 019 | In và xuất: Chấp thuận HĐ/PLHĐ, Thông báo thanh toán, Thông báo + Biên bản quyết toán; báo cáo tài chính công trình | 014–018 |

## 4. Quy tắc nghiệp vụ cứng lấy từ sổ tay (mỗi quy tắc sẽ thành tiêu chí TC có test ở spec con)
1. Chỉ lập hợp đồng với đối tác **đã được duyệt trong KHKK**; chỉ lập phụ lục khi hợp đồng **đã duyệt xong**; chỉ lập thanh toán khi hợp đồng đã duyệt.
2. Hồ sơ đợt sau (thanh toán, quyết toán, cập nhật kế hoạch) **chỉ lập khi đợt trước duyệt xong**.
3. Người dùng chỉ sửa hồ sơ **do mình lập và chưa gửi duyệt**. Gửi duyệt xong thì khoá; muốn sửa phải bị trả về.
4. Giá trị thực hiện không vượt dự trù thanh toán trong KHKK hoặc BCTC.
5. Giá trị thanh toán không vượt giá trị hợp đồng quá ngưỡng: hợp đồng giao khoán, tổng HĐ+PL dưới 500 triệu thì ≤ +10%, từ 500 triệu thì ≤ +5%; hợp đồng NCC/NTP: dưới 1 tỷ ≤ +10%, từ 1 tỷ ≤ +5%. (Ngưỡng để cấu hình được, mặc định theo sổ tay; xem Q21.)
6. Bảng khối lượng thanh toán: **không xoá dòng**, giảm thì chèn dòng âm; "khối lượng hợp đồng" và "đơn giá" khoá, thành tiền = khối lượng thi công × đơn giá.
7. Đổi bảng đơn giá/bill thì phải bỏ chọn rồi chọn lại phụ lục A/bill để giá trị hợp đồng/thanh toán tính lại (ta làm **tự cập nhật** và báo người dùng, bớt lỗi thường gặp ở mục 14 sổ tay).
8. Số thứ tự dòng đúng định dạng, chỉ dùng dấu chấm; nhập Excel không dòng trống, đúng mẫu (hai dòng tiêu đề giữ nguyên, không thêm/xoá/đổi cột, thành tiền làm tròn, % thực hiện dạng thập phân).
9. Duyệt theo **quy trình** gồm các bước (bộ phận, cấp bậc, người duyệt, số ngày xử lý, được trả hồ sơ về cấp nào); duyệt từ "Việc chờ tôi" hoặc từ chính hồ sơ.
10. Mọi số tiền VND là số nguyên; làm tròn không thập phân.

## 5. Phân quyền
Ma trận sổ tay (trang 26) có 4 nhóm đơn vị: trung tâm thiết kế, công trường, phòng/ban, phòng mua hàng. Ta **không sao chép bảng**, mà ánh xạ vào hệ quyền hiện có (`can()`, QT làm mọi việc; vai trò gán theo dự án):
- Xem/Thêm/Sửa/In-Xuất/Gửi duyệt theo từng nhóm hồ sơ (KHKK, BCTC, HĐ-PL, Thanh toán, Quyết toán, Báo cáo).
- Điểm đặc thù cần giữ: **gửi duyệt KHKK và BCTC do CHT**; **gửi duyệt HĐ/thanh toán/quyết toán do QS**; hợp đồng đã duyệt **không sửa/xoá** (chỉ xem, in); Mua hàng tập trung chỉ nhóm mua hàng/thiết bị; báo cáo tài chính công trình chỉ chủ trì/giám đốc/CHT (cần `profit.view`).
- Vai trò mới đề xuất: **GS** (giám sát, chỉ xem và ký), **TK** (thư ký, chỉ xem), **CTDA** (chủ trì dự án). Giữ nguyên TP/NV theo phòng.
- Bảng quyền chi tiết viết ở `plan.md` của 013 sau khi lão đại duyệt spec này.

## 6. Giao diện (hướng, chi tiết ở từng spec con, qua cổng `truoc-khi-code-giao-dien.md`)
Thêm nhóm "Hợp đồng và thanh toán" ở thanh bên. Mọi hồ sơ cùng một khung: **đầu hồ sơ (số, ngày, trạng thái, quy trình) → thân (trường tự điền hiển thị khác trường nhập) → bảng chi tiết → tệp đính kèm → dòng thời gian duyệt**. Điểm nhấn duy nhất: dòng thời gian duyệt (ai đang giữ hồ sơ, còn mấy ngày). Dùng lại `moneyInput`, `confirmBox`, `rowMenu`, thẻ trạng thái; sáng/tối/375px như quy định.

## 7. Câu hỏi còn mở (có mặc định, không trả lời thì dùng mặc định)
- **Q19** Thứ tự làm: 013 → 014 → 016 → 017 → 018 → 015 → 019 (mặc định, vì thanh toán là phần giá trị nhất). Muốn làm BCTC (015) sớm hơn không?
- **Q20** Quy trình duyệt của AZB: cấp nào, bao nhiêu ngày? Mặc định: QT cấu hình được trong giao diện; hệ thống nạp sẵn 3 mẫu (công trường, cơ điện/thiết kế, phòng ban) để lão đại sửa.
- **Q21** Ngưỡng vượt giá trị hợp đồng (5% và 10%, mốc 500 triệu/1 tỷ): giữ như sổ tay hay AZB có mức khác? Mặc định: giữ, cấu hình được.
- **Q22** "Gói thầu" (Xây dựng/Cơ điện/Thiết kế) của sổ tay: AZB có chia gói không? Mặc định: không, dùng **dự án** làm đơn vị, thêm trường "loại gói" tuỳ chọn để lọc quy trình.
- **Q23** Dữ liệu cũ đang quản lý bằng Excel hay phần mềm khác có cần nhập vào không? Mặc định: không, bắt đầu từ dữ liệu mới.
- **Q24** In Word: dùng thư viện `python-docx` (cần cài, tải tệp nên phải được lão đại cho phép). Mặc định: hỏi lại khi làm 019.

## 8. Tiêu chí chấp nhận chung của mô-đun
- **TC-Q1** Không hồ sơ nào bị sửa sau khi gửi duyệt, trừ khi được trả về (kiểm bằng API, không chỉ ẩn nút).
- **TC-Q2** Hồ sơ đợt sau bị chặn khi đợt trước chưa duyệt xong, có thông báo nói rõ đợt nào đang chờ.
- **TC-Q3** Mọi số tính tự động (giá trị hợp đồng, thanh toán lũy kế, % bảo hành) khớp công thức, tính ở máy chủ, giao diện chỉ hiển thị.
- **TC-Q4** Người ngoài phạm vi dự án/phòng không thấy hồ sơ, kể cả qua API, danh sách, tìm kiếm, tải tệp.
- **TC-Q5** Xoá chỉ chuyển Thùng rác; hợp đồng đã duyệt không xoá được.
- **TC-Q6** Mỗi bước duyệt, trả hồ sơ, đổi giá trị đều có dòng nhật ký.
