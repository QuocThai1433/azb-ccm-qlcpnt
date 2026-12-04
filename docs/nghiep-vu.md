# Nghiệp vụ quản lý chi phí nhà thầu (B0 → B7)

Ngày lập: 23/11/2026. Nguồn: sơ đồ phổ quát quản lý chi phí của nhà thầu (Th.s Nguyễn Phú Bình), team mở rộng thêm B0 và B7.

## Ý tưởng cốt lõi
Một **vòng lặp kiểm soát**: Kế hoạch → Thực hiện → Đo → So sánh → Điều chỉnh. Hai mũi tên quay lui quyết định độ khó của hệ thống:
- **⑤ Lệch lớn / đổi phạm vi** → quay về **Kế hoạch tổng thể**: đổi tổng ngân sách, cần Giám đốc duyệt, tạo baseline phiên bản mới.
- **⑥ Lệch nhỏ / lệch tiến độ** → chỉ chỉnh **Kế hoạch chi tiết**: dời lịch, phân bổ lại trong cùng tổng ngân sách.

## Từng bước
| Bước | Ý nghĩa | Dữ liệu chính | Ai làm |
|---|---|---|---|
| B0 Hợp đồng & bàn giao | Chuyển hồ sơ trúng thầu thành dự án | Giá trị HĐ, BOQ, dự toán dự thầu, điều khoản thanh toán | P. Dự thầu → BQL dự án |
| B1 KH tổng thể | Ngân sách mục tiêu (target cost), lãi dự kiến | Ngân sách theo mã chi phí: Vật tư / Nhân công / Máy / Thầu phụ / Chi phí chung | QS dự án lập, GĐ duyệt |
| B2 KH chi tiết | Rã ngân sách theo hạng mục (WBS) × thời gian | KH tháng, KH mua sắm, KH dòng tiền | Chỉ huy trưởng, QS |
| B3 Ghi nhận thực tế | Chi phí phát sinh và khối lượng hoàn thành | Đơn mua, phiếu nhập, hoá đơn, chấm công, nghiệm thu thầu phụ | Công trường, Kế toán, Mua hàng |
| B4 So sánh, đánh giá | Kế hoạch vs thực tế, dự báo cuối dự án | Chênh lệch, PV/EV/AC, CPI/SPI, EAC | QS, BQL |
| B5 Kiểm soát thay đổi ngân sách | Phát sinh, đổi phạm vi → baseline mới | Phiếu đề xuất thay đổi, luồng duyệt, phiên bản | QS đề xuất, GĐ duyệt |
| B6 Điều chỉnh KH chi tiết | Phân bổ lại trong ngân sách cũ | KH chi tiết phiên bản mới | Chỉ huy trưởng |
| B7 Đóng dự án & quyết toán | Khoá số liệu, quyết toán, bài học | Quyết toán HĐ, báo cáo lãi/lỗ cuối | Kế toán, GĐ |

**Thư viện mẫu (spec 012, 27/11/2026):** ngoài luồng B0–B7 còn có một **thư viện file mẫu dùng chung** chia theo từng bước (BOQ của chủ đầu tư, điều kiện thanh toán, hợp đồng mẫu...). Người của Phòng dự thầu, phòng CCM và quản trị viên tải lên; mọi người dùng xem và tải về. Không thuộc dự án nào; hồ sơ thật của từng dự án vẫn là tệp đính kèm ở B0.

## Quyết định nghiệp vụ đã thống nhất trong thiết kế
- **Không sửa đè baseline**: mọi thay đổi ở B5/B6 tạo phiên bản mới để luôn so được v1 với vN. Lý do: biết được dự án "trượt" bao nhiêu so với cam kết ban đầu.
- **Ngưỡng phân nhánh ⑤/⑥ cấu hình được** theo dự án, mặc định 5% (lão đại chốt 26/11/2026). Công thức và ví dụ số ở `specs/007-b4-so-sanh-danh-gia/spec.md`.
- **Khoá kỳ**: kỳ (2 tuần) đã chốt không sửa số thực tế, sai sót điều chỉnh bằng bút toán ở kỳ sau. Lý do: báo cáo đã gửi không bị thay đổi ngầm.
- Mọi ghi chép có nhật ký (ai, lúc nào, sửa gì); xoá chỉ chuyển vào thùng rác.

## Chi tiết team bổ sung (tài liệu chung rev 1352, 26/11/2026)
Các điểm dưới đây team tự điền; bản đầy đủ và quy tắc phần mềm nằm ở `specs/`.
- **Mã chi phí:** cấp 1 là 10–80; cấp 2 là mã con trong 10–70; cấp 3 là danh mục công việc con; cấp 4 là vật tư, thiết bị thuộc 10–60. Team đang dùng mã khác với mẫu ngân sách nên cần "đồng bộ hoá mã" (bảng ánh xạ, spec 002). Prelims là code 10 và 70, thiết bị ván khuôn và cẩu là 20, vật tư 30, nhân công 40, máy 50, thầu phụ 60.
- **Phòng phụ trách:** P.VT (30), P.Thiết bị và P.Biện pháp (20), P.HSSE (10), P.HCNS (70), P.CCM tổng hợp và lo 40, 50, 10, 70. PM/SM cùng các phòng tham gia kiểm tra ý kiến.
- **Ngân sách:** Rev01 là ngân sách gốc. Rev02 sinh ra ở B5 khi có code vượt hoặc VO từ chủ đầu tư (đã làm 27/11/2026: phiếu đổi ngân sách ở B5, spec 010).
- **Duyệt:** QS lập; PM/SM và trưởng các phòng duyệt; Tổng Giám đốc duyệt bước cuối.
- **Kỳ:** định kỳ 2 tuần một lần; kế hoạch chi tiền theo tuần/tháng.
- **Thực tế (B3):** file Excel và hệ thống Bravo (dữ liệu kế toán để đối chiếu); sản lượng của đội, thầu phụ, nhà cung cấp; báo cáo kho hàng ngày; phiếu nhập xuất kho.
- **So sánh (B4):** báo cáo ngân sách thực hiện, cảnh báo dự trù ngân sách tương lai, mở và đóng NCR cho chi phí vượt.

## Dòng tiền theo tiến độ (bổ sung 04/12/2026)
Ngoài vòng B0–B7: QS/PM nhập một file BOQ + tiến độ tổng để xem thu, chi, thuần và luỹ kế theo tuần, và vốn phải ứng trước tối đa. Chưa gồm điều kiện thanh toán; không thay kế hoạch B1/B2 và không ghi vào chúng. Chi tiết: `docs/huong-dan/23`, `specs/023-dong-tien-boq-tien-do/`.
