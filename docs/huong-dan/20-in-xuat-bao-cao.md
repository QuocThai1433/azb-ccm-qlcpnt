# Hướng dẫn 20: In, xuất Excel và báo cáo hợp đồng

Ngày lập: 01/12/2026 · Spec 019 · Dành cho: mọi người xem được hồ sơ; báo cáo dành cho QS, PM/SM, Tổng GĐ, phòng CCM.

## 1. In Word
Trên trang hồ sơ, bấm nút **In …** thì trình duyệt tải tệp `.docx`:
- **Hợp đồng, phụ lục**: In phiếu chấp thuận (thông tin, phương thức thanh toán, bảng đơn giá, khối chữ ký).
- **Thanh toán thầu phụ, NCC, đội nhóm**: In thông báo thanh toán (giá trị thực hiện, tạm ứng, hoàn ứng, đề nghị thanh toán, bill). Chỉ huy trưởng và Giám sát ký, **QS đính kèm bản scan** rồi mới gửi duyệt (hướng dẫn 18).
- **Quyết toán**: In thông báo quyết toán và biên bản quyết toán.
Số liệu giống hệt màn hình. Mẫu hiện là bản trình bày chuẩn, **chưa phải mẫu chính thức của AZB**; khi có tệp mẫu sẽ chỉnh lại.

## 2. Xuất Excel
Nút **Xuất Excel** có ở hợp đồng (bảng đơn giá), thanh toán (bill, hoặc chi tiết mua hàng/BCH), quyết toán (bill). Kế hoạch ký kết xuất Excel như trước.

## 3. Báo cáo hợp đồng
Menu **Hợp đồng và thanh toán → Báo cáo hợp đồng** (chỉ hiện nếu có quyền xem lãi dự kiến ở ít nhất một dự án). Mỗi hợp đồng đã duyệt một dòng: giá trị hiệu lực (gồm VAT, cả phụ lục đã duyệt), đã thanh toán (đến đợt duyệt cuối), còn lại, giá trị và trạng thái quyết toán, giữ lại bảo hành, ngày hết bảo hành; dòng cuối là tổng cộng. Có nút **Xuất Excel**.
Báo cáo tài chính công trình đầy đủ (doanh thu, chi phí, lãi) chờ spec 015.

## Dành cho lập trình viên
- Word: `services/docx_min.py` (zipfile, không `python-docx`); nội dung mẫu: `services/qltc_print.py` (`contract_doc`, `payment_notice_doc`, `settlement_doc`). Excel: cùng tệp (`_sheet`, `*_xlsx`). Báo cáo: `contract_report`.
- Route chỉ đọc: `routes/qltc_print.py`; quyền `contract.view`, `payment.view`, `profit.view`; cờ menu `can_view_report` ở `/api/auth/me`.
- Test: `tests/test_019_print_export.py`.
