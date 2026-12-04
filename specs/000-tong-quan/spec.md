# 000 – Tổng quan và quy tắc chung của CCM

- Ngày lập: 26/11/2026 · Trạng thái: **đã duyệt 26/11/2026**
- Nguồn: tài liệu team "CCM – Quy trình quản lý chi phí nhà thầu (B0–B7)" (bản rev 1352 ngày 26/11/2026), các quyết định của lão đại ngày 26/11/2026 (`docs/quyet-dinh.md`), sơ đồ phổ quát của Th.s Nguyễn Phú Bình, giao diện azb.vn.
- Các spec 001–008 kế thừa file này.

## 1. Mục tiêu
Mỗi công trình của AZB **biết trước sẽ tiêu bao nhiêu** (ngân sách Rev, kế hoạch chi tiết), **biết ngay đang tiêu bao nhiêu** (thực tế theo kỳ 2 tuần) và **được cảnh báo sớm khi dự trù vượt** (báo cáo kỳ, NCR), thay cho các file Excel rời rạc.

Thước đo thành công của đợt 1 (đề xuất, lão đại duyệt):
- QS chốt kỳ và nhận báo cáo so sánh ngay trong ngày kỳ kết thúc, không phải ghép file tay.
- Mỗi số trên báo cáo bấm vào xem được các dòng thực tế/kế hoạch tạo ra nó.
- Không ai sửa được số liệu của kỳ đã chốt hoặc ngân sách đã duyệt mà không để lại dấu vết.

## 2. Phạm vi
**Trong đợt 1:** nền tảng (001), dự án và mã chi phí (002), B0 (003), B1 (004), B2 (005), B3 (006), B4 (007), B6 tối giản (008).

**Ngoài đợt 1** (B5 và B7 đã làm bổ sung ngày 27/11/2026, spec 010 và 011): EVM (EV, CPI, SPI), kết nối trực tiếp CSDL Bravo, thông báo email/Zalo, nhiều hợp đồng trên một dự án, ngoại tệ, đa ngôn ngữ, ứng dụng di động riêng (web co giãn là đủ), kế hoạch dòng tiền có độ trễ thanh toán.

## 3. Ràng buộc đã chốt với lão đại (26/11/2026)
| Hạng mục | Quyết định |
|---|---|
| Nơi chạy | Máy chủ nội bộ AZB, dữ liệu không ra ngoài công ty |
| Công nghệ | Python (FastAPI), giao diện HTML/JS thuần không framework, SQLite khi phát triển, PostgreSQL khi chạy thật |
| Đăng nhập | Tài khoản riêng của phần mềm (email công ty + mật khẩu) |
| Phân quyền | Theo vai trò, theo dự án và theo nhóm code (phòng nào thấy và sửa code của phòng đó) |
| Dữ liệu Bravo | Nhập bằng file Excel xuất từ Bravo, không nối trực tiếp CSDL |
| Hợp đồng và tiền | 1 dự án = 1 hợp đồng, chỉ VND |
| Ngưỡng ⑤/⑥ | Mặc định 5%, chỉnh được theo từng dự án |
| NCR | Tự mở khi code vượt ngưỡng, PM/SM duyệt đóng |
| Duyệt B1 | Phòng có code xác nhận phần mình → PM/SM → Tổng GĐ |
| Duyệt B2/B6 | PM/SM duyệt là có hiệu lực |
| Vật tư | Ghi nhận chi phí khi xuất kho dùng cho công trình |
| Thời gian | Kế hoạch nhập theo tuần, chốt và so sánh 2 tuần một kỳ, xem gộp theo tháng |
| B6 | Bản tối giản nằm trong đợt 1 (spec 008) |
| Giao diện | Theo azb.vn (mục 10), chỉ tiếng Việt |

## 4. Thuật ngữ
| Từ | Nghĩa trong phần mềm |
|---|---|
| Code (mã chi phí) | Mã trong cây chi phí 4 cấp của dự án, ví dụ 30 (vật tư) |
| Rev | Phiên bản ngân sách tổng thể: Rev01, Rev02… Rev đã duyệt không sửa được |
| Baseline | Rev đang có hiệu lực dùng làm mốc so sánh (đợt 1 là Rev01) |
| KH chi tiết | Kế hoạch chi tiết: ngân sách của từng code phân bổ theo tuần. Có phiên bản v1, v2… |
| Kỳ | 14 ngày liên tiếp (2 tuần, bắt đầu thứ Hai), đơn vị chốt số liệu và so sánh |
| Chốt kỳ | Khoá số liệu thực tế của kỳ và lưu báo cáo kỳ không đổi |
| BAC | Ngân sách của một code theo Rev đang hiệu lực |
| PV luỹ kế | Tổng kế hoạch chi tiết từ kỳ 1 đến hết kỳ đang xét |
| AC luỹ kế | Tổng chi phí thực tế từ kỳ 1 đến hết kỳ đang xét |
| NCR | Phiếu báo cáo không phù hợp mở cho một code có chi phí vượt |
| VO | Phát sinh từ chủ đầu tư (xử lý bằng phiếu đổi ngân sách ở B5, spec 010) |
| BOQ | Bảng khối lượng và đơn giá của hợp đồng |
| QS, PM/SM, CCM | QS dự án; quản lý dự án; phòng Hợp đồng và Chi phí |

## 5. Mã chi phí theo tài liệu team
Mã cấp 1 là 10–80. Cấp 2 là mã con trong các code 10–70. Cấp 3 là danh mục công việc con. Cấp 4 là vật tư, thiết bị thuộc các code 10–60.

| Code | Nội dung (theo tài liệu) | Phòng nêu trong tài liệu |
|---|---|---|
| 10 | Prelims (chi phí chung) | P.CCM, P.HSSE |
| 20 | Thiết bị ván khuôn, cẩu | P.Thiết bị, P.Biện pháp |
| 30 | Vật tư | P.VT |
| 40 | Nhân công | P.CCM |
| 50 | Máy | P.CCM |
| 60 | Thầu phụ | tài liệu chưa nêu |
| 70 | Prelims (chi phí chung) | P.CCM, P.HCNS |
| 80 | tài liệu chưa nêu | tài liệu chưa nêu |

**Quy tắc:** ý nghĩa của mã là **dữ liệu có thể sửa**, không viết cứng trong mã nguồn. Một code có thể do nhiều phòng phụ trách. P.CCM tổng hợp tất cả code. Chỗ "chưa nêu" là câu hỏi còn mở Q1.

## 6. Vai trò
Người dùng có thể có nhiều vai trò ở các dự án khác nhau. Quyền = (vai trò, dự án, nhóm code của phòng).

| Vai trò | Ghi chú |
|---|---|
| Quản trị hệ thống (QT) | Quản lý người dùng, phòng ban, danh mục và **làm được mọi hành động ở mọi dự án** (xem, nhập, duyệt, chốt kỳ; lão đại quyết 26/11/2026). Mọi thao tác vẫn ghi nhật ký kiểm toán |
| Phòng dự thầu (DT) | Lập hồ sơ bàn giao ở B0 |
| QS dự án (QS) | Lập ngân sách, kế hoạch, chốt kỳ |
| Chỉ huy trưởng (CHT) | Lập và điều chỉnh kế hoạch chi tiết, nhập thực tế |
| PM/SM | Nhận bàn giao, duyệt B1/B2/B6, đóng NCR |
| Trưởng phòng và nhân viên phòng (TP, NV) | Phòng VT, CCM, HSSE, Thiết bị, Biện pháp, HCNS; chỉ thấy và làm việc trên code của phòng |
| Kế toán (KT), Mua hàng (MH) | Nhập chi phí, nhập file Bravo |
| Công trường (CT) | Nhập sản lượng, kho, chấm công |
| Tổng Giám đốc (TGD) | Duyệt cuối Rev, xem tổng quan nhiều dự án |

## 7. Quyền theo hành động (đợt 1)
`*` nghĩa là chỉ trên code của phòng mình. QT được phép mọi hàng trong bảng này, không bị giới hạn code.

| Hành động | Vai trò được phép |
|---|---|
| Quản lý người dùng, phòng ban, vai trò | QT |
| Tạo dự án, gán PM/SM | QT |
| Sửa thông tin dự án, ngưỡng, kỳ | QT, PM/SM |
| Sửa danh mục mã chuẩn của công ty | QT, TP/NV của P.CCM |
| Sửa cây mã chi phí của dự án, ánh xạ mã | QT, QS, TP/NV của P.CCM |
| Xem cây mã của dự án | Mọi người có vai trò ở dự án: QT, QS, PM/SM, CHT, TGĐ, DT, KT, MH, người P.CCM thấy toàn bộ (chỉ tên mã); TP/NV/CT khác chỉ thấy code của phòng mình |
| B0: nhập hợp đồng, BOQ, dự toán dự thầu, gửi bàn giao | DT |
| B0: nhận bàn giao hoặc trả lại | PM/SM |
| B1: lập Rev, gửi lấy ý kiến | QS |
| B1: xác nhận phần code của phòng | TP* |
| B1: duyệt | PM/SM, sau đó TGD |
| B2 và B6: lập, sửa, gửi duyệt | QS, CHT, PM/SM |
| B2 và B6: duyệt | PM/SM (không tự duyệt bản do mình lập; khi đó PM/SM khác hoặc TGD duyệt thay) |
| B5: lập, sửa, gửi phiếu đổi ngân sách (spec 010) | QS |
| B5: duyệt phiếu | PM/SM, sau đó TGD |
| B7: lập hồ sơ quyết toán, gửi duyệt (spec 011) | QS, KT |
| B7: duyệt quyết toán, đóng dự án | PM/SM, sau đó TGD |
| B3: nhập thực tế, sản lượng, kho | CT*, KT, MH, CHT, QS |
| B3: nhập file Bravo/Excel | KT, QS |
| B3: kiểm tra dòng thực tế | TP/NV* |
| Chốt kỳ | QS |
| B4: xem báo cáo kỳ | QS, PM/SM, CHT, TP/NV*, TGD |
| NCR: giải trình | TP/NV* |
| NCR: duyệt đóng hoặc trả lại | PM/SM |
| Xem giá trị hợp đồng và lãi dự kiến | DT (chỉ hợp đồng), QS, PM/SM, TP/NV của P.CCM, TGD |
| Dòng tiền: xem kế hoạch dòng tiền (spec 023) | QS, PM/SM, TP/NV của P.CCM, TGD (người chỉ thấy mã phòng mình không xem) |
| Dòng tiền: nhập file BOQ và tiến độ, xoá bản (spec 023) | QS, PM/SM |
| Thư viện mẫu: xem cây thư mục, tải file mẫu (spec 012) | QT, mọi người có ít nhất một vai trò, mọi người thuộc P.CCM |
| Thư viện mẫu: tạo, đổi tên, xoá thư mục; tải lên, xoá file (spec 012) | QT, DT (ở ít nhất một dự án), mọi người thuộc P.CCM (phòng ban, không cần vai trò) |
| QLTC: xem đối tác, danh mục dùng chung, quy trình duyệt (spec 013) | QT, mọi người có ít nhất một vai trò, mọi người thuộc P.CCM |
| QLTC: sửa đối tác, danh mục dùng chung (spec 013) | QT, QS (ở ít nhất một dự án), mọi người thuộc P.CCM |
| QLTC: cấu hình quy trình duyệt (spec 013) | QT, mọi người thuộc P.CCM |
| QLTC: xem kế hoạch ký kết hợp đồng (spec 014) | QS, CHT, PM/SM, TGĐ, GS, TK, CTDA, TP/NV của P.CCM |
| QLTC: lập, sửa kế hoạch ký kết (chỉ hồ sơ do mình lập, chưa gửi duyệt) (spec 014) | CTDA, QS, CHT |
| QLTC: gửi duyệt kế hoạch ký kết (spec 014) | CHT, CTDA |
| QLTC: đính kèm bản đã ký của kế hoạch ký kết (spec 014) | TP/NV của P.CCM |
| QLTC: xem hợp đồng, phụ lục hợp đồng thầu phụ (spec 016) | QS, CHT, PM/SM, TGĐ, GS, TK, CTDA, TP, NV |
| QLTC: lập, sửa hợp đồng, phụ lục (chỉ hồ sơ do mình lập, chưa gửi duyệt) (spec 016) | QS, CHT, CTDA, TP, NV |
| QLTC: gửi duyệt hợp đồng, phụ lục (spec 016) | QS, CHT, CTDA |
| QLTC: nhập trường của phòng CCM và đính kèm bản đã ký của hợp đồng, phụ lục (spec 016) | TP/NV của P.CCM |
| QLTC: xem thanh toán (spec 017) | QS, CHT, PM/SM, TGĐ, GS, TK, CTDA, TP, NV, KT, MH |
| QLTC: lập, sửa thanh toán có hợp đồng và chi phí BCH (chỉ hồ sơ do mình lập, chưa gửi duyệt) (spec 017) | QS, CHT, CTDA, GS, TK, TP, NV |
| QLTC: gửi duyệt thanh toán; đính kèm bản scan Thông báo thanh toán (spec 017) | QS, CTDA, NV |
| QLTC: thanh toán mua hàng tập trung, lập, sửa, gửi duyệt (spec 017) | MH (mua hàng) |
| QLTC: vai trò mới GS (giám sát), TK (thư ký), CTDA (chủ trì dự án), gán theo dự án (spec 013); quyền từng loại hồ sơ ghi ở spec 014–018 | – |

## 8. Vòng đời dự án
`BAN_GIAO` (B0) → `LAP_NGAN_SACH` (B1) → `LAP_KE_HOACH` (B2) → `THUC_HIEN` (B3, B4 lặp theo kỳ; B6 khi cần). Trạng thái sau (`DONG`, "Đã đóng") thuộc B7 (spec 011, làm ngày 27/11/2026).

| Chuyển | Điều kiện |
|---|---|
| tạo dự án → BAN_GIAO | QT tạo dự án và gán PM/SM |
| BAN_GIAO → LAP_NGAN_SACH | PM/SM xác nhận nhận bàn giao (003) |
| LAP_NGAN_SACH → LAP_KE_HOACH | TGD duyệt Rev01 (004) |
| LAP_KE_HOACH → THUC_HIEN | PM/SM duyệt KH chi tiết v1 (005) |
| THUC_HIEN → DONG | TGD duyệt hồ sơ quyết toán sau khi hết điều kiện đóng (011) |

Không có đường quay ngược trạng thái dự án. Việc điều chỉnh sau đó làm bằng phiên bản mới (Rev, KH chi tiết), không lùi trạng thái.

## 9. Quy tắc chung
- **R1 Tiền:** VND, số nguyên đồng, không dùng số thực. Hiển thị `1.234.567`, tiêu đề cột ghi "(VND)".
- **R2 Khối lượng:** số thập phân tối đa 3 chữ số, tính bằng số thập phân chính xác. Phần trăm hiển thị 2 chữ số.
- **R3 Ngày giờ:** `dd/mm/yyyy`, giờ 24 giờ, múi giờ Asia/Ho_Chi_Minh.
- **R4 Rev bất biến:** Rev đã duyệt không sửa hay xoá; thay đổi tạo Rev mới qua phiếu đổi ngân sách (B5, spec 010).
- **R5 KH chi tiết bất biến:** phiên bản đã duyệt không sửa; thay đổi tạo phiên bản mới (008).
- **R6 Kỳ:** độ dài 14 ngày, kỳ 1 bắt đầu vào thứ Hai do dự án đặt. Kỳ đã chốt không nhận dòng mới hay sửa; sai sót điều chỉnh bằng bút toán điều chỉnh ở kỳ đang mở, có liên kết tới dòng gốc.
- **R7 Xoá mềm:** không có chức năng xoá cứng. Xoá = chuyển vào thùng rác, khôi phục được.
- **R8 Nhật ký:** mọi thao tác ghi lưu ai, lúc nào, làm gì, trên đối tượng nào, giá trị trước và sau. Không sửa, không xoá được.
- **R9 Sửa đồng thời:** mỗi bản ghi có số phiên bản. Hai người cùng sửa, người lưu sau bị từ chối kèm thông báo "Người khác vừa sửa dòng này, hãy tải lại" và không mất dữ liệu đang gõ.
- **R10 Tệp đính kèm:** chỉ nhận pdf, xlsx, xls, docx, doc, dwg, png, jpg (riêng Thư viện mẫu của spec 012 nhận thêm xlsm, chỉ lưu và cho tải về, máy chủ không chạy macro); tối đa 50 MB mỗi tệp; kiểm tra loại theo nội dung, không chỉ đuôi tệp; lưu ngoài thư mục phục vụ web, tên ngẫu nhiên, ghi mã băm SHA-256; tải về qua API có kiểm quyền.
- **R11 Lỗi:** tiếng Việt, nói rõ sai gì và cách sửa ("Mã 3050 chưa có trong dự án. Thêm mã ở mục Mã chi phí hoặc dùng bảng ánh xạ.").
- **R12 Danh sách:** 50 dòng mỗi trang, có tìm kiếm và lọc. Xuất Excel luôn kiểm quyền như xem.
- **R13 Việc chờ tôi:** đợt 1 chưa gửi email. Mỗi người có trang "Việc chờ tôi" liệt kê phiếu đang đợi họ duyệt, giải trình, kiểm tra.
- **R14 Quyền ở máy chủ:** quyền luôn kiểm ở máy chủ cho mọi API và mọi `id`, không dựa vào việc ẩn nút trên giao diện.

## 10. Giao diện theo azb.vn
Lấy từ trang azb.vn ngày 26/11/2026: màu thương hiệu `#004c97`, cam `#f47a20`, xanh nhạt `#44a0dd`, chữ `#393939`, Roboto.

**Màu:**
| Token | Giá trị | Dùng cho |
|---|---|---|
| `--azb-primary` | `#004c97` | Nút chính, liên kết, tiêu đề trang |
| `--azb-primary-dark` | `#003a75` | Nút chính khi trỏ chuột/nhấn |
| `--azb-info` | `#44a0dd` | Đầu sáng của dải gradient, viền nhấn nhẹ |
| `--azb-secondary` | `#f47a20` | Chấm và gạch báo mục đang chọn, nhấn mạnh lớn |
| `--azb-secondary-text` | `#b8500b` | Chữ cam cỡ nhỏ (cam gốc không đủ tương phản) |
| `--azb-dark` | `#262728` | Chữ đậm, chân trang |
| `--azb-gray-dark` | `#363839` | Nền chân trang |
| `--azb-light` | `#dfdfdf` | Viền, đường kẻ |
| `--azb-text` | `#393939` | Chữ thường |
| `--azb-bg-soft` | `#f3f6fa` | Nền vùng nội dung (tự chọn, không có ở azb.vn) |
| trạng thái | ổn `#198754`, chú ý `#ffc107`, vượt `#dc3545` | Luôn kèm chữ và biểu tượng, không chỉ màu |

**Chữ:** Roboto 400/500/700 và 300 nghiêng. Cỡ nền 16px. Số trong bảng dùng chữ số đều chiều rộng. Tiêu đề trang in hoa đậm màu xanh `#004c97` cỡ khoảng 27px, phần phụ chữ thường nghiêng nhạt, như "KINH NGHIỆM *của chúng tôi*" trên azb.vn, ví dụ "KẾ HOẠCH *tổng thể*".

**Bố cục:**
1. Thanh trên cao 40px, gradient ngang `#004c97 → #44a0dd`: bên phải là tên người dùng và menu tài khoản (đổi mật khẩu, đăng xuất).
2. Thanh logo và menu nền trắng, có bóng nhẹ: logo AZB bên trái; menu in hoa 16px/500 (TRANG CHỦ, DỰ ÁN, BÁO CÁO, NCR, QUẢN TRỊ, tuỳ quyền); mục đang chọn chữ cam kèm chấm cam.
3. Vùng nội dung: thanh dự án (tên, mã, nhãn trạng thái) và thanh bước B0–B7 (bước hiện tại nổi, bước xong có dấu ✓, bước chưa mở xám; B5 và B7 đã có trang từ 27/11/2026).
4. Dải gradient mảnh rồi chân trang nền `#363839`, chữ trắng: © AZB, số phiên bản phần mềm.

**Khổ điện thoại 375px:** menu thu thành nút ☰; thanh bước cuộn ngang; bảng rộng cuộn ngang trong khung riêng, cột đầu cố định; hộp thoại gần toàn màn hình; mọi nút cao tối thiểu 44px.

**Quy tắc giao diện (từ rule có sẵn):**
- Cấm `alert`, `confirm`, `prompt` gốc. Dùng `confirmBox`, `ask`, `askChoice`, `toast`. Nút chính ghi động từ cụ thể ("Xoá", "Gửi duyệt"), việc không hoàn tác bật `danger`.
- Không để lộ control mặc định của trình duyệt: ô chọn, ô ngày, nút chọn tệp đều là control tuỳ biến (skill `ui-controls`).
- Mọi chữ giao diện qua một chỗ duy nhất để sau này dịch được, dù đợt 1 chỉ tiếng Việt.
- Font Roboto đặt cục bộ trong dự án, **không gọi Google Fonts khi chạy** (máy chủ nội bộ có thể không có internet, và để không lộ thông tin truy cập). Việc lấy file font cần lão đại cho phép tải (Q10).
- Logo AZB do lão đại cấp hoặc cho phép tải từ azb.vn (Q10). Chưa có logo thì dùng chữ "AZB" tạm, ghi rõ trong `plan.md`.
- Tương tác trên nền gradient: chữ đặt phía xanh đậm; nếu chữ trắng trên `#44a0dd` không đủ 4.5:1 thì đổi điểm cuối gradient sang `#2e83c6`. Kiểm bằng công cụ khi làm.
- Chữ hướng dẫn, nhãn nút, thông báo lỗi, trạng thái rỗng viết theo skill `design:ux-copy`.

## 11. Bảo mật
- Mật khẩu chỉ lưu dạng băm một chiều, chọn thuật toán ở `plan.md`. Không ghi mật khẩu, khoá, dữ liệu thật vào mã, test, log hay commit.
- Dữ liệu ngân sách, hợp đồng, lãi dự kiến không gửi cho dịch vụ AI hay bên ngoài. Giao diện không tải thư viện hay font từ internet.
- Lọc theo quyền (dự án, nhóm code) **trước** khi trả dữ liệu, áp dụng cho danh sách, tìm kiếm, báo cáo, xuất Excel, tải tệp (R14).
- Chống CSRF, chống thử mật khẩu hàng loạt, phiên đăng nhập có hạn (001).
- Mọi câu truy vấn CSDL dùng tham số, không ghép chuỗi.
- Dữ liệu cá nhân nhạy cảm (lương cá nhân, CCCD, SĐT) **không lưu** trong đợt 1. Chấm công chỉ lưu tổng theo đội và ngày (006).
- File mẫu đặt trong `docs/mau/` phải ẩn số liệu thật.

## 12. Quy mô và hiệu năng (đề xuất)
Tối đa khoảng 100 người dùng, 30 dự án đang chạy, 20.000 dòng chi phí thực tế mỗi dự án. Trang danh sách mở trong ≤ 2 giây; chốt kỳ và sinh báo cáo kỳ ≤ 10 giây ở mức này. Con số cần lão đại xác nhận (Q13).

## 13. Tiêu chí chấp nhận chung
- **TC-G1** Quét `frontend/` không còn `alert(`, `confirm(`, `prompt(` gốc, kể cả `window.confirm(`, và không có hàm cục bộ trùng ba tên này (`test_no_native_dialogs`).
- **TC-G2** Mọi API trừ đăng nhập và kiểm tra sống trả 401 khi chưa đăng nhập.
- **TC-G3** Với hai người dùng khác phạm vi (khác dự án, hoặc khác nhóm code), danh sách, tìm kiếm, xuất Excel và tải tệp chỉ trả dữ liệu thuộc phạm vi của từng người; gọi trực tiếp một `id` ngoài phạm vi trả 403/404.
- **TC-G4** Ở khổ 375px không trang nào tràn ngang; nút và ô bấm cao ≥ 44px.
- **TC-G5** Mở mọi trang không phát sinh yêu cầu tới máy chủ ngoài (font, CDN).
- **TC-G6** Tổng cha bằng tổng con tuyệt đối ở mọi báo cáo; không có sai số làm tròn (kiểm bằng dữ liệu có 3 dòng chia không đều).
- **TC-G7** Ngày hiển thị `dd/mm/yyyy`, số tiền có dấu chấm ngăn nghìn.
- **TC-G8** Mọi thao tác ghi tạo đúng một bản ghi nhật ký có người, thời điểm, hành động, đối tượng, giá trị trước và sau.
- **TC-G9** Không có API xoá cứng bản ghi nghiệp vụ.
- **TC-G10** Bộ test chạy bằng cơ sở dữ liệu tạm, không đọc `.env` thật, không phụ thuộc máy; toàn bộ xanh trước khi báo xong.
- **TC-G11** Mọi lỗi hiển thị cho người dùng bằng tiếng Việt, nêu cách sửa, không lộ thông tin nội bộ (đường dẫn, câu SQL, vết gọi hàm).
- **TC-G12** Hai người cùng sửa một bản ghi: người lưu sau nhận thông báo xung đột, dữ liệu của người lưu trước không bị ghi đè.

## 14. Câu hỏi còn mở
Giá trị "Mặc định" là điều em sẽ làm nếu lão đại chưa trả lời; sửa spec nếu lão đại chọn khác.

| ID | Câu hỏi | Mặc định | Ảnh hưởng |
|---|---|---|---|
| Q1 | Code 80 là gì? Code 60 (thầu phụ) do phòng nào phụ trách? | 80 để trống, tên và phòng nhập sau; 60 do P.CCM tổng hợp | 002, 004 |
| Q2 | "Bomsale" ở ô kết quả B0 nghĩa là gì? | Bảng bóc tách khối lượng theo giá bán (BOQ bán) theo mẫu ngân sách vận hành, code 10–70 | 003 |
| Q3 | Định dạng mã cấp 2–4 và danh sách mã cũ cần ánh xạ | Chuỗi duy nhất trong dự án, độ dài ≤ 30 ký tự, chờ file mẫu | 002, 006 |
| Q4 | Có file mẫu ngân sách vận hành (code 10–80) và file xuất Bravo, đã ẩn số liệu? | Lão đại sẽ gửi vào `docs/mau/`; chưa có thì cột Excel ghi "chờ file mẫu" | 003, 004, 006 |
| Q5 | Mỗi phòng có code trong Rev phải có người xác nhận, hay chỉ cần một trưởng phòng của phòng đó? | Cần ít nhất một TP của mỗi phòng có code số tiền > 0 | 004 |
| Q6 | Kỳ đã chốt có cần mở lại được không? | Không mở lại, chỉ bút toán điều chỉnh kỳ sau | 006 |
| Q7 | Giá trị hợp đồng gồm hay chưa gồm VAT? | Lưu giá chưa VAT và tỷ lệ VAT riêng | 003, 004 |
| Q8 | Dòng thực tế chưa được phòng kiểm tra có tính vào báo cáo kỳ không? | Có tính, nhưng tách riêng một cột "chưa kiểm tra" | 006, 007 |
| Q9 | Ngưỡng ⑥ (lệch kế hoạch so với thực tế) có dùng chung 5% với ngưỡng ⑤ không? | Hai ngưỡng riêng, cùng mặc định 5%, chỉnh được | 002, 007 |
| Q10 | **Đã trả lời 26/11/2026:** logo sao chép cục bộ từ `azb-brain/frontend` (không tải internet); font Roboto tải một lần từ Google Fonts rồi lưu trong dự án, em hỏi lại tên tệp, nguồn, dung lượng ngay trước khi tải | – | 000 mục 10 |
| Q11 | Máy chủ nội bộ chạy HTTPS không? Có máy chủ gửi email (SMTP) không? Có phần mềm diệt virus quét tệp tải lên không? | HTTP trong LAN, không email, không quét thêm; đặt lại mật khẩu do QT làm | 001, 003 |
| Q12 | Mã dự án có định dạng chuẩn của AZB không? | Chuỗi duy nhất ≤ 20 ký tự do người tạo nhập | 002 |
| Q13 | Quy mô thật: bao nhiêu người dùng, dự án đồng thời? | Như mục 12 | toàn bộ |
| Q14 | Cho phép Tổng GĐ xem tổng quan nhiều dự án trên một trang? | Có, trang "Trang chủ" gom cảnh báo mọi dự án được xem | 007 |
| Q15 | Với các code ngoài 30 (nhân công, máy, thầu phụ, chung…), nguồn chính tính chi phí là Bravo hay Excel công trường? Nguồn còn lại chỉ để đối chiếu | Bravo là nguồn chính, Excel công trường để đối chiếu; code 30 tính theo phiếu xuất kho | 006, 007 |
| Q16 | Ngưỡng ⑤/⑥ và NCR tính ở code cấp 1 hay sâu hơn? | Cấp 1 (10–80); cấp dưới chỉ hiển thị mức, không mở NCR | 007 |
| Q17 | DT, KT, MH không thuộc phòng nào: có thấy toàn bộ cây mã không? | Có, chỉ thấy tên mã; số liệu vẫn theo quyền riêng. **Đã duyệt 26/11/2026** | 002 |
| Q18 | Danh sách nguồn ánh xạ và đơn vị tính ban đầu | Nguồn: Bravo, Excel công trường, mã cũ, khác. Đơn vị: m, m2, m3, kg, tấn, cái, bộ, ca, giờ, công, tháng, trọn gói. Đã duyệt kèm plan 26/11/2026, thêm bớt được | 002 |
