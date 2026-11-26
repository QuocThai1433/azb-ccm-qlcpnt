# 008 – B6 (tối giản): điều chỉnh kế hoạch chi tiết

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026** · Phụ thuộc: 005, 007
- Quyết định: lão đại chọn đưa B6 bản tối giản vào đợt 1 ngày 26/11/2026, vì KH chi tiết đã duyệt bị khoá (R5) nên không có B6 thì người dùng không sửa được kế hoạch khi tiến độ lệch.
- Mục tiêu: khi báo cáo cho mức CHÚ Ý (nhánh ⑥) hoặc tiến độ thay đổi, tạo **phiên bản KH chi tiết mới** (v2, v3…) chia lại tiền giữa các tuần, **tổng ngân sách mỗi code giữ nguyên**, PM/SM duyệt.

## 1. Phạm vi
**Trong:** tạo phiên bản mới từ phiên bản hiệu lực, sửa các tuần còn sửa được, so sánh hai phiên bản, duyệt PM/SM, hiệu lực từ lúc duyệt.

**Ngoài:** đổi tổng ngân sách của code (đó là B5, đợt sau), sửa phiên bản đã duyệt tại chỗ.

## 2. Điều kiện và cách tạo
- Chỉ khi dự án ở `THUC_HIEN` và **không có phiên bản KH chi tiết nào đang `Nháp` hoặc `Chờ PM/SM`**.
- Lối vào: nút "Chỉnh kế hoạch chi tiết" ở báo cáo (007) khi mức CHÚ Ý, hoặc từ màn hình KH chi tiết (005).
- Người dùng nhập **lý do chỉnh** (≥ 20 ký tự) và có thể gắn kỳ, báo cáo hay NCR liên quan.
- Hệ thống **sao chép** phiên bản hiệu lực (lưới và kế hoạch cung ứng) thành `Nháp` v(N+1).

## 3. Quy tắc sửa
- **Tuần thuộc kỳ đã chốt bị khoá**, giữ nguyên số của phiên bản cũ. Chỉ sửa được tuần thuộc kỳ chưa chốt (kể cả kỳ đang diễn ra) và các kỳ sau. Lý do: báo cáo kỳ đã chốt luôn truy lại được đúng kế hoạch đã dùng.
- Với mỗi lá, **tổng các tuần phải bằng đúng ngân sách lá trong Rev hiệu lực**. Vì phần đã khoá cố định nên người sửa thực chất chia lại phần ngân sách còn lại cho các tuần còn sửa được. Giao diện hiện sẵn "Còn phân bổ được" của từng lá.
- Công cụ phân bổ như 005 mục 3, thêm một lệnh "Dồn phần chưa chi sang các tuần sau" (chia đều phần chưa phân bổ cho các tuần còn sửa được, phần dư đồng dồn vào tuần cuối).
- Không đổi được ngân sách của lá. Muốn đổi thì đó là việc của B5; giao diện nói rõ như vậy khi người dùng cố sửa tổng.
- Kế hoạch cung ứng sửa được cho tuần từ kỳ chưa chốt trở đi.

## 4. So sánh và duyệt
- Màn hình **so sánh v cũ và v mới**: ô nào đổi được tô màu, hiện chênh lệch từng tuần và từng lá, tổng vẫn bằng nhau.
- Trạng thái: `Nháp` → `Chờ PM/SM` → `Đã duyệt` hoặc `Từ chối` (lý do ≥ 10 ký tự, về `Nháp`). Người lập không tự duyệt bản do mình gửi (như 005 mục 5).
- **Khi duyệt:** v(N+1) có hiệu lực từ thời điểm duyệt; v(N) giữ nguyên, xem lại được; báo cáo kỳ đã chốt vẫn trỏ phiên bản cũ; báo cáo tạm tính và các kỳ chốt sau dùng phiên bản hiệu lực mới.
- Phiên bản `Nháp` bị bỏ thì xoá mềm (thùng rác), phiên bản đã duyệt không xoá được.

## 5. Tiêu chí chấp nhận
- **TC1** Không tạo được phiên bản mới khi dự án chưa ở `THUC_HIEN` hoặc khi đang có phiên bản `Nháp` hay `Chờ PM/SM`; thông báo nêu rõ lý do.
- **TC2** Tạo phiên bản mới yêu cầu lý do ≥ 20 ký tự; phiên bản mới là bản sao đúng của phiên bản hiệu lực (lưới và cung ứng).
- **TC3** Ô thuộc tuần của kỳ đã chốt không sửa được (kể cả QT); ô thuộc kỳ chưa chốt sửa được.
- **TC4** Gửi duyệt khi một lá lệch dù 1 đồng so với ngân sách lá bị chặn, liệt kê lá lệch; "Còn phân bổ được" của mỗi lá hiện đúng.
- **TC5** "Dồn phần chưa chi sang các tuần sau": lá còn 100.000.000 chưa phân bổ cho 3 tuần được sửa cho 33.333.333, 33.333.333, 33.333.334; tổng luôn bằng ngân sách lá.
- **TC6** Cố đổi tổng ngân sách của lá bị từ chối kèm thông báo "đổi ngân sách thuộc B5".
- **TC7** Màn hình so sánh tô đúng ô thay đổi, tổng v cũ và v mới của từng lá bằng nhau.
- **TC8** PM/SM duyệt: v(N+1) hiệu lực, v(N) vẫn xem được, nhật ký ghi người duyệt và lý do chỉnh; người lập không duyệt được bản của chính mình, PM/SM khác hoặc Tổng GĐ duyệt thay được.
- **TC9** Sau khi v2 được duyệt: báo cáo kỳ đã chốt trước đó mở lại y nguyên số cũ và ghi phiên bản cũ (kế thừa 007 TC10); báo cáo tạm tính dùng v2.
- **TC10** Từ chối không lý do (hoặc dưới 10 ký tự) bị từ chối; có lý do thì về `Nháp`.
- **TC11** Phiên bản đã duyệt không sửa hay xoá được; phiên bản `Nháp` bỏ đi vào thùng rác và khôi phục được (kế thừa 001 TC12).
- **TC12** Quyền: chỉ QS, CHT, PM/SM tạo và sửa; chỉ PM/SM duyệt; người khác nhận 403 (kế thừa TC-G3).

## 6. Hướng dẫn cần viết
CHT và QS: khi nào chỉnh (⑥) và khi nào phải đổi ngân sách (⑤); các bước tạo, dồn phần chưa chi, đọc màn hình so sánh. PM/SM: duyệt hoặc từ chối.

## 7. Câu hỏi còn mở riêng của tính năng
Không có thêm ngoài 000 mục 14. Sau khi B5 có, nút "Đề xuất đổi ngân sách" sẽ nối ở báo cáo mức VƯỢT.
