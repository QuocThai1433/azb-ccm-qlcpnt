# Hướng dẫn 19: Quyết toán hợp đồng

Ngày lập: 01/12/2026 · Spec 018 · Dành cho: QS, Chủ trì dự án, nhân viên (lập; QS, Chủ trì dự án, nhân viên gửi duyệt); phòng CCM (đính kèm bản đã ký); các cấp duyệt.

Menu: **Hợp đồng và thanh toán → Quyết toán hợp đồng** (chọn dự án ở thanh trên cùng trước).

## 1. Khi nào lập được
Hợp đồng **đã duyệt**, có **ít nhất một đợt thanh toán** và **mọi đợt đã duyệt xong**. Mỗi hợp đồng chỉ có một hồ sơ quyết toán. Trong hộp **Lập quyết toán**, hợp đồng chưa đủ điều kiện bị khoá kèm lý do.

## 2. Lập hồ sơ
Chọn hợp đồng, ngày quyết toán, **ngày bắt đầu bảo hành** (ngày nghiệm thu bàn giao, bắt buộc để gửi duyệt), đại diện ký, ủy quyền (mặc định theo hợp đồng), tick **có bảo lãnh bảo hành** nếu có, quy trình duyệt.

## 3. Bảng khối lượng quyết toán
Bấm **Tải bảng khối lượng** để lấy các dòng của **đợt thanh toán cuối**. Dòng tải bị khoá, chỉ sửa **khối lượng quyết toán**; **không xoá được dòng** (muốn giảm thì thêm dòng khối lượng âm). Thêm dòng mới được.

## 4. Các giá trị tự tính
- Giá trị hợp đồng, giá trị các phụ lục đã duyệt, phát sinh tăng giảm (chưa VAT).
- **Giá trị quyết toán** chưa VAT và gồm VAT (theo thuế hợp đồng).
- **Trừ các đợt thanh toán trước** = tổng giá trị thanh toán đến đợt cuối (gồm tạm ứng chưa hoàn).
- **Giữ lại bảo hành** = % bảo hành của hợp đồng × giá trị quyết toán gồm VAT; **có bảo lãnh thì không giữ lại** và hiện **giá trị bảo lãnh**.
- **Ngày kết thúc bảo hành** = ngày bắt đầu + số tháng bảo hành của hợp đồng.
- **Số tiền phải thanh toán đợt này** = giá trị quyết toán gồm VAT − đã thanh toán − giữ lại.

## 5. Gửi duyệt
Hệ thống chặn và liệt kê nếu thiếu quy trình, bill, ngày bắt đầu bảo hành, còn đợt thanh toán chưa duyệt, hoặc **số tiền phải thanh toán âm** (đã trả nhiều hơn giá trị quyết toán: kiểm lại khối lượng). Gửi xong hồ sơ **bị khoá**; chỉ **sửa hồ sơ do mình lập**; bị trả về thì sửa và gửi lại từ bước đầu; đã duyệt thì không sửa, không xoá. Khi đã duyệt, **phòng CCM đính kèm bản quyết toán đã ký**.
In Thông báo quyết toán và Biên bản quyết toán: spec 019 (chưa làm).

## Dành cho lập trình viên
- Bảng `contract_settlements`, `contract_settlement_lines` (migration `0020`; khác `Settlement` của B7). Mọi tổng không lưu: `contract_settlement.values`. Tái dùng `payment._bill`, `payment.last_approved_total`, `subcontract.values/effective_value`.
- Dùng chung quyền `payment.view/edit/submit` và `contract.attach`; loại hồ sơ duyệt `QT`.
- Test: `tests/test_018_settlement.py`; giao diện `pages/settlements.js`, `pages/settlement-detail.js`, `ui/settlement-form.js`.
