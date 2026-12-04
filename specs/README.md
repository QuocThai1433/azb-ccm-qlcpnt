# Đặc tả CCM (làm theo spec)

Cập nhật: 26/11/2026. Trạng thái: **spec.md đợt 1 (000–008) đã được lão đại duyệt ngày 26/11/2026**, các câu hỏi Q1–Q16 chưa trả lời dùng giá trị mặc định ở spec 000 mục 14. **Spec 001 đã làm xong** theo `tasks.md` (113 test xanh; đối chiếu tiêu chí ở `001-nen-tang/nghiem-thu.md`), lão đại đã nghiệm thu và gộp `main` (26/11/2026); `plan.md` của 001 đồng thời là kiến trúc chung. **Spec 002 đã làm xong theo `tasks.md` (218 test xanh; đối chiếu tiêu chí ở `002-du-an-ma-chi-phi/nghiem-thu.md`), chờ lão đại nghiệm thu rồi gộp `main`**; **Spec 003–008 đã làm xong trên nhánh `claude/003-008-b0-den-b6`** (plan/tasks mỗi spec, test xanh, hướng dẫn 07–11), chờ lão đại xem lại và gộp `main`; việc còn dở ghi ở `tasks.md` từng spec.

## Quy trình bắt buộc
`spec.md` → lão đại duyệt → `plan.md` → duyệt → `tasks.md` → duyệt → mới viết mã.
- Chỉ code theo `tasks.md` đã duyệt. Hành vi đổi thì **sửa spec trước**, rồi ghi một dòng kèm ngày vào `docs/quyet-dinh.md`.
- Mỗi tiêu chí chấp nhận `TC1, TC2…` trong spec có ít nhất một test mang mã đó, đặt trong `tests/test_<tính năng>.py` (ví dụ `test_tc3_reject_when_unallocated`; tên hàm và module bằng tiếng Anh, một tính năng có thể chia vài file `test_<số>_<nhóm>.py`). Mã TC lặp lại giữa các tính năng nên test luôn nằm đúng file của tính năng. Tiêu chí chung `TC-G1…` nằm ở spec 000.
- Spec 000 là gốc: các spec còn lại kế thừa, chỉ ghi phần đặc thù. Hai nơi nói ngược nhau thì sửa ngay, không để tồn tại.
- Spec viết cho cả lão đại và team không rành kỹ thuật đọc: nói **cái gì và vì sao**, không nói viết mã thế nào (phần đó thuộc `plan.md`).

## Danh sách tính năng đợt 1
| Số | Thư mục | Bước | Nội dung chính | Phụ thuộc |
|---|---|---|---|---|
| 000 | `000-tong-quan` | chung | Thuật ngữ, vai trò, quyền, quy tắc chung, giao diện azb.vn, bảo mật, câu hỏi còn mở | – |
| 001 | `001-nen-tang` | nền | Đăng nhập, người dùng, vai trò, phân quyền, nhật ký, thùng rác, khung giao diện | 000 |
| 002 | `002-du-an-ma-chi-phi` | nền | Dự án, phòng ban, cây mã chi phí 4 cấp, ánh xạ mã | 001 |
| 003 | `003-b0-hop-dong` | B0 | Hợp đồng, BOQ, dự toán dự thầu, bàn giao | 002 |
| 004 | `004-b1-ke-hoach-tong-the` | B1 | Ngân sách Rev01, lấy ý kiến phòng, duyệt 3 cấp | 003 |
| 005 | `005-b2-ke-hoach-chi-tiet` | B2 | Phân bổ ngân sách theo tuần, kế hoạch cung ứng, duyệt PM/SM | 004 |
| 006 | `006-b3-ghi-nhan-thuc-te` | B3 | Nhập thực tế, nhập Excel Bravo, sản lượng, kho, kiểm tra, chốt kỳ | 005 |
| 007 | `007-b4-so-sanh-danh-gia` | B4 | Báo cáo kỳ, dự trù, cảnh báo, NCR | 006 |
| 008 | `008-b6-dieu-chinh-ke-hoach-chi-tiet` | B6 (tối giản) | Phiên bản kế hoạch chi tiết mới, tổng ngân sách giữ nguyên | 005, 007 |
| 010 | `010-b5-doi-ngan-sach` | B5 (bổ sung 27/11/2026) | Phiếu đổi ngân sách (VO, code vượt), duyệt PM/SM + TGD, sinh Rev mới | 004, 005, 007, 008 |
| 011 | `011-b7-quyet-toan` | B7 (bổ sung 27/11/2026) | Hồ sơ quyết toán, điều kiện đóng, lãi thực tế so với kế hoạch, đóng dự án | 006, 007, 008, 010 |
| 012 | `012-thu-vien-mau` | nền (bổ sung 27/11/2026) | Thư viện mẫu dùng chung: cây thư mục B0–B7 + thư mục con tự tạo, tải file mẫu, QT, DT và phòng CCM được ghi. **Đã duyệt và làm xong 27/11/2026** (`nghiem-thu.md`, 12 test TC1–TC12), chờ gộp `main` | 001 |
| 014 | `014-ke-hoach-ky-ket-hop-dong` | QLTC (01/12/2026) | Kế hoạch ký kết hợp đồng: hồ sơ, dòng chi tiết, nhập/xuất Excel, gửi duyệt, cập nhật bản, bản đã ký. **Đã code xong 01/12/2026**, chờ gộp | 013 |
| 016 | `016-hop-dong-phu-luc` | QLTC (01/12/2026) | Hợp đồng và phụ lục thầu phụ: 34 + 41 trường, bảng đơn giá khối lượng (nhóm, công thức, Excel), phương thức thanh toán, tài liệu, nhập liệu CCM, bản đã ký. **Đã code xong 01/12/2026**, chờ gộp | 013, 014 |
| 017 | `017-thanh-toan` | QLTC (01/12/2026) | Thanh toán: có hợp đồng (bill, tạm ứng, hoàn ứng, hạn mức), không hợp đồng, mua hàng tập trung, chi phí BCH. **Đã code xong 01/12/2026**, chờ gộp | 013, 014, 016 |
| 018 | `018-quyet-toan-hop-dong` | QLTC (01/12/2026) | Quyết toán hợp đồng thầu phụ: bill từ đợt cuối, giữ lại bảo hành, bảo lãnh, ngày hết bảo hành. **Đã code xong 01/12/2026**, chờ gộp | 013, 016, 017 |
| 019 | `019-in-xuat-bao-cao` | QLTC (01/12/2026) | In Word (chấp thuận, thông báo thanh toán, thông báo và biên bản quyết toán), xuất Excel, báo cáo hợp đồng. **Đã code xong 01/12/2026**, chờ gộp | 014–018 |
| 020 | `020-bao-cao-tong-du-an` | trang chủ (01/12/2026) | Bảng báo cáo tổng các dự án ở trang chủ: mã, tên, giá trị hợp đồng, bắt đầu, kết thúc, cập nhật, thanh so sánh thời gian và chi phí; bấm dòng mở Thông tin dự án. **Đã code xong 01/12/2026**, chờ gộp | 003, 007 |
| 015 | `015-ke-hoach-doanh-thu-chi-phi` | QLTC (01/12/2026) | Kế hoạch doanh thu chi phí (BCTC): doanh thu, chi phí, lợi nhuận, tỉ suất, duyệt, cập nhật bản, đối chiếu Rev. **Đã code xong 01/12/2026**, chờ gộp | 013, 014 |
| 021 | `021-thao-tac-nhieu-du-an` | nền (03/12/2026) | Thao tác nhiều dự án một lần kiểu Bravo: xem gộp theo bước B0–B7 (nhóm theo dự án, thu gọn), nhập Excel Bravo nhiều dự án, ghi nhận thủ công nhiều dự án. **Spec, plan, tasks đã duyệt 03/12/2026; đã code xong trên nhánh làm việc (chờ lão đại xem lại và gộp)** | 003–008, 010, 011 |
| 022 | `022-thao-tac-hang-loat` | nền (04/12/2026) | Thao tác ngay trên danh sách nhiều dự án B0–B7: duyệt/trả lại hàng loạt, chốt kỳ nhiều dự án, sửa trực tiếp trên dòng, nhập Excel B1/B2 nhiều dự án. **Đã duyệt spec, plan, tasks và đã code xong (04/12/2026) trên nhánh `claude/multi-project-operations-807b5b`, chờ lão đại xem lại rồi gộp** | 021, 003–008, 010, 011 |
| 023 | `023-dong-tien-boq-tien-do` | nền (04/12/2026) | Kế hoạch dòng tiền theo tuần từ một file mẫu hai sheet (BOQ có vùng CĐT và vùng ngân sách, Tiến độ tổng theo hạng mục), chia tiền theo đường cong chữ S, chưa gồm điều kiện thanh toán. **Spec và plan đã duyệt 04/12/2026; `tasks.md` là bản nháp chờ lão đại duyệt** | 003, 004, 005 |
| 024 | `024-dinh-muc-noi-bo` | nền (04/12/2026) | Nạp bộ lõi định mức nội bộ AZB từ file Excel master (bộ môn, WBS, mã định mức, tài nguyên, công thức) bằng lệnh `import-norms` và trang tra cứu chỉ xem; chưa nạp giá. Lão đại chọn phạm vi 04/12/2026 | 013 (quyền xem) |
| 009 | `009-tu-dang-ky` | nền (bổ sung 26/11/2026) | Tự đăng ký tài khoản, chờ QT duyệt; sửa "không tự đăng ký" của 001. **Đã làm xong, nghiệm thu và gộp `main` 26/11/2026** (`nghiem-thu.md`) | 001 |

## Mô-đun mở rộng: hợp đồng thầu phụ và thanh toán (QLTC, đề xuất 01/12/2026)
Gốc: `013-quan-ly-hop-dong-thanh-toan/spec.md` (**013 đã code xong 01/12/2026, chờ gộp; 014–019 chưa viết spec con**). Nguồn là sổ tay QLTC V2 lão đại cung cấp. Chia thành 013 (nền, bộ máy duyệt) → 014 (kế hoạch ký kết) → 016 (hợp đồng/phụ lục) → 017 (thanh toán) → 018 (quyết toán hợp đồng) → 015 (kế hoạch doanh thu chi phí) → 019 (in, xuất). Spec con viết sau khi 013 được duyệt.

## Thứ tự làm đề xuất
001 → 002 → 003 → 004 → 005 → 006 → 007 → 008. Mỗi tính năng làm xong (test xanh, hướng dẫn viết) rồi mới sang tính năng sau. `plan.md` và `tasks.md` viết lần lượt theo thứ tự này, không viết hết một lượt.

## Ngoài phạm vi đợt 1 (spec sau)
EVM (EV, CPI, SPI), kết nối trực tiếp CSDL Bravo, thông báo qua email/Zalo, đa hợp đồng, ngoại tệ, đa ngôn ngữ. Mô hình dữ liệu vẫn chừa chỗ để thêm sau không phải đập đi làm lại.

## Bộ hướng dẫn đi kèm
Viết vào `docs/huong-dan/` khi từng tính năng chạy được (hướng dẫn người dùng theo vai trò, cài đặt và quản trị, dành cho lập trình viên, chuẩn bị file Excel). Mỗi spec có mục "Hướng dẫn cần viết" để không sót.
