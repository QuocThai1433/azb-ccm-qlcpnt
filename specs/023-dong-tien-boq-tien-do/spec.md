# Spec 023 – Kế hoạch dòng tiền từ BOQ và tiến độ tổng

Ngày 04/12/2026. **Bản nháp, chờ lão đại duyệt** (quy trình `specs/README.md`: spec → plan → tasks → code). Nguồn: đề xuất của phòng CCM trao đổi ngày 04/12/2026; ba câu hỏi đã chốt cùng ngày (mục 2).

## 1. Mục tiêu
Một **file Excel mẫu duy nhất** gồm hai sheet: **BOQ** (có vùng giá bán cho chủ đầu tư và vùng ngân sách) và **Tiến độ tổng** (chia theo hạng mục). Nhập file vào dự án thì hệ thống ra **kế hoạch dòng tiền theo tuần**: tiền thu (từ vùng CĐT) và tiền chi (từ vùng ngân sách), kèm luỹ kế. Mục đích là biết dòng tiền theo thời gian, **không cần chi tiết từng công việc của BOQ**; chỉ cần mỗi hạng mục có khoảng thời gian (bắt đầu, kết thúc) từ tiến độ.

## 2. Quyết định đã chốt (04/12/2026)
| # | Câu hỏi | Chốt |
|---|---|---|
| 1 | Tiến độ tổng chia theo gì? | **Theo hạng mục** (mỗi hạng mục một khoảng thời gian) |
| 2 | Cách chia tiền theo thời gian? | **Đường cong chữ S**, ra kế hoạch **theo tuần** |
| 3 | Điều kiện thanh toán? | **Chưa bao gồm**: thu và chi ở đây là theo tiến độ thực hiện, chưa lệch theo tạm ứng, giữ lại bảo hành, hạn thanh toán |

## 3. File mẫu và cách nối
- **Sheet BOQ**: mỗi dòng một công việc của BOQ, có cột *Mã hạng mục* (nhóm cha của dòng, dùng làm khoá nối), tên, đơn vị, khối lượng, **vùng CĐT** (đơn giá, thành tiền thu) và **vùng ngân sách** (đơn giá, thành tiền chi). Thành tiền = khối lượng × đơn giá, làm tròn đồng (kế thừa TC3 của 003; dòng sai thì báo lỗi theo dòng).
- **Cột tuỳ chọn *Mã định mức* ở sheet BOQ (bổ sung 04/12/2026, lão đại chọn "kiểm và hiển thị"; chị CCM báo BOQ có mã định mức của các mục):** giá trị là `NORM_CODE` của định mức nội bộ AZB (spec 024, bảng `norms`). Có cột hay không cũng nhập được. Mã có trong bảng `norms` thì dòng BOQ hiện kèm **tên công tác, bộ môn, đơn vị của định mức** và nút Xem mở trang Định mức; mã không có trong `norms` (kể cả khi bảng `norms` còn trống) là **cảnh báo theo dòng, không chặn** (cùng tinh thần TC7); khác hoa thường thì vẫn khớp, và lưu theo mã gốc của định mức. **Kế thừa (lão đại duyệt 04/12/2026, theo ý chị CCM "khi kế thừa kéo dữ liệu"):** dòng BOQ có mã định mức hợp lệ mà để trống *Nội dung* hoặc *ĐVT* thì lấy *Mô tả công tác* và *Đơn vị* của định mức; ô đã điền **giữ nguyên, không ghi đè**; dòng bỏ trống Nội dung mà không có mã hợp lệ vẫn là lỗi dòng. Dòng BOQ hiện thêm số vật tư, nhân công, máy của công thức định mức. Vẫn **không** dùng định mức để tính tiền (định mức chưa có giá), không đổi cách chia tuần.
- **Sheet Tiến độ tổng**: mỗi dòng một hạng mục: *Mã hạng mục*, tên, ngày bắt đầu, ngày kết thúc.
- **Khoá nối** là *Mã hạng mục*. Tổng thu và tổng chi của hạng mục là tổng các dòng BOQ cùng mã. Dòng BOQ không có hạng mục trong tiến độ, hoặc hạng mục có tiến độ nhưng không có dòng BOQ, là **lỗi báo đủ theo dòng, không ghi gì** (như TC12 của 003).
- Ngày kết thúc phải ≥ ngày bắt đầu; ngày trống hoặc sai định dạng là lỗi dòng.

## 4. Cách tính
- **Tuần** từ thứ Hai đến Chủ nhật (như 005). Lịch chạy từ tuần chứa ngày bắt đầu sớm nhất đến tuần chứa ngày kết thúc muộn nhất của các hạng mục.
- Mỗi hạng mục có tổng tiền `T` (thu hoặc chi riêng) và khoảng ngày `[b, k]`, `D` = số ngày. **Tỉ lệ luỹ kế** theo đường cong S đối xứng `F(x) = 3x² − 2x³` với `x` = (số ngày đã qua)/`D`, chặn 0–1. Tiền của một tuần = `T × (F(x cuối tuần) − F(x đầu tuần))`, tính theo phần tuần nằm trong `[b, k]`.
- **Làm tròn đồng:** tiền luỹ kế tới mỗi mốc được làm tròn xuống, tuần cuối nhận phần còn lại (phần dư đồng dồn vào tuần cuối), nên tổng các tuần luôn bằng đúng `T` (kế thừa TC-G6 và TC3 của 005). Tính bằng số nguyên, không dùng số thực. Hạng mục chỉ nằm trong một tuần thì cả `T` vào tuần đó.
- Thu và chi của cùng hạng mục dùng **cùng lịch** (cùng `[b, k]` và cùng đường cong). Dòng tiền thuần của tuần = thu − chi; luỹ kế cộng dồn.
- Xem theo tuần, kỳ (2 tuần) hoặc tháng; một tuần tính vào tháng chứa ngày thứ Hai (như 005). Tổng theo kỳ, tháng luôn bằng tổng theo tuần.

## 5. Phiên bản, quyền, đối chiếu
- **Không sửa đè**: nhập lại file là tạo phiên bản mới; bản cũ giữ trong lịch sử (nguyên tắc cốt lõi). Bản được dùng để xem là bản mới nhất.
- Đối chiếu, **cảnh báo không chặn**: tổng thu so với giá trị hợp đồng (B0); tổng chi so với ngân sách Rev đang hiệu lực (B1). Ghi rõ số chênh.
- Đợt này **không ghi vào B1/B2**: đây là báo cáo kế hoạch dòng tiền riêng, không đổi ngân sách hay kế hoạch tuần theo mã chi phí đã duyệt.
- Quyền (bảng ở 000 mục 7; QT làm được mọi việc): khoá `cashflow.edit` (nhập file, xoá bản) là QS và PM/SM; khoá `cashflow.view` (xem) là QS, PM/SM, TGĐ, TP/NV của P.CCM. Kế hoạch này là số toàn dự án, BOQ không gắn mã chi phí nên không lọc theo phòng được: người chỉ thấy mã chi phí của phòng mình (CHT, TP/NV ngoài P.CCM) và DT **không** xem được (máy chủ trả 403, không gửi số).

## 6. Giao diện (mô tả, chi tiết ở plan)
Mục **Dòng tiền** trong dự án: đầu trang là một **hero** nêu *vốn phải ứng trước cao nhất* (giá trị thấp nhất của dòng tiền thuần luỹ kế, kèm tuần xảy ra), một dải số (tổng thu, tổng chi, chênh, tuần chi cao nhất), nút tải file mẫu, nút nhập file (báo lỗi theo dòng), nút **Xuất Excel** (thu, chi, thuần, luỹ kế theo tuần), biểu đồ cột thu/chi theo tuần kèm đường luỹ kế (theo `ui-ux-chart`, `dataviz`), bảng tuần/kỳ/tháng, danh sách phiên bản. Dùng lại thành phần có sẵn (hộp nhập Excel, bảng, biểu đồ); đủ trạng thái đang tải, rỗng, lỗi; kiểm sáng, tối, 375px.

## 7. Tiêu chí kiểm
| Mã | Tiêu chí | Test |
|---|---|---|
| TC1 | Một hạng mục 100.000.000 trong 3 tuần đủ ngày: tổng các tuần bằng đúng 100.000.000, tuần đầu < tuần giữa > tuần cuối (hình S) | `test_023_cashflow.py` |
| TC2 | Hạng mục trong đúng một tuần: cả số tiền vào tuần đó; hạng mục bắt đầu giữa tuần: chỉ tính phần ngày nằm trong khoảng | như trên |
| TC3 | Phần dư đồng dồn vào tuần cuối; tổng tuần, kỳ, tháng bằng nhau | như trên |
| TC4 | Thu lấy vùng CĐT, chi lấy vùng ngân sách; dòng tiền thuần và luỹ kế đúng | như trên |
| TC5 | File sai: mã hạng mục lạ, hạng mục thiếu BOQ, ngày trống hoặc kết thúc < bắt đầu, sai thành tiền: không ghi gì, báo đủ lỗi theo dòng | như trên |
| TC6 | Nhập lại file tạo phiên bản mới, bản cũ còn nguyên | như trên |
| TC7 | Tổng thu lệch hợp đồng, tổng chi lệch Rev: cảnh báo nêu số chênh nhưng vẫn lưu | như trên |
| TC8 | Quyền: chỉ QS, PM/SM (và QT) nhập được; xem cần `cashflow.view`; người chỉ thấy mã phòng mình, DT và người ngoài dự án không nhận số (403, người ngoài dự án 404) | như trên |
| TC9 | Dự án chưa có hợp đồng hoặc chưa có Rev: vẫn nhập được, đối chiếu hiện "Chưa có để đối chiếu" | như trên |
| TC11 | Cột *Mã định mức* tuỳ chọn: file có hoặc không có cột đều nhập được; mã hợp lệ được lưu theo mã gốc của `norms` (nhập `bt.cv.m300-b` lưu `BT.CV.M300-B`) | `test_023_norm_code.py` |
| TC12 | Mã không có trong `norms`: cảnh báo nêu dòng và mã, vẫn nhập được; mã dài quá 40 ký tự là lỗi dòng | như trên |
| TC13 | API đọc trả danh sách dòng BOQ kèm tên công tác, bộ môn, đơn vị của định mức (dòng không có mã hoặc mã lạ thì để trống); người chỉ có `cashflow.view` vẫn thấy thông tin này | như trên |
| TC15 | Dòng có mã định mức hợp lệ mà bỏ trống Nội dung/ĐVT: lấy từ định mức, ô đã điền giữ nguyên; xem trước báo số dòng kế thừa (`summary.from_norm`) | như trên |
| TC16 | Nội dung trống mà mã định mức trống hoặc không có trong `norms`: vẫn là lỗi dòng; API trả số vật tư, nhân công, máy của công thức | như trên |
| TC14 | Giao diện: bảng "Dòng BOQ và mã định mức" sáng, tối, 375px; nút Xem chỉ hiện với người có `qltc.view` | kiểm tay bằng trình duyệt |
| TC10 | Giao diện: sáng, tối, 375px, trạng thái rỗng và lỗi, không tràn ngang | kiểm tay bằng trình duyệt |

## 8. Câu hỏi còn mở (có mặc định, cứ làm theo mặc định nếu chưa trả lời)
- **Q23-1:** Đường cong `3x² − 2x³` (đỉnh ở giữa) có hợp không, hay cần lệch về đầu/cuối, hay mỗi hạng mục chọn một kiểu? *Mặc định: đối xứng, một kiểu cho mọi hạng mục.*
- **Q23-2:** Thu có cùng lịch với chi không (ví dụ doanh thu ghi nhận lệch sau thi công)? *Mặc định: cùng lịch.*
- **Q23-3:** Hạng mục cha, con trong tiến độ có lồng nhau không, hay chỉ một cấp? *Mặc định: một cấp.*
- **Q23-4:** Có muốn **đổ kế hoạch chi vào B2** (theo code lá) để khỏi nhập hai lần không? Việc này cần thêm cột *Mã code chi phí* ở vùng ngân sách và đổi B2, nên để spec sau. *Mặc định: không.*
- **Q23-5:** Ai là người nhập file ở phòng CCM (xem mục 5)?

## 9. Ngoài phạm vi
Điều kiện thanh toán (tạm ứng, giữ lại, hạn thanh toán, độ trễ thu), tiến độ chi tiết từng công việc, tự đồng bộ từ phần mềm lập tiến độ, đổ vào B1/B2, nhiều hợp đồng, ngoại tệ.

## 10. Hướng dẫn cần viết
`docs/huong-dan/23-ke-hoach-dong-tien.md` (cách điền file mẫu, đọc biểu đồ, xử lý lỗi nhập); sửa `docs/huong-dan/01` mục menu nếu thêm mục mới.
