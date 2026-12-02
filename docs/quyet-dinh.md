# Nhật ký quyết định CCM

Mỗi dòng là một quyết định có ngày, người quyết và lý do. Hành vi phần mềm đổi thì sửa spec trước, rồi ghi một dòng vào đây.

## 26/11/2026: lão đại quyết khi duyệt hướng làm đặc tả
| Quyết định | Lý do | Spec |
|---|---|---|
| Đợt 1 làm nền tảng + B0 → B4 | Đúng giai đoạn 1 trong lộ trình; B5, B7 để sau vì team chưa chốt hết nghiệp vụ (đã làm bổ sung 27/11/2026, xem cuối file) | 000 |
| Đưa **B6 bản tối giản** vào đợt 1 (spec 008) | KH chi tiết đã duyệt bị khoá, không có B6 thì người dùng không sửa được khi tiến độ lệch | 008 |
| Chạy trên máy chủ nội bộ AZB; Python FastAPI; giao diện HTML/JS thuần; SQLite khi phát triển, PostgreSQL khi chạy thật | Dữ liệu ngân sách không ra ngoài công ty; đúng quy ước frontend không framework | 000 |
| Tài khoản riêng, phân quyền theo vai trò, dự án và nhóm code | Phòng nào chỉ thấy và sửa code của phòng đó | 001 |
| Dữ liệu Bravo nhập bằng file Excel xuất ra | An toàn, không đụng CSDL kế toán, dễ làm | 006 |
| Ngưỡng ⑤/⑥ mặc định 5%, chỉnh được theo dự án | Team chưa trả lời; số này cấu hình được nên đổi sau không phải sửa mã | 002, 007 |
| NCR tự mở khi code vượt ngưỡng, PM/SM duyệt đóng | Khớp việc "mở và đóng NCR các chi phí vượt" trong tài liệu team | 007 |
| 1 dự án = 1 hợp đồng, chỉ VND | Đơn giản nhất cho đợt 1; VO là phụ lục xử lý ở B5 | 003 |
| Lão đại sẽ gửi file mẫu đã ẩn số liệu thật vào `docs/mau/` | Cột Excel phải theo mẫu thật, không đoán | 003, 004, 006 |
| Chi phí vật tư (code 30) tính **khi xuất kho** dùng cho công trình | Sát mức tiêu hao thật, tránh tính sớm khi mua dự trữ | 006 |
| B1: phòng có code xác nhận phần mình → PM/SM → Tổng GĐ. B2 và B6: PM/SM duyệt | Khớp chuỗi duyệt team ghi: QS lập, PM/SM và trưởng phòng duyệt, Tổng GĐ duyệt cuối | 004, 005, 008 |
| KH chi tiết nhập theo **tuần**, chốt và so sánh **2 tuần một kỳ**, xem gộp theo tháng | Team ghi "tuần/tháng" cho kế hoạch và "2 tuần/lần" cho kỳ; tuần là đơn vị nhỏ nhất ghép được cả hai | 005 |

## 26/11/2026: giao diện theo azb.vn
Lấy từ trang azb.vn ngày 26/11/2026: xanh `#004c97`, cam `#f47a20`, xanh nhạt `#44a0dd`, chữ `#393939`, Roboto, tiêu đề in hoa đậm màu xanh, menu in hoa có chấm cam ở mục đang chọn, dải gradient xanh, chân trang nền tối. Lão đại yêu cầu "giao diện theo azb.vn". Chi tiết ở `specs/000-tong-quan/spec.md` mục 10 và `.claude/rules/giao-dien-azb.md`.

## 26/11/2026: lão đại duyệt spec đợt 1
Duyệt `spec.md` của 000–008. Các câu hỏi Q1–Q16 chưa trả lời được duyệt kèm giá trị mặc định ghi ở spec 000 mục 14; lão đại trả lời khác thì sửa spec trước.

## 26/11/2026: quyết định công nghệ khi lập plan 001
| Quyết định | Lý do | Ai quyết |
|---|---|---|
| Truy cập dữ liệu bằng **SQLAlchemy 2.0 + Alembic** | Một mã chạy cả SQLite và PostgreSQL; nâng cấp cấu trúc bảng có kiểm soát | Lão đại |
| PostgreSQL **chưa quyết** đặt ở đâu; làm SQLite trước, chuyển PostgreSQL ở giai đoạn triển khai | Chưa biết máy chủ nào; tránh chờ hạ tầng | Lão đại |
| Logo sao chép cục bộ từ `azb-brain/frontend/logo.png` và `logo-white.png` | Đã có sẵn trên máy, không tải internet | Lão đại |
| Font Roboto tải một lần từ Google Fonts rồi lưu trong dự án; em hỏi lại tên tệp, nguồn, dung lượng ngay trước khi tải | Chạy không cần internet, đúng font azb.vn | Lão đại |
| Băm mật khẩu bằng **scrypt của thư viện chuẩn** (N=2^15, r=8, p=3), không thêm thư viện | Cùng cách azb-brain đang dùng, tham số mạnh hơn, không thêm phụ thuộc | Em (chờ duyệt plan) |
| Bổ sung spec 001: lệnh tạo QT đầu tiên, luôn còn ít nhất một QT (TC17, TC18) | Không để tài khoản mặc định; không tự khoá mình khỏi hệ thống | Em (chờ duyệt plan) |
| Cổng chạy 8100 (azb-brain đang dùng 8000) | Chạy song song được | Em |

## 26/11/2026: lão đại duyệt plan 001
Duyệt `specs/001-nen-tang/plan.md`, gồm băm mật khẩu bằng scrypt chuẩn, bổ sung TC17 và TC18 vào spec 001, cổng 8100. Em viết `tasks.md` 001, chờ duyệt rồi mới code.

## 26/11/2026: quyết định trong lúc làm spec 001
| Quyết định | Lý do | Ai quyết |
|---|---|---|
| Cho phép cài gói Python từ PyPI và tải 6 tệp font Roboto (132 KB) từ Google Fonts | Cần để chạy được và đúng font azb.vn; chạy xong không gọi internet | Lão đại |
| **Không cài Playwright**; kiểm 375px bằng trình duyệt trong app, ghi vào `docs/kiem-tra-375px.md` | Tránh tải trình duyệt vài trăm MB; chấp nhận chưa có test tự động chạy trình duyệt | Lão đại |
| Điểm cuối gradient thanh trên `#44a0dd` → `#2a76b5`; chữ cam nhỏ dùng `#b8500b` | Màu gốc của azb.vn chỉ đạt 2,87:1 và 2,74:1 với chữ; đã đo | Em (đo, ghi ở `tokens.css`) |
| Chữ phụ `--muted` `#5d6876`; viền ô nhập `--control-border` `#7f8b9c` | Đạt WCAG 1.4.3 và 1.4.11 (số đo ở `docs/ra-soat-001.md`) | Em |
| Làm thêm trang Phòng ban, `GET /api/roles`, cờ quyền ở `/api/auth/me` | Spec 001 mục 2 yêu cầu QT quản lý phòng ban qua giao diện; tránh chép danh sách vai trò vào JS | Em |
| Ô gán vai trò bắt đầu trống, gán quản trị phải xác nhận | Vai trò đầu danh sách là quản trị hệ thống, bấm nhầm là cấp quyền cao nhất | Em |
| Lệnh `create-admin` làm sau bảng vai trò (đổi thứ tự T016 sau T018) | Cần bảng `role_assignments` để gán QT | Em |
| Skill `security-review` không chạy được (kho chưa có `origin`); em tự rà theo danh sách và ghi rõ trong `docs/ra-soat-001.md` | Không thể tuyên bố đã có kết quả của công cụ quét | Em |
| (26/11/2026) Thêm spec 009: tự đăng ký tài khoản, chờ QT duyệt (chưa có vai trò, email đúng tên miền công ty); sửa 001 mục 2 "không có tự đăng ký" | Lão đại thấy chỉ QT tạo tài khoản là bất tiện; chọn kiểu "đăng ký rồi chờ duyệt" để giữ phân quyền | Lão đại (duyệt 26/11/2026) |
| (26/11/2026) Plan 009: yêu cầu đăng ký ở bảng riêng `registration_requests` (chưa tạo `users` tới khi duyệt); phản hồi trung tính khi email đã có; giới hạn 5 lần/giờ theo IP; yêu cầu bị từ chối không tự đăng ký lại | Không đường nào để tài khoản chưa duyệt vào hệ thống, không lộ email nào có trong hệ thống, chống nộp hàng loạt | Em (plan duyệt 26/11/2026) |

## 26/11/2026: lão đại duyệt plan 002
Duyệt `specs/002-du-an-ma-chi-phi/plan.md` cùng sáu điểm sửa spec. Đã sửa `specs/002-du-an-ma-chi-phi/spec.md` và `specs/000-tong-quan/spec.md` trước khi viết `tasks.md`.
| Quyết định | Lý do | Ai quyết |
|---|---|---|
| A1: nút danh mục chuẩn có **phòng phụ trách mặc định**, sao sang dự án khi tạo | Spec nói mỗi nút dự án gắn phòng nhưng không nói gắn từ đâu; không có mặc định thì mỗi dự án phải gắn tay hàng chục code | Lão đại duyệt |
| A2/Q17: **DT, KT, MH thấy toàn bộ cây mã** (chỉ tên mã); CT, TP, NV chỉ thấy code của phòng mình | Họ không thuộc phòng nào nên nếu không sẽ thấy cây rỗng, không nhập được hợp đồng và chi phí. Cần đổi `get_scope()` của 001 | Lão đại duyệt |
| A3: quyền sửa **danh mục chuẩn** (QT, TP/NV của P.CCM) tách khỏi **cây mã dự án và ánh xạ** (QT, QS, TP/NV của P.CCM); thêm hàng "Xem cây mã của dự án" ở bảng quyền 000 mục 7 | Spec 002 đã nói hai mức khác nhau, bảng quyền chỉ có một hàng | Lão đại duyệt |
| A4: cột Excel là **cột tạm** cho tới khi có file mẫu (Q4); máy chủ tự sinh tệp mẫu | Không đoán cột của công ty; đổi cột chỉ sửa một bảng khai | Lão đại duyệt |
| A5: thêm TC13–TC18 vào spec 002 | Giới hạn tệp, đặt PM/SM, ngừng dùng nhánh, chuyển nút, thùng rác, quyền danh mục cần tiêu chí đo được | Lão đại duyệt |
| A6/Q12: mã dự án chữ hoa, `A-Z 0-9 - _ .`, 2–20 ký tự, không phân biệt hoa thường; phần trăm lưu số nguyên "phần vạn" | Q12 chưa có trả lời; tránh sai số số thực khi so ngưỡng | Lão đại duyệt |
| Q18: nguồn ánh xạ (Bravo, Excel công trường, mã cũ, khác) và đơn vị tính (m, m2, m3, kg, tấn, cái, bộ, ca, giờ, công, tháng, trọn gói) dùng đề xuất của em | Thêm bớt được bằng cách sửa một hằng số | Lão đại duyệt |
| D1: PM/SM vừa là cột `pm_user_id` vừa là vai trò PM; **đổi PM/SM không tự gỡ PM cũ** | Quyền vẫn có một nguồn; tránh làm mất quyền duyệt của PM phụ | Em (chờ duyệt cùng plan, đã duyệt) |

## 26/11/2026: quyết định trong lúc làm spec 002
| Quyết định | Lý do | Ai quyết |
|---|---|---|
| Mã (dự án, nút, mã nguồn) tự `strip` khoảng trắng đầu cuối, không từ chối | Thân thiện hơn khi nhập từ Excel; mã rỗng, quá dài, có ký tự điều khiển vẫn bị từ chối | Em |
| Mã cấp 1 là số 71 đến 80 không có con cấp 2; gốc ngoài dải 10–80 (do QT cho phép) không bị hạn chế cấp 2 và cấp 4 | Đúng chữ của spec ("cấp 2 dưới code 10–70"); spec chưa nói ý nghĩa của gốc ngoài dải | Em |
| Ánh xạ và nút con chỉ chặn **xoá**, không coi là "số liệu" khoá đổi mã | Ánh xạ trỏ vào nút theo id, đổi mã nút không làm hỏng ánh xạ | Em |
| Hộp thoại tạo dự án là một hộp ba mục cuộn được, không phải ba bước | Đơn giản hơn cho bàn phím và trình đọc màn hình, không đổi hành vi | Em |
| Nhập Excel ghi hàng loạt không qua kiểm từng dòng lần hai | `create_node` từng dòng đọc lại cả cây, chậm; đã kiểm đủ ở bước xem trước và chạy lại ở bước nhập | Em |
| Thùng rác thêm `restore_guard` và quyền khôi phục cho loại không thuộc dự án; người sửa danh mục chuẩn xem thùng rác không cần chọn dự án | Không khôi phục nút con khi nút cha còn trong thùng rác; mã chuẩn không thuộc dự án nào | Em |
| Hàng được chọn ở cây có thanh xanh đậm bên trái | Viền nhạt chỉ 1,5:1, chưa đạt 3:1 của WCAG 1.4.11 | Em (đo) |
| `defusedxml` chưa cài; ghi vào rủi ro còn lại của `docs/ra-soat-002.md` | Không thêm gói khi chưa được phép; có giới hạn giải nén làm lớp chặn | Em |

## 26/11/2026: quản trị hệ thống có toàn quyền
| Quyết định | Lý do | Spec |
|---|---|---|
| QT làm được mọi hành động ở mọi dự án (`can()` trả đúng cho QT); bỏ câu "không có quyền duyệt nghiệp vụ" ở spec 000 mục 6 | Admin vào B3 bị báo "chưa có quyền"; lão đại muốn admin toàn quyền. Việc duyệt vẫn ghi nhật ký kiểm toán | Lão đại |

## Giả định em chọn, **chưa được lão đại xác nhận**
Danh sách Q1–Q16 và giá trị mặc định ở `specs/000-tong-quan/spec.md` mục 14. Ví dụ: chỉ tiếng Việt, ngưỡng ⑥ riêng cùng mặc định 5%, ngưỡng tính ở code cấp 1, nguồn chi phí chính là Bravo, không mở lại kỳ đã chốt, dòng chưa kiểm tra vẫn tính vào báo cáo. Lão đại trả lời xong thì sửa spec và chuyển dòng tương ứng lên bảng trên.
- 26/11/2026: làm mới giao diện hiện đại (bo góc lớn, bóng mềm, menu dạng viên thuốc, bảng gọn). Chỉ đổi CSS, token màu thương hiệu giữ nguyên.
- 26/11/2026: thêm lớp giao diện công nghệ (nền xanh mực + lưới mờ cho đầu trang/thanh trên/chân trang, điểm sáng lục lam, nút chính phát sáng khi rê). Màu thương hiệu AZB giữ nguyên.
- 26/11/2026: trang chủ thành bảng điều khiển (dải số liệu, thẻ dự án, hiệu ứng động có tôn trọng giảm chuyển động); thay bảng dự án bằng thẻ.
- 26/11/2026: thêm giao diện tối (nút đổi ở thanh trên, nhớ lựa chọn, mặc định sáng) để so sánh với giao diện sáng.

## 26/11/2026: quyết định trong lúc làm spec 003–008
| Quyết định | Lý do | Ai quyết |
|---|---|---|
| Làm 003–008 trên một nhánh, mỗi spec một commit, không chờ duyệt từng bước | Lão đại yêu cầu "viết hết các tính năng còn lại" | Lão đại |
| Số phiên bản KH chi tiết mới = số lớn nhất (kể cả thùng rác) + 1 | Khôi phục bản nháp đã bỏ không đụng số | Em |
| Từ v2, tổng các tuần của một lá không được vượt ngân sách lá | Đổi ngân sách thuộc B5, B6 chỉ chia lại | Em |
| Chốt kỳ gọi `CLOSE_HOOKS` trong cùng giao dịch; hook lỗi thì kỳ vẫn Mở | Đúng 006 mục 10 và TC19 | Em |
| Bảng đếm ở bảng điều khiển tính theo mã cấp 1 | Q16: ngưỡng và NCR tính ở cấp 1 | Em |
| Chấm công chỉ có số công và số tiền theo đội và ngày | Không lưu dữ liệu cá nhân công nhân | Em |
| Cột Excel của B0–B3 là cột tạm | Chưa có file mẫu thật (Q4) | Em |
| Chưa làm: NCR đính kèm tệp, khôi phục phiếu kho từ Thùng rác, TC23/TC24 hiệu năng | Ghi ở `tasks.md` từng spec | Em |
- 27/11/2026: đưa B0–B4 và NCR ra thanh menu chính (nhãn ngắn: B0 Hợp đồng, B1 Ngân sách, B2 Kế hoạch...); nhóm "Dự án đang chọn" chỉ còn Thông tin dự án, Mã chi phí, Ánh xạ mã. Lão đại yêu cầu.
- 27/11/2026: Đổi diện mạo sang "Bản vẽ thi công" (skin.css), cam = vị trí hiện tại; thêm quy trình thiết kế dùng skill (rules/thiet-ke-giao-dien.md). Lý do: lão đại thấy giao diện cũ kiểu kính + lục lam chung chung.
- 27/11/2026: Đổi bố cục sang thanh bên trái (nhóm Chung / Các bước quản lý chi phí / Dự án đang chọn / Quản trị), thanh trên chỉ còn ô chọn dự án; bỏ thanh bước B0–B7 nằm ngang vì đường ray ở thanh bên đã thay thế. Lý do: menu ngang 13 mục chật, các bước nghiệp vụ lẫn với mục chung. Thêm hiệu ứng chuyển trang nhẹ.
- 27/11/2026: Làm đầy đủ B5 (spec 010) và B7 (spec 011) theo lời lão đại "làm hết làm đầy đủ"; gộp spec, plan, tasks làm một lượt, không chờ duyệt từng bước. Điều em tự chọn (chờ lão đại xác nhận):
  - B5 không có bước lấy ý kiến phòng như B1 (chỉ PM/SM rồi Tổng GĐ duyệt) để giữ gọn; phòng thấy Rev mới sau khi duyệt.
  - Phiếu có hai loại: **VO** (hợp đồng tăng, không âm) và **code vượt** (hợp đồng không đổi). Rev mới lưu giá trị hợp đồng riêng (`revs.contract_value`); hợp đồng ở B0 giữ nguyên số ban đầu.
  - Duyệt phiếu áp lại lên Rev hiệu lực lúc đó; code sẽ âm thì chặn. Phiếu Nháp bỏ được (vào Thùng rác) để không chặn việc đóng dự án.
  - B7: đóng dự án cần hết phiếu B5 chưa duyệt, phiên bản B6 đang mở, NCR chưa đóng, kỳ có dòng chi phí chưa chốt; gửi duyệt thì **chụp số liệu**; duyệt cuối kiểm lại điều kiện. Dự án `DONG` không có đường mở lại.
  - Quyền mới: `b5.draft` QS, `b5.approve_pm` PM, `b5.approve_final` TGD, `b7.draft` QS và KT, `b7.approve_pm` PM, `b7.approve_final` TGD (đã thêm vào spec 000 mục 7 và test bảng quyền).
  - B6 có trang riêng trên đường ray (`/du-an/b6`) nhưng dùng lại màn hình B2.
  - B6 tạo phiên bản mới dựa trên Rev hiệu lực hiện tại (sau B5 là Rev02).
- 27/11/2026: Bỏ BOQ và dự toán dự thầu nhập tay khỏi B0 (giao diện, điều kiện gửi bàn giao, lãi sơ bộ, nhập Excel) vì khách gửi file đính kèm. Tệp đính kèm thành phần chính: nhiều tệp một lượt, thêm loại BOQ hợp đồng. Danh sách kiểm còn 3 mục. B1 bỏ lựa chọn lấy từ dự toán. Dữ liệu và API cũ giữ lại, không xoá.
- 27/11/2026: Thanh bước B0–B7 ở thanh bên hiện đủ cho mọi người nhưng theo vai trò: bước mà vai trò của người này ở dự án đang chọn có việc làm thì sáng; bước chỉ xem thì chữ mờ nhẹ, ghi "Chỉ xem", vẫn bấm vào xem được (hướng C, lão đại chọn). QT thấy sáng hết. Quyền theo bước (`step_access`, `STEP_ACTIONS` ở `backend/services/projects.py`) tính từ ma trận quyền ở `permissions.py`, trả kèm danh sách và chi tiết dự án. Chưa làm: chấm "đang chờ bạn xử lý" (cần dữ liệu việc đang chờ ai duyệt, để đợt sau); chưa có dữ liệu "dự án đang ở bước nào" nên dấu cam vẫn là trang đang mở.
- 28/11/2026: Thêm đính kèm bằng đường link ở B0 (nút "Thêm đường link" cạnh "Đính kèm tệp"; Drive, SharePoint...). Chỉ nhận http/https, cột mới `attachments.url` (migration 0010), tính như tệp cùng loại khi kiểm bàn giao, không tải nội dung link. Lão đại yêu cầu.
- 28/11/2026: Link đính kèm B0 bỏ ô tên hiển thị và ghi chú; thay bằng bảng tích các loại tài liệu có trong link (cột `link_kinds`, migration 0012), vì link trỏ tới nơi đã chứa hồ sơ tổng hợp. Lão đại yêu cầu.
- 27/11/2026: Thêm spec 012 Thư viện mẫu (thư mục và file mẫu theo bước B0–B7, làm ngay trên giao diện). Lão đại chốt: dùng chung cả hệ thống; có sẵn 8 thư mục B0–B7 và tự tạo thêm thư mục con; chỉ QT, Phòng dự thầu và phòng CCM được ghi (lão đại bổ sung CCM 27/11/2026), người khác chỉ xem. Lý do: chị Phòng dự thầu cần bỏ file mẫu theo từng bước (BOQ CĐT .xlsm, điều kiện thanh toán, HĐ + BOQ) để lão đại biết dựng theo mục nào. Spec chờ duyệt; đề xuất nhận thêm `.xlsm` (chỉ ở thư viện mẫu).
- 27/11/2026: Duyệt plan và tasks spec 012; bắt đầu code. Sửa spec 000 mục 7 (thêm quyền xem và ghi thư viện mẫu) và R10 (ngoại lệ `.xlsm` chỉ ở thư viện mẫu). Cơ chế quyền thêm 3 cờ (`anywhere_roles`, `ccm_members`, `any_role`) cho quyền hệ thống không gắn dự án.

## 27/11/2026: chống lỗi "Hệ thống gặp sự cố" do CSDL cũ/trống
| Quyết định | Lý do |
|---|---|
| Máy chủ kiểm bản CSDL lúc khởi động; SQLite tự sao lưu rồi nâng cấp, CSDL khác dừng và báo chạy `migrate.bat` (`backend/schema_check.py`) | Lỗi 500 mã E-... lặp lại vì CSDL thiếu bảng/cột (worktree mới, quên migrate); lão đại yêu cầu sửa gốc và lập rule |
| Lỗi thiếu bảng/cột giữa chừng trả 503 `schema_outdated` thay vì "sự cố" mơ hồ | Người dùng và quản trị thấy ngay nguyên nhân và cách sửa |
| Quy tắc ghi ở `.claude/rules/co-so-du-lieu.md`; test giữ: `tests/test_schema_check.py` | Tránh lặp lại |
- 27/11/2026: Nhập Excel (mã chi phí, B1, B2, B3) nhận thêm `.xlsm` vì file ngân sách thực tế (VIHC0326-NET BUDGET) là .xlsm. Lão đại duyệt. Máy chủ chỉ đọc số liệu bằng openpyxl, không chạy macro; vẫn chặn .xls/.csv, kiểm chữ ký ZIP và xl/workbook.xml. Sửa spec 006 TC9, hướng dẫn 06, ra-soat-002.
- 27/11/2026: Đính kèm B0 cũng nhận `.xlsm` (file NET BUDGET của chủ đầu tư), chỉ lưu và tải về, không chạy macro. Mở rộng ngoại lệ R10 từ thư viện mẫu sang đính kèm B0.
- 27/11/2026: Bấm tên tệp đính kèm (B0) và tên file thư viện mẫu để mở xem. Chỉ PDF và ảnh (png, jpg) mở inline ở tab mới qua `?view=1`; xlsm, xlsx, docx, dwg... vẫn ép tải về (không chạy macro, không để trình duyệt tự mở). Máy chủ quyết định theo đuôi (`files.serve`), kiểu nội dung cố định theo đuôi, vẫn kiểm quyền như tải về. Test: `test_tc14_file_rules`, `test_tc7_download_is_permission_checked_and_not_in_web_dir`.

## 27/11/2026: B0 cho tệp tích nhiều loại
| Quyết định | Lý do | Spec |
|---|---|---|
| Mỗi tệp đính kèm ở B0 tích được một hoặc nhiều loại (như link), tái dùng cột `link_kinds`, không cần migration; máy chủ nhận `kind` là danh sách cách nhau bằng dấu phẩy | Khách gửi một PDF tổng hợp hợp đồng và BOQ; chọn một loại thì thiếu mục kiểm, phải đính kèm hai lần (lão đại yêu cầu 27/11/2026) | 003 |

## 27/11/2026: Tách quy trình B0–B7 khỏi các chức năng ở thanh bên
| Quyết định | Lý do | Spec |
|---|---|---|
| Thanh bên chia: Chung → Dự án đang chọn (thẻ dự án + Thông tin dự án) → Thiết lập dữ liệu nền (Mã chi phí, Ánh xạ mã) → Các bước quản lý chi phí (B0–B7) → Quản trị. NCR là mục con của B4, bấm vào thì B4 vẫn nằm trong đường ray. Chỉ đổi cách bố trí, không đổi đường dẫn hay quyền | Bước có thứ tự và trạng thái, chức năng thì không; NCR thuộc B4; Mã chi phí là dữ liệu phải có trước B1. Lão đại giao em quyết theo đề xuất (câu hỏi NCR và Thiết lập chưa trả lời, dùng mặc định) | 000 mục 10 |

- 27/11/2026: Số phiên bản KH chi tiết (B2/B6) chỉ tính bản chưa xoá: bỏ nháp v2 rồi tạo lại thì ra v2 (trước đây nhảy lên v3/v4 vì tính cả thùng rác). Chỉ mục `uq_plan_versions_number` chỉ xét bản chưa xoá (migration 0014); khôi phục bản cũ mà số đã bị chiếm thì được đánh số lại kế tiếp.

- 27/11/2026: Migration 0015 đánh số lại các phiên bản KH chi tiết chưa xoá cho liên tục (v1, v5 thành v1, v2); dữ liệu cũ có lỗ hổng do trước đây đếm cả bản đã xoá. Bản trong thùng rác giữ số cũ, khôi phục mà trùng số thì tự đánh số tiếp. Lão đại chọn 27/11/2026.
- 28/11/2026: Hộp "So với bản trước" của B2 gom các tuần liền nhau có cùng mức đổi thành một dòng bảng (hàm thuần `groupChanges` ở `frontend/static/js/compare-plan.js`, dựng bảng ở `ui/plan-compare.js`), thêm tên hạng mục (máy chủ trả `name`), tóm tắt tổng chênh ở đầu; bỏ danh sách từng tuần lặp lại. Nhãn "Tổng đổi" đổi thành "Tổng hạng mục đổi". Tăng/giảm có mũi tên và dấu, không chỉ màu. Không đổi quyền hay dữ liệu.
- 01/12/2026: Thêm mô-đun QLTC theo sổ tay lão đại cung cấp, dặn "y chang, làm thêm được, bớt thì không" (`specs/013-.../doi-chieu-so-tay.md`). Spec 013 làm phần nền, duyệt gộp spec/plan/tasks theo lời "làm 013 luôn". Quyết định riêng: (1) bộ máy duyệt chụp lại các bước lúc gửi, quy trình sửa sau không ảnh hưởng hồ sơ đang chạy; (2) "trả về cấp bậc" do quy trình quy định, người duyệt không chọn (đúng sổ tay mục 1.2); (3) người gửi không tự duyệt hồ sơ của mình, QT là ngoại lệ như quy ước chung; (4) bước quy trình bị bỏ chỉ tắt (`active`), không xoá cứng; (5) nhập Excel bảng khối lượng dời sang 016, 013 chỉ giao bộ công thức và kiểm STT; (6) tên quy trình, bộ phận, số ngày nạp sẵn chỉ là mẫu (Q20), chờ AZB chốt.
- 01/12/2026: Spec 014 (KHKK), duyệt gộp theo lệnh "làm 014 tiếp". Quyết định riêng: (1) **trạng thái hồ sơ suy từ lần duyệt** (013), không có cột trạng thái riêng, nên hồ sơ không thể "đã duyệt" mà không có lần duyệt; (2) "chỉ sửa hồ sơ do mình lập và chưa gửi duyệt" (sổ tay 12.1) làm đúng nghĩa, QT ngoại lệ về người lập; CHT gửi duyệt nhưng không sửa hồ sơ của người khác; (3) bản cập nhật là một dòng mới trong cùng chuỗi (cùng số, tăng số bản), chỉ tạo từ bản mới nhất đã duyệt, mỗi chuỗi một nháp; (4) phòng CCM (TP/NV) được xem KHKK, vì phải xem mới đính kèm được bản đã ký (lỗi phát hiện khi viết test); (5) tệp mẫu Excel dùng một dòng tiêu đề của khung nhập chung, không làm hai dòng vàng như sổ tay (cải tiến, đã ghi ở mục "cải tiến được phép"); (6) dòng chi tiết theo cột: STT, Đối tác, Nội dung, Giá trị ký kết dự kiến, Giá trị dự trù thanh toán, Ghi chú (sổ tay không có ảnh cột, chờ lão đại đối chiếu mẫu thật).
- 01/12/2026: Spec 016 (hợp đồng và phụ lục), duyệt gộp theo lệnh "làm 016". Quyết định riêng: (1) hợp đồng và phụ lục **chung một bảng** (`kind`, `parent_id`) để cùng quy trình duyệt loại HD, không trùng `doc_id` ở bộ máy duyệt; (2) **thành tiền, giá trị, VAT, bảo hành, tổng không lưu**, tính khi đọc nên không lệch; giá trị hợp đồng **tự cập nhật** khi đổi bảng đơn giá (bỏ thao tác "xoá và chọn lại Phụ lục A" của sổ tay, cải tiến); (3) dòng có dòng con trong bảng đơn giá là dòng nhóm (tổng các con), công thức `=[x]` dùng thành tiền của dòng STT x, kiểm vòng và thiếu chỉ tiêu ngay khi lưu, kể cả khi xoá dòng đang được tham chiếu; (4) giá trị bảng = tổng các dòng cấp cao nhất; phụ lục: tổng = hợp đồng + điều chỉnh các phụ lục đã duyệt trước + điều chỉnh của phụ lục này (sổ tay mô tả "điều chỉnh so với hợp đồng và các PLHĐ đã ký"); (5) "Giá trị PLHĐ" (STT 19) = giá trị bảng của phụ lục, chỉ để tham khảo, không cộng vào tổng; chờ lão đại xác nhận cách hiểu; (6) phương thức thanh toán: tổng tỉ lệ không quá 100% (không bắt đúng 100%); (7) chỉ lập phụ lục khi hợp đồng đã duyệt, và phụ lục sau chỉ khi phụ lục trước đã duyệt (sổ tay 12.1); (8) cột Công thức của tệp Excel cho phép bỏ dấu "=" vì Excel hiểu ô bắt đầu bằng "=" là công thức của Excel; (9) quyền theo bảng sổ tay mục 11 thu gọn vào 4 quyền contract.* (lập/sửa gồm cả TP/NV phòng; trưởng phòng và nhân viên chỉ ở phạm vi dự án, chưa lọc theo phòng).
- 01/12/2026: Spec 017 (thanh toán), duyệt gộp theo lệnh "làm 017". Quyết định riêng (sổ tay mô tả công thức rất gọn nên em tự diễn giải, **chờ lão đại xác nhận**): (1) bill là khối lượng thi công **lũy kế đến kỳ này**; đề nghị thanh toán kỳ này = tổng GTTT đến kỳ này − đến kỳ trước; (2) tổng GTTT đến kỳ này = giá trị thực hiện lũy kế gồm VAT + tổng tạm ứng − tổng hoàn ứng; (3) tạm ứng tự: đợt 1 = giá trị phương thức "Tạm ứng" của hợp đồng (gồm VAT), đợt sau 0; hoàn ứng tự = min(tạm ứng chưa hoàn, tỉ lệ tạm ứng × phần giá trị thực hiện tăng trong kỳ); cả hai sửa tay được; (4) giữ lại bảo hành không trừ ở thanh toán, để quyết toán (018); (5) hạn mức vượt hợp đồng 10%/5% theo mốc 500 triệu (giao khoán `GK`) và 1 tỷ (loại khác) tính trên giá trị hợp đồng điều chỉnh gồm VAT, là hằng số trong mã (Q21); (6) "dự trù thanh toán" so với tổng dự trù của đối tác trong KHKK đã duyệt, so với giá trị thực hiện gồm VAT; (7) bill không có chức năng xoá dòng (sổ tay 5.3), dòng tải từ hợp đồng/đợt trước khoá, chỉ sửa khối lượng thi công; mua hàng và BCH xoá được dòng; (8) bản scan Thông báo thanh toán (CHT, Giám sát ký) là điều kiện gửi duyệt loại thầu phụ/NCC, do người có quyền gửi duyệt đính kèm dù không phải người lập; (9) thanh toán của phòng/ban **không thuộc dự án** (gói PB) chưa làm (Q25), 017 chỉ thanh toán trong dự án; đội nhóm và thầu phụ/NCC dùng chung một màn hình; (10) kế toán (KT) được xem thanh toán; mua hàng tập trung chỉ vai trò MH lập/sửa/gửi.
- 01/12/2026: Spec 018 (quyết toán hợp đồng), duyệt gộp theo lệnh "làm 018". Quyết định riêng (sổ tay chỉ liệt kê 36 trường, em tự diễn giải công thức, **chờ lão đại xác nhận**): (1) mỗi hợp đồng đã duyệt có **một** hồ sơ quyết toán, lập khi hợp đồng có ít nhất một đợt thanh toán và **mọi đợt đã duyệt xong**; (2) bill quyết toán tải từ đợt thanh toán cuối, dòng tải khoá (chỉ sửa khối lượng quyết toán), không xoá dòng; (3) giá trị quyết toán = tổng bill (chưa VAT) cộng thuế của hợp đồng; phát sinh tăng giảm = giá trị quyết toán − (giá trị hợp đồng + phụ lục đã duyệt); (4) "trừ các đợt thanh toán trước" = tổng giá trị thanh toán đến kỳ cuối đã duyệt (gồm cả tạm ứng chưa hoàn); (5) giữ lại bảo hành = % bảo hành của hợp đồng × giá trị quyết toán gồm VAT; **có bảo lãnh thì không giữ lại**, giá trị bảo lãnh = % của phương thức thanh toán đánh dấu bảo lãnh (không có thì dùng % bảo hành); (6) số tiền phải thanh toán đợt này = giá trị quyết toán gồm VAT − đã thanh toán − giữ lại; **âm thì chặn gửi duyệt** (đã trả nhiều hơn giá trị quyết toán); (7) ngày kết thúc bảo hành = ngày bắt đầu (ngày nghiệm thu bàn giao, người lập nhập, bắt buộc để gửi duyệt) + số tháng bảo hành của hợp đồng; (8) dùng chung quyền thanh toán (`payment.view/edit/submit`), bản đã ký do phòng CCM đính kèm (`contract.attach`); (9) chưa làm: nhập Excel bill quyết toán (sổ tay chỉ nói tải từ đợt cuối), quyết toán cho phụ lục riêng, in Thông báo và Biên bản quyết toán (spec 019).
- 01/12/2026: Spec 019 (in, xuất, báo cáo), duyệt gộp theo lệnh "làm 019". Quyết định riêng: (1) tệp Word tạo bằng thư viện chuẩn (zipfile, `services/docx_min.py`), **không cài `python-docx`** để khỏi tải thêm gói; (2) **mẫu Word chính thức của AZB chưa có**, bố cục là bản trình bày chuẩn (quốc hiệu, thông tin, bảng, khối chữ ký), đổi mẫu chỉ sửa `services/qltc_print.py`; chưa mở thử bằng Microsoft Word; (3) in/xuất chỉ đọc nên không ghi nhật ký, quyền theo hồ sơ gốc (`contract.view`, `payment.view`); thông báo thanh toán chỉ cho loại thầu phụ/NCC/đội nhóm, mua hàng và BCH chỉ xuất Excel; (4) báo cáo hợp đồng cần `profit.view` (QS, PM, TGĐ, TP/NV CCM; **CHT chưa có quyền này**, sổ tay nhắc CHT nên cần lão đại quyết có thêm không); (5) "báo cáo tài chính công trình" đầy đủ (doanh thu, chi phí, lãi) cần kế hoạch doanh thu chi phí của spec 015, chưa làm; 019 chỉ có báo cáo hợp đồng thầu phụ (giá trị, đã thanh toán, còn lại, quyết toán, bảo hành).
- 01/12/2026: Spec 015 (kế hoạch doanh thu chi phí, BCTC), duyệt gộp theo lệnh "làm 015". Quyết định riêng (sổ tay chỉ liệt kê 11 trường, em tự diễn giải, **chờ lão đại xác nhận**): (1) mỗi kế hoạch có hạng mục (nhập) và các dòng loại **DT doanh thu** hoặc **CP chi phí**; doanh thu, chi phí, lợi nhuận, tỉ suất lợi nhuận (phần vạn, làm tròn nửa lên; để trống khi doanh thu bằng 0, âm khi lỗ) **không lưu**, tính khi đọc; (2) dòng chi phí có thể gắn đối tác (để làm dự trù thanh toán), dòng doanh thu không gắn đối tác; giá trị không âm; (3) gửi duyệt cần ít nhất một dòng doanh thu; CHT hoặc Chủ trì dự án gửi (dùng chung quyền `khkk.*`), phòng CCM đính kèm bản đã ký; (4) cập nhật = tạo bản mới sao chép dòng, chỉ khi bản mới nhất đã duyệt; bản đã duyệt mới nhất của mỗi kế hoạch là bản có hiệu lực; (5) **nối với B1**: trang danh sách có phần đối chiếu tổng doanh thu, chi phí, lợi nhuận BCTC với giá trị hợp đồng và tổng ngân sách Rev hiệu lực, **chỉ thông tin, không chặn**; (6) **nối với thanh toán (017)**: dự trù thanh toán của đối tác lấy từ kế hoạch ký kết; chỉ khi kế hoạch ký kết không có hoặc bằng 0 mới lấy tổng dòng chi phí của đối tác ở BCTC đã duyệt; (7) chưa làm: tách dòng theo mã chi phí của B1 (BCTC hiện là bảng hạng mục tự do), cập nhật theo kiểu sửa trực tiếp cột giá trị trên bản đã duyệt (thay bằng bản mới).
| 01/12/2026 | Thanh bên gọn lại: trục chính (việc chung, thẻ dự án + đường ray B0–B7) luôn mở; Dữ liệu nền, Hợp đồng & thanh toán, Quản trị là nhóm gập, nhớ lựa chọn, tự bung theo trang đang mở. Thông tin dự án thành thẻ dự án bấm được; Thùng rác ghim chân. Chỉ đổi cách bố trí, không đổi đường dẫn hay quyền | Thanh bên có ~27 mục luôn mở, quá dài (lão đại phản ánh). Giữ nghiệp vụ chính ở trước mắt, việc phụ gập lại | 000 mục 10 |
| 01/12/2026 | Trang chủ có bảng báo cáo tổng các dự án (spec 020). Lão đại chọn: biểu đồ là **thanh so sánh** thời gian đã qua và chi phí thực tế (vạch đứng là kế hoạch luỹ kế, nhãn Ổn/Chú ý/Vượt dùng `level_of` của B4), tổng giá trị là **giá trị hợp đồng**, bấm dòng thì **chuyển sang Thông tin dự án**. Người không có quyền xem giá trị hợp đồng thấy dấu gạch; người chỉ thấy mã của phòng mình không thấy thanh chi phí (không đem ngân sách một phòng so với thời gian cả dự án) | Trang chủ chỉ có thẻ từng dự án, lãnh đạo không so được các dự án cạnh nhau | 020 |
| 02/12/2026 | Cột **Cập nhật** của bảng tổng (spec 020) đổi nghĩa: chỉ hiện ngày giờ dời Ngày hoàn thành dự kiến sang muộn hơn (dự án trễ), không phải ngày sửa thông tin dự án. Dời hạn bắt buộc nhập lý do (≥ 10 ký tự), hệ thống tự ghi ngày giờ, ngày cũ, lý do (migration 0022). Lão đại chọn phương án A. |
| 01/12/2026 | Spec 020 đổi lần 2 theo lão đại: tiến độ tách khỏi bảng thành khối riêng, mặc định **biểu đồ cột nhóm** (thời gian đã qua, kế hoạch luỹ kế, chi phí thực tế, thang 0–100 %), giữ Gantt làm cách xem thứ hai. Ba màu dãy lấy từ bảng màu dataviz đã kiểm; màu Ổn/Chú ý/Vượt chỉ dùng cho chấm kèm chữ, không làm màu dãy. Cột "Cập nhật" vẫn là mốc mới nhất giữa sửa dự án và chốt báo cáo kỳ (chờ lão đại quyết có đổi sang hoạt động mới nhất) | Bảng có Gantt quá rộng phải cuộn ngang; cột nhóm so được ba dãy trên cùng thang | 020 |
| 02/12/2026 | Đổi tên cột "Cập nhật" thành "Dời hạn lần cuối", hiện chip cam kèm ngày dời để không lẫn với cột Kết thúc. |
| 01/12/2026 | Khối tiến độ ở Trang chủ đổi theo lão đại: **không vẽ từng dự án nữa, chỉ một biểu đồ cột chung** (thời gian = tổng ngày đã qua / tổng ngày các dự án; kế hoạch và chi phí = tổng PV, AC / tổng ngân sách của các dự án đã chốt kỳ và người xem được phép thấy), bỏ nút Gantt ở Trang chủ. **Biểu đồ riêng từng dự án (cột + Gantt) chuyển vào trang Thông tin dự án**, lấy cùng `/dashboard/portfolio`. Mã: `totalRow()` ở `ui/portfolio-progress.js`, test `tests/js/total-row.test.mjs`. |
| 01/12/2026 | Gantt của spec 020 thiết kế lại theo lão đại ("xấu quá"): ba cột Dự án | thời gian | Đánh giá, lưới tháng và vạch hôm nay chạy suốt, phần còn lại của thanh gạch sọc, nhãn trục tự giãn tối đa 8 vạch; bỏ thanh chi phí mỏng trong dòng thời gian (chi phí so sánh ở biểu đồ cột, ghi số ở cột Đánh giá) | Bản cũ nhiều khoảng trống, nhãn trục chen nhau, dòng chữ dưới thanh rối | 020 |
- 02/12/2026: Trang chủ gọn lại (lão đại nhờ rà gom/bỏ): **bỏ lưới thẻ "Dự án của bạn"** vì trùng hệt bảng (cùng danh sách, cùng mở Thông tin dự án); sức khoẻ Ổn/Chú ý/Vượt, kỳ báo cáo và NCR của thẻ chuyển thành cột **Tình hình** của bảng tổng (spec 020, 7 cột; ẩn khi người xem không có số liệu tổng hợp). **Bỏ ô "Dự án của bạn"** (đếm lại số dòng bảng), **gộp hai ô NCR thành một** ("NCR đang mở", thành "NCR đang mở, N quá hạn" và đỏ khi có quá hạn). Dải số liệu thành hai ô mỏng một dòng; khối tiến độ gộp thu gọn. Không đổi API, quyền hay nghiệp vụ.
- 02/12/2026: Thêm 4 hiệu ứng học từ cuongmeai.com (lão đại yêu cầu): thanh tiến độ cuộn cam, thẻ số liệu nhấc + vệt sáng theo con trỏ, nút nhấc/co khi ấn, khối hiện dần khi cuộn. Cố ý bỏ băng chuyền logo, chữ bay, chớp con trỏ vì trái quy tắc không chạy lặp. Chỉ đổi CSS/JS, không đổi API hay nghiệp vụ; chi tiết ở `.claude/rules/thiet-ke-giao-dien.md`.
- 02/12/2026: Đợt 2 hiệu ứng theo lão đại ("cần animation nhiều vào"): thanh bên vào lần lượt, nền quét khi rê, tiêu đề và khối trang hiện lần lượt, gợn sóng nút, ánh quét nút chính, vòng sáng ô nhập, vạch cam dòng bảng, nhãn bật ra, số đếm từ 0, thẻ đăng nhập nổi lên, vòng sóng ở số việc chờ. Nới quy tắc "không chạy lặp" duy nhất cho vòng sóng. Chỉ đổi CSS/JS.
