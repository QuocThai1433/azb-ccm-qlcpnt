# Spec 020 – Bảng báo cáo tổng các dự án (trang chủ)

Ngày 01/12/2026. Lão đại yêu cầu; ba câu hỏi đã chốt cùng ngày: biểu đồ là **thanh so sánh**, tổng giá trị là **giá trị hợp đồng**, bấm dự án thì **chuyển sang trang Thông tin dự án**.

## 1. Mục tiêu
Trang chủ có thêm bảng một dòng một dự án để lãnh đạo nhìn nhanh toàn danh mục: mã, tên, tổng giá trị, bắt đầu, kết thúc, thời gian cập nhật, đánh giá tiến độ (biểu đồ). Bấm một dòng: chọn dự án đó và mở trang **Thông tin dự án** (các thông tin khai báo ban đầu).

## 2. Cột và nguồn dữ liệu
| Cột | Nguồn | Khi thiếu |
|---|---|---|
| Mã, Tên dự án | `projects.code`, `projects.name` | không thiếu |
| Tổng giá trị | `contracts.value` (VND chưa VAT, B0), chữ gọn `moneyWords`, rê chuột ra số đầy đủ | chưa khai hợp đồng: "Chưa có"; không có quyền `contract_value.view`: "—" (máy chủ không gửi số) |
| Bắt đầu, Kết thúc | `projects.start_date`, `end_date` (dd/mm/yyyy) | "—" |
| Cập nhật | ngày giờ **dời ngày hoàn thành dự kiến** gần nhất (dự án trễ): hệ thống tự ghi khi ai đó đổi ngày hoàn thành sang ngày muộn hơn, bắt buộc nhập lý do (≥ 10 ký tự), lưu ở `projects.end_moved_at/_from/_reason` (migration 0022). Rê chuột ra thấy ngày cũ và lý do. Sửa thông tin khác, dời sớm hơn: không tính (lão đại chốt phương án A, 02/12/2026) | chưa dời lần nào: "—" |
| Đánh giá tiến độ | xem mục 3 | xem mục 3 |

## 3. Đánh giá tiến độ (thanh so sánh)
Hai thanh ngang cùng thang 0–100 %, chữ kèm số để người mù màu vẫn đọc được:
1. **Thời gian**: `(hôm nay − bắt đầu) / (kết thúc − bắt đầu)`, chặn trong 0–100. Thiếu ngày hoặc kết thúc ≤ bắt đầu: "Chưa đủ ngày". Chưa bắt đầu: 0 % kèm "Chưa bắt đầu". Quá ngày kết thúc mà dự án chưa đóng (`DONG`): 100 % kèm "Quá hạn".
2. **Chi phí thực tế**: `AC luỹ kế / ngân sách (BAC)` ở báo cáo kỳ đã chốt mới nhất, có vạch đánh dấu **kế hoạch luỹ kế** `PV / BAC`. BAC = 0: "Ngân sách 0".
3. **Nhãn mức** Ổn / Chú ý / Vượt: dùng đúng `level_of()` của B4 trên tổng toàn dự án với ngưỡng đã lưu ở báo cáo (không đặt công thức mới).
4. Chưa có kỳ nào chốt: chỉ thanh thời gian, thanh chi phí ghi "Chưa có báo cáo". Người không có quyền `reports.view`, hoặc chỉ thấy mã của phòng mình (không phải toàn cây mã): không hiện thanh chi phí (tránh tính phần ngân sách của một phòng so với thời gian cả dự án), ghi "Xem ở B4".

## 4. Quyền và phạm vi
- Người dùng thấy dòng của dự án họ có vai trò; QT thấy mọi dự án. Bỏ dự án đã vào Thùng rác.
- Giá trị hợp đồng và số chi phí theo quyền riêng ở mục 2 và 3; không gửi ra giao diện rồi mới ẩn.
- API: `GET /api/dashboard/portfolio` → `{"projects": [...]}` sắp theo mã.

## 5. Giao diện
Bảng ngay dưới dải số liệu, trên thẻ dự án (thẻ giữ nguyên). Cột sắp xếp được: mã, tên, giá trị, bắt đầu, kết thúc, cập nhật. Dòng bấm được (cả bàn phím qua nút ở cột Mã). Điện thoại 375px: bảng cuộn ngang trong khung, cột Mã dính trái. Trạng thái: đang tải, rỗng, lỗi (có nút thử lại), chưa có số liệu.

## 6. Tiêu chí kiểm
| Mã | Tiêu chí | Test |
|---|---|---|
| TC1 | QT thấy mọi dự án chưa xoá, vai trò khác chỉ thấy dự án của mình | `test_020_portfolio.py` |
| TC2 | Tổng giá trị: có hợp đồng, chưa có hợp đồng, không có quyền xem giá trị (không lộ số) | như trên |
| TC3 | Thanh thời gian: chưa bắt đầu, đang chạy, quá hạn, thiếu ngày, kết thúc ≤ bắt đầu | như trên |
| TC4 | Thanh chi phí: chưa chốt kỳ, đã chốt (khớp `level_of`), BAC = 0, người chỉ thấy mã phòng mình | như trên |
| TC5 | Cập nhật chỉ có khi dời ngày hoàn thành muộn hơn (thiếu lý do thì 422); sửa tên, dời sớm hơn không làm xuất hiện | như trên |
| TC6 | Giao diện: sáng, tối, 375px, bấm dòng mở đúng dự án, lỗi tải có nút thử lại | kiểm tay bằng trình duyệt (01/12/2026, xem `docs/kiem-tra-375px.md`) |

## 7. Ngoài phạm vi
Lọc theo trạng thái, xuất Excel, khung chi tiết trượt (lão đại chọn chuyển trang). Có thể làm sau.
