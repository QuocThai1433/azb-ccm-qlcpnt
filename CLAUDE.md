# CCM – Quản lý chi phí nhà thầu
Phần mềm quản lý chi phí của nhà thầu xây dựng theo vòng lặp B0 → B7 (hợp đồng → kế hoạch tổng thể → kế hoạch chi tiết → ghi nhận thực tế → so sánh → điều chỉnh → quyết toán). Hướng dẫn người dùng: `README.md`.

**Trạng thái (26/11/2026):** `spec.md` đợt 1 (000–008) **đã được lão đại duyệt** (câu hỏi Q1–Q16 chưa trả lời dùng giá trị mặc định). **Spec 001 (nền tảng) và spec 009 (tự đăng ký, chờ QT duyệt) đã gộp vào `main`**. **Spec 002 đã gộp vào `main`.** **Spec 003–008 (B0, B1, B2, B3, B4, B6 tối giản) đã code xong trên nhánh `claude/003-008-b0-den-b6`, chờ lão đại xem lại rồi gộp** (cột Excel còn tạm, chưa đo hiệu năng, chưa thử PostgreSQL). **Spec 012 (Thư viện mẫu dùng chung, thư mục B0–B7 và file mẫu, QT/DT/phòng CCM được ghi) đã code xong trên nhánh `claude/du-an-hien-co-0b8d10` (27/11/2026), chờ gộp.** Làm theo `specs/README.md`: spec → plan → tasks → code. Câu hỏi còn mở (Q1–Q18) ở `specs/000-tong-quan/spec.md` mục 14.

**Bổ sung 01/12/2026 (mô-đun QLTC, hợp đồng thầu phụ và thanh toán, theo sổ tay lão đại cung cấp):** spec gốc `specs/013-quan-ly-hop-dong-thanh-toan/` (kèm `doi-chieu-so-tay.md`: từng trường y chang sổ tay, làm thêm được, bớt thì không). **013 (nền: đối tác, danh mục, quy trình duyệt, công thức, vai trò GS/TK/CTDA) đã code xong trên nhánh `claude/qltc-feature-implementation-c655e0`** (migration 0016, hướng dẫn `docs/huong-dan/15`); **014 (kế hoạch ký kết hợp đồng KHKK: hồ sơ, dòng chi tiết, nhập/xuất Excel, gửi duyệt, cập nhật bản, bản đã ký) đã code xong cùng nhánh** (migration 0017, hướng dẫn `docs/huong-dan/16`); **016 (hợp đồng và phụ lục thầu phụ: 34 + 41 trường, bảng đơn giá khối lượng có công thức, phương thức thanh toán, tài liệu, nhập liệu CCM, bản đã ký) đã code xong cùng nhánh** (migration 0018, hướng dẫn `docs/huong-dan/17`); **017 (thanh toán: có hợp đồng với bill, tạm ứng/hoàn ứng, hạn mức; không hợp đồng; mua hàng tập trung; chi phí BCH) đã code xong cùng nhánh** (migration 0019, hướng dẫn `docs/huong-dan/18`); **018 (quyết toán hợp đồng: bill từ đợt thanh toán cuối, giữ lại bảo hành, bảo lãnh, ngày hết bảo hành, bản đã ký) đã code xong cùng nhánh** (migration 0020, hướng dẫn `docs/huong-dan/19`); **019 (in Word: phiếu chấp thuận hợp đồng/phụ lục, thông báo thanh toán, thông báo và biên bản quyết toán; xuất Excel; báo cáo hợp đồng của dự án) đã code xong cùng nhánh** (không cần migration, hướng dẫn `docs/huong-dan/20`); **015 (kế hoạch doanh thu chi phí BCTC: doanh thu, chi phí, lợi nhuận, tỉ suất, nhập Excel, duyệt, cập nhật bản, bản đã ký, đối chiếu với Rev của B1) đã code xong cùng nhánh** (migration 0021, hướng dẫn `docs/huong-dan/21`). Bộ spec 013–019 đã code xong.

**Trang chủ gọn lại 02/12/2026:** bỏ lưới thẻ dự án (trùng bảng) và ô đếm dự án, gộp hai ô NCR; sức khoẻ, kỳ, NCR thành cột Tình hình trong bảng.

**Bổ sung 01/12/2026 (trang chủ):** bảng báo cáo tổng các dự án (spec 020: mã, tên, giá trị hợp đồng, bắt đầu, kết thúc, cập nhật; khối tiến độ tách riêng; bấm dòng mở Thông tin dự án) **đã gộp vào `main` 01/12/2026**; API `GET /dashboard/portfolio` (`services/b4.py: portfolio`), giao diện `ui/portfolio.js` (bảng) và `ui/portfolio-progress.js` (khối Tiến độ: biểu đồ cột nhóm mặc định, Gantt là cách xem thứ hai), hướng dẫn trong `docs/huong-dan/01` mục 4.

**Bổ sung 27/11/2026:** B5 (spec 010, phiếu đổi ngân sách → Rev02+) và B7 (spec 011, quyết toán, đóng dự án `DONG`) đã code xong trên nhánh `claude/buoc-5-6-7-thieu-80b064`; hướng dẫn `docs/huong-dan/12` và `13`; chưa xem bằng trình duyệt thật.

## Lệnh thường dùng
- Cài: `python -X utf8 -m venv .venv` rồi `.\.venv\Scripts\python -X utf8 -m pip install -r requirements-dev.txt`
- Nâng cấp CSDL: `scripts\migrate.bat` · Tạo quản trị đầu tiên: `scripts\create-admin.bat` · Chạy: `scripts\run.bat` (127.0.0.1:8100) hoặc `scripts\run-lan.bat`
- Test toàn bộ: `scripts\test.bat` · Một file: `scripts\test.bat tests\test_001_common.py` · Một test: `scripts\test.bat -k tc2`. Test JS (định dạng số, ngày): `node --test "tests/js/*.test.mjs"` (pytest cũng gọi nó).
- Giao diện: `frontend/` (HTML, CSS, JS thuần, ES module, không build). Máy chủ gửi `Cache-Control: no-cache`; CSP chặn mọi tài nguyên ngoài và style/script nội tuyến, nên **không viết `style="..."` hay `<script>` nội tuyến**. Font Roboto và logo nằm trong `frontend/static/`, không gọi internet.
- Dữ liệu thử để xem giao diện: tạo CSDL phát triển bằng `scripts\migrate.bat` rồi `scripts\create-admin.bat`.Thư mục `data/` bị gitignore, đừng đưa dữ liệu thật vào.
- Điểm vào chạy thật là `backend/main.py` (chỉ nó nạp `.env`); `backend/app.py` là nhà máy `create_app()` cho test.
- Stack đã chốt (26/11/2026): Python 3.12 + FastAPI, giao diện HTML/JS thuần, SQLAlchemy 2.0 + Alembic, máy chủ nội bộ AZB. Làm SQLite trước; PostgreSQL chưa quyết đặt ở đâu nên chuyển ở giai đoạn triển khai. Chi tiết ở `specs/001-nen-tang/plan.md`.

## Cấu trúc
- `specs/` – đặc tả theo tính năng `NNN-ten/` (spec.md → plan.md → tasks.md); `specs/README.md` là chỉ mục, `specs/000-tong-quan/spec.md` là gốc.
- `docs/quyet-dinh.md` – quyết định có ngày; `docs/mau/` – file Excel mẫu đã ẩn số liệu thật; `docs/huong-dan/` – bộ hướng dẫn (01 người dùng, 02 quản trị, 03 máy chủ, 04 lập trình viên, 05 dự án và mã chi phí, 06 nhập Excel, 07 B0, 08 B1, 09 B2/B6, 10 B3, 11 B4/NCR, 12 B5, 13 B7, 14 thư viện mẫu, 15 QLTC phần nền, 16 kế hoạch ký kết, 17 hợp đồng và phụ lục, 18 thanh toán, 19 quyết toán hợp đồng, 20 in/xuất và báo cáo hợp đồng, 21 kế hoạch doanh thu chi phí; mỗi tính năng xong thì cập nhật); `docs/ra-soat-001.md`, `docs/ra-soat-002.md`, `docs/kiem-tra-375px.md` – kết quả rà soát và kiểm khổ điện thoại (kiểm lại mỗi khi sửa giao diện).
- `docs/nghiep-vu.md` – diễn giải từng bước B0–B7, vai trò, dữ liệu.
- `docs/so-do-ky-thuat.md` – kiến trúc, mô hình dữ liệu, máy trạng thái (Mermaid) cho dev.
- `docs/so-do-nguoi-dung.md` – sơ đồ tính năng cho người dùng không biết tech. Bản team cùng sửa nằm trên Claude Docs (link trong file); câu trả lời của team ở đó là nguồn chốt nghiệp vụ.
- `docs/so-do-ccm.html` – trang HTML trình bày sơ đồ cho team (mở trực tiếp bằng trình duyệt).
- `docs/lo-trinh.md` – lộ trình, việc còn dở, câu hỏi cần team trả lời.
- Khi có code: `backend/`, `frontend/`, `tests/`, `scripts/`.

## Quy ước
- Nguyên tắc nghiệp vụ cốt lõi: không sửa đè baseline (mọi thay đổi tạo phiên bản mới); kỳ đã chốt thì khoá; ⑤ lệch lớn/đổi phạm vi → quay về KH tổng thể, ⑥ lệch nhỏ → chỉ chỉnh KH chi tiết.
- Thông điệp commit và giao diện bằng tiếng Việt; tên module/hàm bằng tiếng Anh.
- Phân quyền: vai trò QT (quản trị) làm được **mọi hành động ở mọi dự án** (`can()` trong `backend/permissions.py`, lão đại quyết 26/11/2026); các vai trò khác theo bảng ở spec 000 mục 7. Thêm quyền mới thì kiểm tra cả hai.
- Quy trình (lão đại dặn 26/11/2026): làm xong một việc thì dùng skill `commit-merge` **ngay**, không chờ hỏi lại; test lỗi hoặc xung đột thật thì dừng và báo.
- Thêm biến môi trường mới thì ghi vào `.env.example`.
- **Thêm/sửa bảng hay cột phải qua migration**, và gặp lỗi "Hệ thống gặp sự cố mã E-..." thì đọc log tìm mã trước khi đoán: `.claude/rules/co-so-du-lieu.md` (máy chủ SQLite tự nâng cấp CSDL khi khởi động, `backend/schema_check.py`; lão đại dặn 27/11/2026).
- **Trước khi code giao diện phải qua cổng `.claude/rules/truoc-khi-code-giao-dien.md`** (tra skill dùng được, đọc mẫu có sẵn, chốt kế hoạch, tự soi sáng/tối/375px rồi mới báo xong; lão đại dặn 27/11/2026).
- **Làm kỹ rồi mới chốt (lão đại dặn 27/11/2026):** mọi việc đều tra skill có sẵn (thiếu thì tạo skill dự án), liệt kê mọi trường hợp (vai trò, trạng thái, **nguồn dữ liệu như Rev từ B1 hay B5**, dữ liệu biên), kiểm thật trên app rồi mới `commit-merge`; bước không đảo ngược (duyệt cuối, chốt kỳ, đóng dự án) hỏi trước; dữ liệu mẫu chỉ nạp vào CSDL thật khi lão đại nói rõ. Quy tắc: `.claude/rules/lam-ky-truoc-khi-chot.md`; cách làm: skill `kiem-truoc-khi-chot`.
- Giao diện theo azb.vn: `.claude/rules/giao-dien-azb.md`; **quy trình thiết kế (dùng skill `frontend-design`, `ui-ux-pro-max`, `ui-design-system`, `3d-web-experience` trong `.claude/skills/`) và diện mạo "Bản vẽ thi công": `.claude/rules/thiet-ke-giao-dien.md`**. Hành vi đổi thì sửa spec trước rồi ghi `docs/quyet-dinh.md`.
- Logo: sao chép cục bộ từ `azb-brain/frontend` (lão đại đồng ý 26/11/2026). Font Roboto: chỉ tải sau khi hỏi lại lão đại (tên tệp, nguồn, dung lượng). Cài thư viện bằng `pip` cũng là tải tệp, xin phép trước và nêu danh sách gói.
