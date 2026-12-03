# 021 – Thao tác nhiều dự án một lần (kiểu Bravo)

- Ngày lập: 03/12/2026 · Trạng thái: **đã duyệt 03/12/2026**; `plan.md` đã viết, chờ duyệt · Phụ thuộc: 002, 003–008, 010, 011
- Nguồn yêu cầu: lão đại (03/12/2026) gửi ảnh Bravo "Ngân sách cấp công trình" (danh sách gom nhóm theo công trình, có tổng tiền, bấm dấu cộng mở các dòng) và nói các bước B0–B7 nên làm một lần được nhiều dự án.
- Đã chốt với lão đại 03/12/2026: làm **ba việc** (mục 1), danh sách **nhóm theo dự án, thu gọn được**. **Không làm duyệt hàng loạt** (lão đại không chọn).

## 1. Mục tiêu và phạm vi
Hiện mọi màn B0–B7 chỉ làm việc với **một dự án đang chọn** ở thanh bên; muốn xem hay nhập cho dự án khác phải đổi dự án rồi làm lại. Spec này thêm ba việc:

| Việc | Tóm tắt |
|---|---|
| A. Xem gộp theo bước | Mỗi bước B0–B7 có chế độ **"Tất cả dự án"**: một danh sách nhóm theo dự án, có tổng, lọc được; bấm dòng thì vào đúng dự án, đúng màn. **Chỉ xem và lọc**, không sửa tại chỗ |
| B. Nhập thực tế nhiều dự án | B3: **một file Excel Bravo chứa nhiều dự án**, nhập một lần, hệ thống tách về từng dự án |
| C. Ghi nhận thủ công nhiều dự án | B3: **một màn nhập chi phí** có cột Dự án ngay trên mỗi dòng, không phải đổi dự án qua lại |

**Ngoài phạm vi:** duyệt/trả về hàng loạt; sửa dữ liệu bước khác ngay trong danh sách gộp; xuất Excel danh sách gộp; chốt kỳ nhiều dự án một lần (chốt kỳ là bước không đảo ngược, vẫn làm từng dự án).

## 2. Nguyên tắc chung (áp cho cả A, B, C)
1. **Quyền theo từng dự án, không nới ra.** Người dùng chỉ thấy/ghi ở dự án họ có vai trò (QT: mọi dự án, theo `can()`); màn nhiều dự án chỉ là cách gom, **không có quyền mới**. Dự án không đủ quyền thì máy chủ **không gửi** dữ liệu (không ẩn ở giao diện).
2. Bỏ dự án đã vào Thùng rác. Dự án đã đóng (`DONG`) vẫn hiện ở chế độ xem, nhưng B và C **không ghi** được vào dự án đã đóng.
3. Mọi quy tắc của dự án đơn **giữ nguyên khi ghi**: kỳ đã chốt khoá, ngày không ở tương lai, code phải là lá của Rev hiệu lực, nguồn tính chi phí theo từng dự án (006 mục 4), ánh xạ mã theo từng dự án. Mỗi dòng được kiểm theo **dự án của chính dòng đó**.
4. Nhật ký ghi theo từng dự án (người, lô, số dòng), không ghi gộp một dòng chung.

## 3. Việc A – Xem gộp theo bước
### 3.1 Cách vào
Trên mỗi trang bước B0–B7 và NCR có công tắc **"Dự án này | Tất cả dự án"**. Chọn "Tất cả dự án" thì phần thân trang đổi sang danh sách gộp; lựa chọn nhớ theo bước ở trình duyệt. Thanh bên giữ nguyên (đang chọn dự án nào vẫn hiện), bấm dòng trong danh sách thì **chọn dự án đó và mở lại đúng bước** ở chế độ "Dự án này".

### 3.2 Dòng nào hiện ở từng bước
| Bước | Dòng trong danh sách gộp | Tổng ở dòng nhóm (dự án) |
|---|---|---|
| B0 | hợp đồng và tình trạng bàn giao của dự án | giá trị hợp đồng |
| B1 | các bản ngân sách Rev (số Rev, trạng thái duyệt) | tổng ngân sách của Rev hiệu lực |
| B2 | phiên bản kế hoạch chi tiết (v1, v2…, trạng thái) | tổng kế hoạch của phiên bản hiệu lực |
| B3 | kỳ (mở/đã chốt) và tổng chi phí thực tế mỗi kỳ; có chế độ xem **từng dòng chi phí** | tổng chi phí thực tế (AC) |
| B4 | báo cáo kỳ mới nhất: mức Ổn/Chú ý/Vượt, và NCR mở/quá hạn | số NCR mở |
| B5 | phiếu đổi ngân sách (trạng thái, số tiền chênh) | tổng chênh của phiếu đã duyệt |
| B6 | phiên bản kế hoạch điều chỉnh | – |
| B7 | hồ sơ quyết toán, trạng thái đóng, lãi thực tế so kế hoạch | lãi thực tế |

Các cột chi tiết bám đúng màn B0–B7 hiện có; chốt cột cụ thể ở `plan.md`.

### 3.3 Hình thức (theo ảnh Bravo)
- **Dòng nhóm là dự án**: mã, tên, tổng tiền (chữ gọn, rê chuột ra số đầy đủ), số dòng con. Bấm dấu cộng/trừ hoặc cả dòng nhóm để mở/thu gọn; có nút **Mở hết / Thu hết**. Mặc định thu gọn.
- **Dòng con** theo bảng 3.2, bấm vào là vào dự án.
- Lọc: dự án (chọn nhiều), trạng thái, khoảng ngày/kỳ; dự án đã đóng bật/tắt. Có hộp tìm theo mã hoặc tên dự án.
- Sắp xếp dòng nhóm theo mã dự án; trong nhóm theo ngày giảm dần.
- Điện thoại 375px: dòng nhóm thành thẻ xếp dọc, dòng con nằm trong thẻ khi mở; nút bấm ≥ 44px.
- Trạng thái: đang tải, rỗng ("Chưa có dòng nào trong các dự án bạn xem được", gợi ý bỏ lọc), lỗi có nút thử lại.
- Danh sách lớn: phân trang/nạp dần theo **dự án** (không nạp hết dòng của mọi dự án một lúc); giới hạn con số cụ thể chốt ở `plan.md` sau khi đo.

## 4. Việc B – Nhập thực tế nhiều dự án (Excel Bravo)
Mở rộng bước 5 của 006 ("Nhập từ file Excel"), không thay thế: nhập một dự án vẫn như cũ.

1. Ở trang B3 có thêm lối **"Nhập Excel nhiều dự án"**. Chọn nguồn (Bravo) và tệp; hạn mức tệp như 006 (10 MB, 20.000 dòng cho **cả tệp**).
2. File phải có cột nhận dạng dự án (**cột Công trình** của Bravo). Hệ thống khớp với dự án theo **mã dự án, nếu không có thì tên** (bỏ khoảng trắng thừa, không phân biệt hoa thường). Cấu hình cột là phần lưu theo nguồn, bổ sung "cột dự án" (chờ file mẫu thật, Q4 của 000).
3. **Xem trước chưa ghi gì**, hiển thị **nhóm theo dự án** (cùng kiểu mục 3.3): mỗi dự án có số dòng, tổng tiền, số lỗi, số cảnh báo. Mở nhóm xem từng dòng.
4. Lỗi **chặn** theo 006 mục 5, cộng thêm lỗi riêng nhiều dự án:
   - dòng không khớp dự án nào ("Không tìm thấy dự án 'X'. Kiểm tra mã/tên công trình hoặc thêm dự án trước");
   - khớp **nhiều hơn một** dự án (tên trùng);
   - dự án khớp nhưng **người nhập không có quyền nhập** ở dự án đó, hoặc dự án đã đóng/vào Thùng rác;
   - các lỗi của 006 (mã ngoài cây, ngày ở kỳ đã chốt, ngày tương lai, số âm, trùng dòng…) được kiểm **theo dự án của dòng**.
5. **Ghi tất cả hoặc không ghi gì** cho **cả tệp** (mặc định, giữ đúng 006). Có lỗi ở bất kỳ dự án nào thì không ghi dự án nào; lão đại sửa file hoặc dùng nút **"Bỏ các dự án có lỗi"** (làm lại xem trước chỉ với dự án sạch) rồi xác nhận lại. *(Q21-1)*
6. Sau khi ghi: một **lô nhập chung** (tên tệp, mã băm, người, thời điểm) liên kết tới các lô con theo từng dự án; từng dự án thấy lô của mình ở lịch sử nhập B3 như hiện nay. Tệp gốc lưu một lần.
7. Cảnh báo cùng mã băm: nếu tệp (hoặc từng dự án trong đó) đã nhập, nói rõ dự án nào.

## 5. Việc C – Ghi nhận thủ công nhiều dự án
1. Ở B3 thêm màn **"Ghi nhận nhiều dự án"**: bảng nhập nhiều dòng; **mỗi dòng có ô chọn Dự án** (ô chọn có tìm kiếm; chỉ liệt kê dự án người dùng có quyền ghi chi phí và còn mở). Các cột còn lại như dòng chi phí ở 006 mục 3 (ngày, code, loại chứng từ, số chứng từ, đối tượng, số tiền, diễn giải).
2. Ô **Code** chỉ gợi ý code **của dự án đã chọn ở dòng đó** (lá của Rev hiệu lực); đổi dự án thì code bị xoá hoặc kiểm lại, không để code dự án này gắn sang dự án khác.
3. Nút "Sao chép dòng trên" và "Dùng lại dự án dòng trên" để nhập nhiều dòng cùng dự án cho nhanh. Số tiền tuân theo 006 (âm chỉ cho bút toán điều chỉnh).
4. Kiểm lỗi **tại từng dòng, trước khi lưu**, bằng tiếng Việt nêu cách sửa; **lưu tất cả hoặc không dòng nào** (một dòng lỗi thì không lưu dòng nào, lỗi hiện ngay dòng đó). *(Q21-1)*
5. Dòng lưu vào đúng dự án với nguồn "Nhập tay", trạng thái kiểm tra "Mới" như nhập tay hiện có; nhật ký ghi theo dự án.
6. Chống nhập trùng: dòng có cùng (dự án, nguồn, số chứng từ, code, ngày, số tiền) với dòng đã có thì cảnh báo trước khi lưu.
7. Tối đa **200 dòng một lần** (chốt ở `plan.md`); quá thì hướng dùng việc B (Excel).

## 6. Trường hợp phải kiểm (theo `lam-ky-truoc-khi-chot.md`)
| Trục | Phải có test hoặc lần thử thật |
|---|---|
| Vai trò | QT thấy/ghi mọi dự án; người chỉ ở 2 trong 5 dự án chỉ thấy 2 dự án và ghi vào đúng 2; vai chỉ xem không có nút nhập; vai theo phòng chỉ thấy mã của phòng mình ở dòng B3/B4 |
| Trạng thái dự án | Bàn giao, Lập ngân sách, Lập kế hoạch, Thực hiện: ghi theo điều kiện của từng trạng thái (chưa có Rev hiệu lực thì không có code để nhập); **Đã đóng** chỉ xem |
| Nguồn dữ liệu | Rev lập ở B1 **và Rev sinh từ B5**; kế hoạch v1 và v2+; kỳ đã chốt và đang mở; bản đã bỏ vào Thùng rác không hiện |
| Dữ liệu | Không dự án nào; một dự án; rất nhiều dự án (nạp dần); dự án chưa có hợp đồng/chưa có kỳ; số 0, số âm, số rất lớn; ngày tương lai; hai dự án trùng tên khi khớp Excel |
| Thứ tự thao tác | Giữa lúc xem trước thì người khác chốt kỳ của một dự án trong tệp (xác nhận phải kiểm lại và chặn); đổi dự án ở một dòng sau khi đã chọn code; hết phiên giữa chừng; nhập cùng tệp hai lần |
| Giao diện | Sáng, tối, 375px, rỗng, đang tải, lỗi |

## 7. Tiêu chí chấp nhận
| Mã | Tiêu chí | Test |
|---|---|---|
| TC1 | Danh sách gộp chỉ chứa dự án người dùng có quyền xem ở bước đó; QT thấy mọi dự án; dự án Thùng rác không hiện; không có quyền thì máy chủ không gửi số | `tests/test_021_cross_view.py` |
| TC2 | Mỗi bước B0–B7 trả đúng dòng và tổng ở dòng nhóm (Rev từ B1 và Rev từ B5, v1 và v2+, kỳ chốt/mở) | như trên |
| TC3 | Lọc theo dự án, trạng thái, khoảng ngày và tìm theo mã/tên cho kết quả đúng; phân trang theo dự án không lặp/không sót dự án | như trên |
| TC4 | Bấm dòng chọn đúng dự án và mở đúng bước | kiểm tay trình duyệt + `tests/js/cross-view.test.mjs` |
| TC5 | Nhập Excel nhiều dự án: xem trước nhóm theo dự án, **chưa ghi gì** cho đến khi xác nhận | `tests/test_021_cross_import.py` |
| TC6 | Dòng không khớp dự án, khớp nhiều dự án, không có quyền, dự án đã đóng: lỗi chặn nêu rõ; có lỗi ở một dự án thì không ghi dự án nào | như trên |
| TC7 | Mỗi dòng được kiểm theo dự án của chính nó (cùng một code hợp lệ ở dự án X, không hợp lệ ở dự án Y; kỳ chốt của X không chặn Y) | như trên |
| TC8 | Ghi xong: lô chung + lô con từng dự án, nhật ký từng dự án, tệp gốc lưu một lần; nhập lại cùng tệp báo trùng đúng dự án | như trên |
| TC9 | Ghi nhận nhiều dự án: dòng vào đúng dự án; code gợi ý đúng theo dự án; đổi dự án thì code không còn gắn sai; một dòng lỗi thì không lưu dòng nào | `tests/test_021_cross_manual.py` |
| TC10 | Quyền ghi ở từng dự án được kiểm lại **ở máy chủ** (giả mạo mã dự án không có quyền bị từ chối ở đúng dòng đó, cả lượt không ghi gì; ghi quyết định 03/12/2026); dự án đã đóng bị từ chối | như trên |
| TC11 | Giao diện danh sách gộp, màn nhập nhiều dự án: sáng, tối, 375px, rỗng/đang tải/lỗi, chữ mới có trong giao diện, không hộp thoại gốc | kiểm tay (`docs/kiem-tra-375px.md`) + `test_no_native_dialogs` |

## 8. Hướng dẫn cần viết
`docs/huong-dan/22-nhieu-du-an.md` (người dùng: xem gộp, nhập Excel nhiều dự án, ghi nhận nhiều dự án); bổ sung `06-nhap-excel` (cột dự án) và `10-b3`. Cập nhật `docs/quyet-dinh.md`, `specs/README.md`, `CLAUDE.md` khi duyệt/làm xong.

## 9. Câu hỏi còn mở
| Mã | Câu hỏi | Mặc định nếu chưa trả lời |
|---|---|---|
| Q21-1 | Khi nhiều dự án một lần mà **một dự án có lỗi**: chặn cả lô, hay cho ghi các dự án sạch và báo dự án lỗi? | Chặn cả lô (an toàn hơn, giữ đúng 006); có nút "Bỏ các dự án có lỗi" để làm lại nhanh |
| Q21-2 | File Bravo nhiều công trình có **cột nào** nhận dạng dự án, giá trị là mã hay tên? | Khớp theo mã dự án, không có thì theo tên; cần file mẫu thật để chốt cột |
| Q21-3 | Ai được dùng "Nhập Excel nhiều dự án" và "Ghi nhận nhiều dự án"? | Người có quyền nhập chi phí B3 ở **từng** dự án trong tệp/dòng, không thêm quyền mới |
| Q21-4 | Danh sách gộp có cần **xuất Excel** không? | Không (ngoài phạm vi); làm sau nếu cần |
