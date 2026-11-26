# 006 – B3: Ghi nhận thực tế

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Phụ thuộc: 005
- Mục tiêu: ghi **chi tiêu thật** và **khối lượng đã làm** theo code và theo kỳ; mỗi số có nguồn gốc rõ, được phòng liên quan kiểm tra, rồi QS chốt kỳ và kỳ bị khoá. Đây là "thực tế" để B4 so với kế hoạch.

## 1. Phạm vi
**Trong:** dòng chi phí thực tế (nhập tay, nhập Excel Bravo và Excel công trường), sản lượng thực hiện của đội, thầu phụ, nhà cung cấp, nghiệm thu thầu phụ, chấm công (tổng theo đội và ngày), kho (phiếu nhập, phiếu xuất, báo cáo kho hàng ngày), nguồn tính chi phí và bảng đối chiếu, kiểm tra của phòng, bút toán điều chỉnh, chốt kỳ.

**Ngoài:** kết nối trực tiếp CSDL Bravo, đối soát tự động, dữ liệu cá nhân của công nhân (họ tên, CCCD, lương cá nhân).

## 2. Kỳ
Kỳ theo R6: 14 ngày, tính từ ngày bắt đầu kỳ 1. Ngày phát sinh của dòng quyết định dòng thuộc kỳ nào (hệ thống tự suy, người dùng không chọn kỳ).
- Kỳ có hai trạng thái: `Mở` và `Đã chốt`. Chốt **tuần tự**: không chốt kỳ 3 khi kỳ 2 chưa chốt.
- Không nhập dòng có ngày ở tương lai. Mọi kỳ sau kỳ đã chốt cuối cùng đều nhận dữ liệu cho tới khi bị chốt.

## 3. Dòng chi phí thực tế
| Trường | Quy tắc |
|---|---|
| Ngày phát sinh | Bắt buộc, không ở tương lai |
| Code | Bắt buộc, là **lá của Rev hiệu lực hoặc con cháu của lá**. Mã đứng trên lá bị từ chối kèm "hãy chọn mã chi tiết hơn". Mã ngừng dùng bị từ chối |
| Loại chứng từ | Hoá đơn, Nghiệm thu thầu phụ, Chấm công, Phiếu xuất kho, Điều chỉnh, Khác |
| Số chứng từ | Bắt buộc với Hoá đơn, Nghiệm thu, Phiếu xuất kho |
| Đối tượng | Tên thầu phụ, nhà cung cấp hoặc đội (văn bản) |
| Số tiền (VND) | Số nguyên đồng. **Số âm chỉ cho bút toán điều chỉnh** |
| Diễn giải | Văn bản |
| Nguồn | Nhập tay, Bravo, Công trường (Excel), Xuất kho, Điều chỉnh |
| Trạng thái kiểm tra | Mới, Đã kiểm tra, Cần xem lại |
| Chấm công | Chỉ khi loại là Chấm công: có thêm "số công" (thập phân) theo đội và ngày |

## 4. Nguồn tính chi phí và đối chiếu
Cùng một khoản có thể đến từ hai nguồn (ví dụ vật tư vừa có trong Bravo vừa có phiếu xuất kho). Nếu cộng cả hai thì chi phí bị tính đôi. Vì vậy:
- Mỗi dự án có bảng **"Nguồn tính chi phí" theo code cấp 1**: tập hợp các nguồn được cộng vào chi phí thực tế (AC). Dòng thuộc nguồn **khác** được lưu và hiển thị với nhãn **"đối chiếu"**, **không** cộng vào AC.
- **Mặc định:** code 30 tính nguồn Xuất kho và Nhập tay (theo quyết định ngày 26/11/2026: vật tư ghi nhận khi xuất kho); mọi code khác tính nguồn Bravo và Nhập tay. Nguồn Công trường (Excel) mặc định là đối chiếu. Điều này cần lão đại xác nhận (Q15).
- Bút toán điều chỉnh **luôn được tính**.
- QT và PM/SM sửa được bảng; thay đổi chỉ áp dụng cho kỳ chưa chốt, kỳ đã chốt giữ nguyên (nhật ký ghi lại).
- **Bảng đối chiếu** theo code × kỳ: tổng từng nguồn, tổng được tính, chênh lệch giữa nguồn chính và các nguồn còn lại. Đây là cách phần mềm giải quyết việc team ghi Bravo là "dữ liệu kế toán để đối chiếu".

## 5. Nhập từ file Excel (Bravo, công trường, kho)
Cột chi tiết **chờ file mẫu (Q4)**. Quy trình (mỗi nguồn có một cấu hình cột đã lưu):
1. Chọn nguồn và tệp (chỉ `.xlsx`; tối đa 10 MB và 20.000 dòng; `.xlsm` có macro bị từ chối) → hệ thống đọc, **chưa ghi gì**.
2. Màn hình xem trước theo từng dòng với lỗi và cảnh báo bằng tiếng Việt nêu cách sửa.
3. **Lỗi (chặn):** mã không có trong cây và không có trong ánh xạ (kèm "Thêm vào ánh xạ"); ngày ở kỳ đã chốt (gợi ý bút toán điều chỉnh); ngày ở tương lai; số tiền âm khi không phải loại điều chỉnh; ô trống ở cột bắt buộc; dòng trùng với dòng đã có (khoá tự nhiên: nguồn + số chứng từ + code + ngày + số tiền).
4. **Cảnh báo (không chặn):** tệp có cùng mã băm đã nhập ngày …; nguồn chính của code chưa có lô nào trong kỳ này.
5. Chỉ xác nhận được khi hết lỗi. Ghi **tất cả hoặc không ghi gì**. Lưu **lô nhập** (tên tệp, mã băm, người, thời điểm, số dòng) và giữ tệp gốc để truy vết (R10).

## 6. Sản lượng, nghiệm thu, chấm công
- **Sản lượng:** ngày, code (cấp 3 trở xuống), đối tượng (đội, thầu phụ, nhà cung cấp), khối lượng ≥ 0 (3 chữ số thập phân), đơn vị, ghi chú. Chưa dùng để tính tiền; hiển thị trong báo cáo và để chuẩn bị cho EVM đợt sau.
- **Nghiệm thu thầu phụ:** là dòng chi phí loại Nghiệm thu, tệp biên bản đính kèm được.
- **Chấm công:** chỉ lưu **tổng theo đội và theo ngày** (số công, số tiền). Không có trường họ tên, CCCD, SĐT, lương cá nhân (000 mục 11).

## 7. Kho
- **Phiếu nhập, phiếu xuất:** ngày, vật tư (nút cấp 4), số lượng (thập phân 3 chữ số), đơn giá (VND), số phiếu, ghi chú. Phiếu xuất là phiếu dùng cho công trình.
- **Phiếu xuất sinh dòng chi phí** tự động: số tiền = số lượng × đơn giá (làm tròn đồng), nguồn Xuất kho, loại Phiếu xuất kho, code của vật tư. Sửa hay xoá phiếu xuất (khi kỳ còn mở) cập nhật dòng chi phí tương ứng. **Phiếu nhập không sinh chi phí**, chỉ làm tăng tồn.
- **Báo cáo kho hàng ngày:** theo ngày và theo vật tư: nhập, xuất, tồn (số lượng, tồn = nhập − xuất luỹ kế, có thể nhập "tồn đầu" làm một phiếu nhập). Xuất vượt tồn thì **cảnh báo, không chặn** (có thể phiếu nhập về sau). Đơn giá xuất chênh quá 20% so với đơn giá nhập gần nhất thì cảnh báo (đề xuất).
- Nhập qua biểu mẫu hoặc Excel (mục 5).

## 8. Kiểm tra của phòng
- Mỗi dòng chi phí gắn với code → phòng phụ trách (002). TP/NV của phòng đó bấm **Đã kiểm tra** hoặc **Cần xem lại** (lý do bắt buộc) cho dòng thuộc code của họ; có thao tác hàng loạt trên danh sách đã lọc.
- **Người nhập không tự kiểm dòng của mình.**
- "Cần xem lại": người nhập sửa (nếu kỳ còn mở), dòng về `Mới`.
- P.CCM kiểm tra được dòng của mọi code (tổng kiểm).
- Dòng `Mới` và `Cần xem lại` **vẫn được tính** vào AC nhưng báo cáo tách riêng cột "chưa kiểm tra" (Q8).

## 9. Bút toán điều chỉnh
- Sửa dòng ở kỳ đã chốt là **không được**. Cách đúng: bấm "Tạo bút toán điều chỉnh" trên dòng gốc, sinh dòng mới **ở kỳ đang mở** (ngày = ngày tạo), nguồn Điều chỉnh, số tiền có thể âm, **liên kết dòng gốc**, lý do bắt buộc (≥ 10 ký tự), luôn được tính.
- Điều chỉnh sang code khác: chọn "Chuyển sang code khác", hệ thống sinh **cặp** −X ở code cũ và +X ở code mới (tổng bằng 0).
- Dòng gốc của kỳ đã chốt không đổi.

## 10. Chốt kỳ
- QS chốt. Chỉ chốt được kỳ **đã kết thúc** (ngày hiện tại sau ngày cuối kỳ) và kỳ liền trước đã chốt.
- **Bảng kiểm trước khi chốt** hiện: số dòng và giá trị chưa kiểm tra, số dòng "Cần xem lại", lô nhập có cảnh báo, các code mà nguồn chính chưa có dữ liệu trong kỳ. Có cảnh báo thì QS phải tick "Tôi đã xem các cảnh báo", **không bị chặn** (Q8).
- **Khi chốt, trong cùng một giao dịch:** kỳ thành `Đã chốt`, sinh báo cáo kỳ (007) và mở NCR cần thiết. Nếu bước sinh báo cáo lỗi thì kỳ **không** bị chốt.
- Sau khi chốt: thêm, sửa, xoá dòng ngày thuộc kỳ đó đều bị từ chối. Không có mở lại kỳ (Q6).

## 11. Tiêu chí chấp nhận
- **TC1** Dòng thiếu ngày, code hoặc số tiền bị từ chối; ngày ở tương lai bị từ chối; mã đứng trên lá của Rev, mã ngừng dùng bị từ chối với thông báo nêu cách sửa.
- **TC2** Kỳ tự suy từ ngày: kỳ 1 bắt đầu 01/12/2025 (thứ Hai là điều kiện hợp lệ ở 002), dòng ngày 14/12/2025 thuộc kỳ 1 và dòng ngày 15/12/2025 thuộc kỳ 2.
- **TC3** Thêm, sửa, xoá dòng thuộc kỳ đã chốt bị từ chối, thông báo gợi ý bút toán điều chỉnh.
- **TC4** Số tiền âm bị từ chối với dòng thường, chỉ nhận với bút toán điều chỉnh.
- **TC5** Phiếu xuất kho 100 × 1.250.000 sinh đúng một dòng chi phí 125.000.000, nguồn Xuất kho, loại Phiếu xuất kho, gắn code của vật tư; sửa số lượng phiếu khi kỳ còn mở cập nhật dòng; phiếu nhập không sinh chi phí; sửa phiếu xuất của kỳ đã chốt bị từ chối.
- **TC6** Tồn = nhập − xuất luỹ kế, báo cáo kho ngày đúng; xuất vượt tồn cảnh báo nhưng vẫn lưu được; đơn giá xuất lệch hơn 20% cảnh báo.
- **TC7** Mặc định code 30 chỉ tính nguồn Xuất kho và Nhập tay: dòng Bravo ở code 30 được lưu, có nhãn "đối chiếu", **không cộng** vào AC; code 40 tính nguồn Bravo. Đổi bảng nguồn tính áp dụng cho kỳ chưa chốt, kỳ đã chốt giữ nguyên.
- **TC8** Bảng đối chiếu cho đúng tổng từng nguồn, tổng được tính và chênh lệch theo code × kỳ (kiểm bằng dữ liệu có ba nguồn).
- **TC9** Tệp sai định dạng (`.xls`, `.xlsm`, đổi đuôi), quá 10 MB hoặc quá 20.000 dòng bị từ chối và nêu cách xử lý.
- **TC10** Nhập Excel có dòng lỗi: không ghi gì, báo đủ lỗi theo dòng; sửa hết thì ghi tất cả; lô nhập có tên tệp, mã băm, người, thời điểm, số dòng; tệp gốc được lưu.
- **TC11** Nhập lại tệp cùng mã băm: cảnh báo. Dòng trùng khoá tự nhiên với dòng đã có bị báo trùng, không ghi hai lần.
- **TC12** Dòng Excel có ngày thuộc kỳ đã chốt báo lỗi kèm gợi ý bút toán điều chỉnh; mã nguồn chưa ánh xạ báo lỗi kèm "Thêm vào ánh xạ".
- **TC13** Sản lượng: khối lượng ≥ 0, đúng 3 chữ số thập phân, mã từ cấp 3 trở xuống; tổng theo hạng mục và đối tượng đúng.
- **TC14** Chấm công không có trường họ tên, CCCD, SĐT, lương cá nhân; chỉ nhận số công và số tiền theo đội và ngày.
- **TC15** TP/NV của P.VT kiểm được dòng code 30, không kiểm được dòng code 40; người nhập không tự kiểm dòng của mình; "Cần xem lại" bắt buộc lý do; sửa dòng đưa về `Mới`; P.CCM kiểm được mọi code.
- **TC16** Dòng chưa kiểm tra nằm trong AC và hiện ở cột riêng; thao tác kiểm hàng loạt chỉ tác động dòng người đó có quyền.
- **TC17** Bút toán điều chỉnh từ dòng ở kỳ đã chốt sinh dòng ở kỳ đang mở, liên kết dòng gốc, lý do bắt buộc, được tính; "chuyển sang code khác" sinh cặp tổng bằng 0; dòng gốc không đổi.
- **TC18** Không chốt được kỳ chưa kết thúc, không chốt nhảy kỳ; bảng kiểm trước chốt hiện đúng số dòng và giá trị chưa kiểm tra; có cảnh báo thì cần tick mới chốt.
- **TC19** Chốt kỳ sinh báo cáo kỳ trong cùng giao dịch; giả lập lỗi khi sinh báo cáo thì kỳ vẫn `Mở` và không có báo cáo dở dang.
- **TC20** Chỉ QS chốt kỳ; CT chỉ nhập cho code được gán; KT, MH, CHT nhập theo quyền; người không có quyền nhận 403 (kế thừa TC-G3).
- **TC21** Mọi thao tác nhập, sửa, kiểm, điều chỉnh, chốt đều có nhật ký (TC-G8).
- **TC22** Hai người cùng sửa một dòng: người lưu sau nhận thông báo xung đột (TC-G12).
- **TC23** Nhập tệp 20.000 dòng xong bước xem trước trong ≤ 30 giây và ghi trong ≤ 60 giây (đề xuất, Q13).

## 12. Hướng dẫn cần viết
Kế toán/Mua hàng: nhập tay và nhập file Bravo, đọc lỗi từng dòng. Công trường: sản lượng, kho, chấm công. Phòng: kiểm tra dòng. QS: chốt kỳ, bảng kiểm, bút toán điều chỉnh, bảng nguồn tính chi phí. Mẫu Excel từng nguồn.

## 13. Câu hỏi còn mở riêng của tính năng
Q4 (file mẫu), Q6 (mở lại kỳ), Q8 (dòng chưa kiểm tra), Q13 (quy mô), **Q15** (nguồn chính của các code ngoài 30 là Bravo hay Excel công trường) ở 000 mục 14.
