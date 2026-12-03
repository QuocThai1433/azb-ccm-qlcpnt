# Nghiệm thu spec 021 (03/12/2026)

Đối chiếu từng tiêu chí với test và lần thử thật (CSDL tạm 27 dự án, trình duyệt trong app, tài khoản QT).

| TC | Kết quả | Bằng chứng |
|---|---|---|
| TC1 | Đạt | `tests/test_021_cross_view.py` (QT, vai theo dự án, không có vai, Thùng rác, dự án đóng, bước lạ) |
| TC2 | Đạt | cùng file: B0–B7, Rev từ B5, kỳ chốt/mở, phạm vi phòng không thấy tổng |
| TC3 | Đạt | lọc và phân trang theo dự án không lặp, không sót; một dự án lỗi không sập trang |
| TC4 | Đạt | `tests/js/cross-view.test.mjs` + thử tay: bấm dòng chọn dự án và mở đúng bước |
| TC5 | Đạt | `tests/test_021_cross_import.py::test_tc5_*`; thử tay xem trước nhóm theo dự án |
| TC6 | Đạt | `test_tc6_*`, `test_tc5_unmatched_*`, `test_tc5_duplicate_name_*`; nút "Bỏ N dự án có lỗi" thử tay |
| TC7 | Đạt | `test_tc6_period_closed_in_x_does_not_block_y`, `test_tc7_*` |
| TC8 | Đạt | `test_tc8_*`: lô chung, lô con, nhật ký từng dự án, tệp gốc một lần, rollback giữa chừng, cảnh báo nhập lại |
| TC9 | Đạt | `tests/test_021_cross_manual.py::test_tc9_*`; thử tay: đổi dự án thì mã chi phí về trống |
| TC10 | Đạt, **khác chữ spec** | kiểm ở máy chủ từng dòng; lỗi báo tại dòng (422, không ghi gì) thay vì 403 cả lượt, đã ghi `docs/quyet-dinh.md` 03/12/2026 |
| TC11 | Đạt một phần | sáng, tối, 375px đã chụp và không tràn ngang; trạng thái rỗng/lỗi của danh sách gộp đã ép thử; **chưa** thử bằng điện thoại thật |

Chưa kiểm: PostgreSQL; file Bravo thật (Q21-2); danh sách gộp với 50+ dự án nhiều dòng; bàn phím đầy đủ trong lưới nhập 200 dòng.
