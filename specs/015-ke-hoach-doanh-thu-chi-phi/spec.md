# 015 – Kế hoạch doanh thu chi phí (BCTC công trường)

Ngày lập: 01/12/2026 · Duyệt gộp theo lệnh "làm 015"; **đã code xong 01/12/2026** · Phụ thuộc: 013, 014, 004 (Rev) · Nguồn: sổ tay QLTC mục 2 (11 trường), `specs/013-.../doi-chieu-so-tay.md` mục C.

## 1. Mục tiêu
Công trường lập kế hoạch doanh thu và chi phí theo hạng mục, thấy lợi nhuận và tỉ suất lợi nhuận, trình duyệt nhiều cấp, và đối chiếu với giá trị hợp đồng và ngân sách Rev của B1.

## 2. Hồ sơ (11 trường theo sổ tay)
01 Ngày · 02 Số kế hoạch (tự, `BCTC-<mã dự án>-NNN`) · 03 Gói thầu · 04 Hạng mục (nhập) · 05 Quy trình duyệt · 06 Doanh thu (tự) · 07 Chi phí (tự) · 08 Lợi nhuận (tự) · 09 Tỉ suất lợi nhuận % (tự) · 10 Bản đã ký (phòng CCM đính kèm) · 11 Đã gởi duyệt.
Dòng: STT, **loại DT hoặc CP**, đối tác (chỉ dòng chi phí, tuỳ chọn), nội dung, giá trị (≥ 0), ghi chú. Nhập tay hoặc từ Excel mẫu.

## 3. Quy tắc
1. Doanh thu = tổng dòng DT; chi phí = tổng dòng CP; lợi nhuận = doanh thu − chi phí; tỉ suất = lợi nhuận ÷ doanh thu (phần vạn, làm tròn nửa lên, âm khi lỗ, **để trống khi doanh thu bằng 0**). Không lưu.
2. Gửi duyệt: CHT hoặc Chủ trì dự án (`khkk.submit`); cần quy trình, ít nhất một dòng, và ít nhất một dòng doanh thu. Gửi xong khoá; chỉ sửa hồ sơ do mình lập và chưa gửi; bị trả về thì sửa lại.
3. Cập nhật = tạo **bản mới** sao chép dòng, chỉ khi bản mới nhất đã duyệt; bản đã duyệt mới nhất của mỗi kế hoạch có hiệu lực, bản cũ không cộng dồn.
4. Bản đã duyệt: phòng CCM (`khkk.attach`) đính kèm bản đã ký.
5. **Nối với B1**: phần đối chiếu ở trang danh sách: tổng doanh thu, chi phí, lợi nhuận BCTC cạnh giá trị hợp đồng và tổng ngân sách Rev hiệu lực (chênh lệch). Chỉ thông tin.
6. **Nối với thanh toán (017)**: dự trù thanh toán của đối tác lấy từ kế hoạch ký kết; khi đối tác không có hoặc dự trù bằng 0 thì lấy tổng dòng chi phí gắn đối tác ở BCTC có hiệu lực.
7. Dự án đã đóng thì không lập hay sửa. Mọi ghi có nhật ký; xoá nháp vào Thùng rác.

## 4. Quyền
Dùng chung nhóm kế hoạch ký kết: xem `khkk.view`, lập và sửa `khkk.edit`, gửi duyệt `khkk.submit`, bản đã ký `khkk.attach`.

## 5. Ngoài phạm vi
Tách dòng theo mã chi phí B1; sửa trực tiếp trên bản đã duyệt (dùng bản mới); in Word riêng cho BCTC (xuất Excel có).

## 6. Tiêu chí nghiệm thu
TC1 hồ sơ và giá trị tự tính (kể cả lỗ, chưa có doanh thu) · TC2 dòng · TC3 nhập Excel · TC4 gửi duyệt, khoá, chỉ sửa hồ sơ của mình · TC5 duyệt và cập nhật bản · TC6 bản đã ký · TC7 tóm tắt đối chiếu Rev, dự trù đối tác, bản có hiệu lực · TC8 xuất Excel, thùng rác · TC9 quyền xem · TC10 nhật ký (`tests/audited_routes.py`) · TC11 giao diện.
Mã test: `tests/test_015_profit_plan.py`.
