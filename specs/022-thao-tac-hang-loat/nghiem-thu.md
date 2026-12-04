# 022 – Nghiệm thu (04/12/2026)

Nhánh `claude/multi-project-operations-807b5b`, chờ lão đại xem lại rồi gộp. Bằng chứng là test tự động và lần thử trên app với CSDL thử riêng (cổng 8122, không phải CSDL thật).

| Mã | Kết quả | Bằng chứng |
|---|---|---|
| TC1 | Đạt | `test_022_actions.py` (hành động hiện theo `can()` từng dự án), `test_022_bulk_approve.py::test_tc1_*`, `test_022_bulk_close.py::test_tc1_*` (vai sai bị bỏ qua, dự án không thấy trả "Không tìm thấy dự án.") |
| TC2 | Đạt | `test_022_bulk_approve.py::test_tc2_*` (dòng đủ điều kiện được duyệt, dòng khác bỏ qua kèm lý do, nhật ký từng dự án, lô `bulk_operations`) |
| TC3 | Đạt | `test_022_bulk_approve.py` (trả lại thiếu lý do < 10 ký tự bị chặn, mọi dòng nhận cùng lý do) |
| TC4 | Đạt | `test_022_bulk_approve.py` (một dự án lỗi/xung đột không làm hỏng dự án khác); chạy thật ở chốt kỳ: B-05 xong, B-01 và B-02 bị bỏ qua vì chưa có Rev và KH chi tiết đã duyệt |
| TC5 | Đạt | `test_022_bulk_close.py` (precheck không ghi gì, kỳ chưa kết thúc / kỳ trước chưa chốt / dự án chưa chạy bị chặn, cảnh báo phải tick riêng từng dự án) |
| TC6 | Đạt | `test_022_bulk_close.py::test_tc6_*`, `test_022_bulk_approve.py` (thiếu hoặc sai số gõ lại → 422); trên app gõ sai số thì hộp báo "Gõ đúng số 3 để xác nhận." |
| TC7 | Đạt | `test_022_import.py` (xem trước không ghi, chỉ vào bản nháp, dự án không có bản nháp báo lỗi, một giao dịch, lô chung) |
| TC8 | Đạt (phần máy chủ) | Sửa trực tiếp đi qua API của màn một dự án (`test_022_actions.py`, `test_022_import.py`); khoá bản đã duyệt và kỳ chốt do dịch vụ giữ |
| TC9 | Đạt một phần | `test_022_static.py` (chữ có trong `texts.js`, không hộp thoại gốc, không `style=`, `?v=` đã tăng), `tests/js/cross-view.test.mjs`; đã xem hộp chốt kỳ ở sáng, tối, 375px (không tràn ngang) |

## Chưa kiểm (nói rõ)
- **PostgreSQL** chưa thử (chỉ SQLite); lô thao tác dùng giao dịch riêng từng dự án nên cần thử khi chuyển.
- **Dữ liệu thật** chưa dùng. Cột **Công trình** trong file Bravo thật (Q21-2) vẫn là giả định.
- **Hộp nhập Excel nhiều dự án B1/B2 (TD.5)** chưa mở bằng trình duyệt (đã có test máy chủ).
- **Hộp sửa B5 và B7, và lưu ở hộp sửa B1** chưa thao tác trong trình duyệt: CSDL thử không có cây mã chi phí.
- **Duyệt hàng loạt B5** chưa có test tích hợp đủ (cần dựng phiếu đổi ngân sách nặng); luật duyệt dùng lại hàm của B5.
- **Hộp xác nhận gõ lại số của B7** (đóng dự án) chỉ kiểm bằng test máy chủ và test Node, chưa bấm trên app.
- B1 "xác nhận của phòng" chỉ làm hàng loạt khi còn đúng một phòng thiếu; trường hợp nhiều phòng làm trong dự án.
- Bảng kiểm chốt kỳ có **cảnh báo thật** được kiểm trên app bằng dữ liệu máy chủ giả lập (chặn `fetch`), vì CSDL thử không có dòng chi phí; phần máy chủ có test thật.
- Chưa đo hiệu năng với hàng trăm dự án; một lô tối đa 100 dòng.

## Việc dọn
- Máy chủ thử cổng 8122 và CSDL thử nằm trong thư mục tạm của phiên (`scratchpad\s22`), không thuộc kho mã; tài khoản thử chỉ có ở đó. Hết phiên cứ để máy xoá, không đưa vào CSDL thật.
- `.claude/launch.json` đã trả về như trong kho.
