# Lộ trình CCM

Cập nhật: 23/11/2026.

## Các giai đoạn
1. **Giai đoạn 0 – Chốt nghiệp vụ** *(gần xong, 26/11/2026)*: team đã điền mã code, chuỗi duyệt, kỳ 2 tuần, nguồn Bravo + Excel; đặc tả đợt 1 đã viết trong `specs/`, chờ lão đại duyệt.
2. **Giai đoạn 1 – Đợt 1** (spec 001–008): nền tảng, dự án và mã chi phí, B0 → B4, và **B6 tối giản** (lão đại đưa vào ngày 26/11/2026). **Spec 001 đã xong và gộp `main`; spec 002 (dự án, cây mã chi phí, ánh xạ, nhập Excel) đã làm xong, chờ nghiệm thu** (26/11/2026).
3. **Giai đoạn 2 – Vòng lặp**: **B5 (phiếu đổi ngân sách → Rev02, VO) đã làm 27/11/2026 (spec 010)**; còn EVM/EAC (EV, CPI, SPI), thông báo email/Zalo. B6 bản tối giản đã nằm ở giai đoạn 1.
4. **Giai đoạn 3 – Đóng**: **B7 quyết toán, lãi/lỗ thực tế, bài học kinh nghiệm, đóng dự án đã làm 27/11/2026 (spec 011)**; còn dashboard Ban GĐ.

## Câu hỏi cần team trả lời (giai đoạn 0)
Team trả lời trong bảng "Câu hỏi cần team chốt" của tài liệu chung: https://claude.ai/artifact/WE8kMYU2hcXQKouq33oe5v (lập 23/11/2026). Đến 26/11/2026 team đã trả lời mã code, chuỗi duyệt, kỳ 2 tuần và nguồn Bravo + Excel; lão đại chốt ngưỡng ⑤ mặc định 5%. **Danh sách câu hỏi còn mở hiện hành là Q1–Q16 ở `specs/000-tong-quan/spec.md` mục 14**; 6 câu bên dưới giữ để đối chiếu với bản đầu.

- Danh mục mã chi phí chuẩn của công ty (bao nhiêu cấp, nhóm nào)?
- Mẫu Excel BOQ / dự toán dự thầu hiện dùng (để làm import B0)?
- Ngưỡng nào thì đi nhánh ⑤ (đổi ngân sách) thay vì ⑥ (chỉnh chi tiết)?
- Ai lập, ai duyệt ở B1, B5, B7? Duyệt mấy cấp?
- Kỳ báo cáo: theo tháng hay theo tuần?
- B3 lấy số từ đâu: nhập tay, Excel, hay kết nối phần mềm kế toán (MISA…)?

## Chưa chốt
- ~~Stack kỹ thuật~~ đã chốt 26/11/2026: FastAPI, HTML/JS thuần, SQLite khi dev và PostgreSQL khi chạy thật (`docs/quyet-dinh.md`).
- Tên hiển thị chính thức (đề xuất "CCM – Quản lý chi phí nhà thầu").

## Rủi ro
- Nhánh ⑤/⑥ mơ hồ → người dùng không biết khi nào phải xin duyệt; cần quy tắc rõ trước khi code.
- Số liệu B3 nhập trễ → B4 so sánh sai; cần quy định hạn chốt kỳ.

## Cập nhật 26/11/2026
Đợt 1 (003–008) đã code trên nhánh `claude/003-008-b0-den-b6`. Việc còn lại: lão đại xem lại và gộp `main`; thay cột Excel tạm bằng file mẫu thật (Q4); đo hiệu năng (006 TC23, 007 TC24); thử PostgreSQL; kiểm thiết bị thật; NCR đính kèm tệp; khôi phục phiếu kho; sau đó B5 (Rev02) và B7.

## Cập nhật 27/11/2026
Lão đại yêu cầu làm đầy đủ B5 và B7: spec 010 (phiếu đổi ngân sách, Rev02+, VO, lãi sau đổi) và spec 011 (hồ sơ quyết toán, điều kiện đóng, đóng dự án `DONG`). Đã code, test xanh, hướng dẫn 12 và 13. **Chưa xem bằng trình duyệt thật** (cổng thử bị từ chối) và chưa kiểm khổ 375px cho hai trang mới. Câu hỏi còn mở: B5 có cần phòng xác nhận như B1 không; VO có được giảm hợp đồng không; quản trị có được mở lại dự án đã đóng không; có cần đính kèm biên bản quyết toán không.

## Cập nhật 03/12/2026
Spec 021 (thao tác nhiều dự án một lần: xem gộp theo bước, nhập Excel nhiều dự án, ghi nhận thủ công nhiều dự án) đã code xong trên nhánh làm việc, hướng dẫn `docs/huong-dan/22`. Còn mở: cột nhận dạng dự án trong file Bravo thật (Q21-2); thử PostgreSQL; đo hiệu năng danh sách gộp với dữ liệu thật (đo 26 dự án giả: dưới 110 ms mỗi bước); cân nhắc lưu tổng theo dự án nếu số dự án lên hàng trăm.

Spec 022 (thao tác ngay trên danh sách nhiều dự án: duyệt/trả lại hàng loạt B0–B7, sửa trực tiếp trên dòng B1/B5/B7, chốt kỳ nhiều dự án ở B3, nhập Excel B1/B2 nhiều dự án) đã code xong trên nhánh `claude/multi-project-operations-807b5b` (04/12/2026), hướng dẫn `docs/huong-dan/22` mục 3b–3e, nghiệm thu `specs/022-thao-tac-hang-loat/nghiem-thu.md`. Còn mở: cột Công trình trong file Bravo thật (Q21-2); thử PostgreSQL; chưa thử hộp sửa B5/B7 và lưu ở hộp sửa B1 bằng dữ liệu thật có cây mã; B5 duyệt hàng loạt chưa có test tích hợp; chưa đo hiệu năng với hàng trăm dự án.
