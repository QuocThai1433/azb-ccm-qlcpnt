# Hướng dẫn 18: Thanh toán

Ngày lập: 01/12/2026 · Spec 017 · Dành cho: QS, Chủ trì dự án, nhân viên, GS, TK (lập; QS, Chủ trì dự án, nhân viên gửi duyệt); Mua hàng (thanh toán mua hàng tập trung); các cấp duyệt; PM/SM, Tổng GĐ, kế toán (xem).

Menu: **Hợp đồng và thanh toán → Thanh toán** (chọn dự án ở thanh trên cùng trước). Có ba loại, chọn khi bấm **Lập thanh toán**:
- **Thầu phụ, NCC, đội nhóm**: có hợp đồng đã duyệt, hoặc **không có hợp đồng**.
- **Mua hàng tập trung**: chỉ người có vai trò Mua hàng.
- **Chi phí BCH**: chi phí của ban chỉ huy, theo người giữ quỹ.

## 1. Thanh toán có hợp đồng
**Lập:** chọn hợp đồng (chỉ hợp đồng **đã duyệt**; hợp đồng đang có một đợt chưa duyệt xong bị khoá kèm lý do), ngày, loại thanh toán, công việc, quy trình duyệt. Hệ thống tự điền **số thanh toán**, đối tác, loại hợp đồng, **yêu cầu thanh toán số** (1 rồi tăng dần), giá trị hợp đồng ban đầu, điều chỉnh theo **phụ lục đã duyệt** (gồm VAT).
**Đợt sau chỉ lập khi đợt trước đã duyệt xong.**

### Bảng khối lượng thanh toán (bill)
Ba cách có dòng:
1. **Tải bảng khối lượng**: đợt 1 lấy từ **bảng đơn giá của hợp đồng**; đợt sau lấy từ **bill đợt trước** (giữ khối lượng thi công lũy kế). Dòng tải bị **khoá**: chỉ sửa **khối lượng thi công**.
2. **Nhập từ Excel** (tải tệp mẫu): cho bill lần đầu; dòng nhập sửa được mọi cột.
3. **Thêm dòng** bằng tay (sửa được mọi cột).
- **Khối lượng thi công** nhập **lũy kế đến kỳ này**. Thành tiền = khối lượng thi công × đơn giá; dòng nhóm bằng tổng con; công thức tự áp như bảng đơn giá.
- **Không xoá được dòng của bill.** Muốn giảm, thêm một dòng có khối lượng thi công **âm** tương ứng.

### Các giá trị tự tính (theo STT sổ tay)
- 15 **Tổng giá trị khoán thi công** = Σ (khối lượng hợp đồng × đơn giá).
- 16 **Giá trị thực hiện đến kỳ này** = tổng thành tiền bill (hiện cả chưa VAT và gồm VAT theo thuế của hợp đồng).
- 17 **Giá trị tạm ứng**: để trống thì **đợt 1** lấy theo phương thức "Tạm ứng" của hợp đồng, đợt sau = 0; sửa tay được.
- 18 **Giá trị hoàn ứng**: để trống thì tự = min(số tạm ứng chưa hoàn, tỉ lệ tạm ứng × phần giá trị thực hiện tăng thêm trong kỳ); sửa tay được.
- 19 **Tổng GTTT đến kỳ này** = giá trị thực hiện gồm VAT + tổng tạm ứng − tổng hoàn ứng (đến kỳ này).
- 20 **Tổng GTTT đến kỳ trước** = mục 19 của đợt trước.
- 21 **Giá trị đề nghị thanh toán** = 19 − 20.
Giữ lại bảo hành **chưa trừ ở thanh toán**; làm ở quyết toán (spec 018).

### Hạn mức (chặn khi gửi duyệt, nêu rõ con số)
- **Giá trị thực hiện không vượt dự trù thanh toán** của đối tác trong kế hoạch ký kết đã duyệt.
- **Không vượt giá trị hợp đồng** (gồm VAT, kể cả phụ lục đã duyệt) quá hạn mức: hợp đồng giao khoán, tổng dưới 500 triệu +10%, từ 500 triệu +5%; hợp đồng khác, dưới 1 tỷ +10%, từ 1 tỷ +5%. Hợp đồng "theo thực tế thi công" không bị chặn mục này.

## 2. Thanh toán không có hợp đồng
Chọn **Thanh toán không có hợp đồng**, chọn đối tác; loại thanh toán tự là **04**. Bill nhập tay hoặc Excel. Không có thuế, tạm ứng, hạn mức hợp đồng. Đợt sau cùng đối tác lấy đợt trước làm "đến kỳ trước".

## 3. Mua hàng tập trung và chi phí BCH
Đầu hồ sơ: ngày, gói thầu, (BCH: **người giữ quỹ**), quy trình, ghi chú. **Đợt đầu** nhập **yêu cầu thanh toán số** và **Tổng GTTT đến kỳ trước (gồm VAT) theo số liệu kế toán**; từ đợt sau hai số này tự động. **Tổng GTTT kỳ này** = tổng các dòng; **đến kỳ này** = kỳ trước + kỳ này. Dòng: STT, Nội dung, Số tiền (gồm VAT), Ghi chú; nhập tay (xoá được dòng) hoặc từ Excel.

## 4. Gửi duyệt
1. **In Thông báo thanh toán** (spec 019), Chỉ huy trưởng và Giám sát ký, **QS đính kèm bản scan** (mục **Bản scan Thông báo thanh toán**; QS đính kèm được dù không phải người lập).
2. **Gửi duyệt**: chọn người duyệt từng bước. Hệ thống chặn và liệt kê nếu thiếu quy trình, bill, bản scan Thông báo, hoặc vượt hạn mức, hoặc đề nghị thanh toán âm. Hồ sơ hiện sẵn các điều kiện còn thiếu cho người có quyền gửi.
3. Gửi xong hồ sơ **bị khoá** (kể cả bill). Chỉ **sửa hồ sơ do mình lập** và chưa gửi. Bị trả về thì sửa và gửi lại; **đã duyệt thì không sửa, không xoá**.

## 5. Quyền
Xem: QS, CHT, PM/SM, TGĐ, GS, TK, CTDA, trưởng phòng, nhân viên, kế toán, mua hàng. Lập và sửa thanh toán có hợp đồng và chi phí BCH: QS, CHT, CTDA, GS, TK, trưởng phòng, nhân viên. Gửi duyệt và đính kèm bản scan Thông báo: QS, CTDA, nhân viên. Mua hàng tập trung: chỉ vai trò Mua hàng (lập, sửa, gửi duyệt).

## Dành cho lập trình viên
- Bảng `payments` (`kind` NTP/MH/BCH), `payment_lines` (migration `0019`). **Mọi tổng không lưu**: `payment.chain_values` tính theo chuỗi các đợt (cùng hợp đồng; hoặc đối tác khi không hợp đồng; MH theo gói thầu; BCH theo người giữ quỹ). Bill tái dùng `subcontract.amounts`.
- Cho quyết toán (018): `payment.last_approved_total(db, contract_id)`, `payment.values`, `payment.chain`.
- Hạn mức là hằng số `TOLERANCE_GK`, `TOLERANCE_OTHER` trong `services/payment.py`.
- Quyền: `payment.view`, `payment.edit`, `payment.submit`, `payment.mh`.
- Test: `tests/test_017_payment.py`; giao diện `pages/payments.js`, `pages/payment-detail.js`, `ui/payment-form.js`.
