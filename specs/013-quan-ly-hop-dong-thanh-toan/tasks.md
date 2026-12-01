# 013 – Tasks (tiến độ ghi ngày 01/12/2026)

Tiêu chí nghiệm thu 013 (mã test `tests/test_013_*.py`):
- **TC1** Danh mục đối tác: thêm/sửa/ngừng/xoá mềm, mã duy nhất, tối đa một tài khoản mặc định; chỉ người có `qltc.edit` ghi.
- **TC2** Danh mục dùng chung nạp sẵn đủ các loại; thêm/sửa/ngừng dùng; mã duy nhất theo loại.
- **TC3** Quy trình duyệt: tạo/sửa bước, bước phải liên tục từ 1, trả về chỉ về bước trước hoặc người lập; chỉ `approval.config`.
- **TC4** Gửi duyệt chụp ảnh các bước; sửa quy trình sau đó không đổi hồ sơ đang chạy.
- **TC5** Duyệt đúng thứ tự; sai người bị chặn; người gửi không tự duyệt (QT ngoại lệ).
- **TC6** Trả về: cần ý kiến ≥ 10 ký tự, chỉ khi bước cho phép, về đúng cấp quy trình quy định (bước trước hoặc người lập); về người lập → `TRA_VE`, gửi lại thì `cycle` tăng.
- **TC7** Duyệt bước cuối → `DA_DUYET`; hồ sơ đang duyệt/đã duyệt bị khoá (`is_locked`); một hồ sơ không có hai lần duyệt cùng lúc.
- **TC8** "Hồ sơ cần xử lý" chỉ hiện việc của đúng người và đúng dự án; quá hạn được đánh dấu.
- **TC9** Công thức đúng (`=[1]*0.07+[2]*0.07`, `=[A]*0.05`), từ chối cú pháp lạ, chia 0, tham chiếu vòng, chỉ tiêu thiếu; không dùng `eval`.
- **TC10** STT hợp lệ chỉ gồm chữ/số cách nhau bằng dấu chấm; sắp xếp đúng (1.2 trước 1.10).
- **TC11** Vai trò GS, TK, CTDA có trong danh sách vai trò, gán được theo dự án.
- **TC12** Mọi route ghi có nhật ký; giao diện không dùng hộp thoại gốc, không `style=`.

Việc:
- [x] T1 Migration 0016 + model + nạp danh mục và quy trình mẫu
- [x] T2 Vai trò mới + quyền `qltc.view`, `qltc.edit`, `approval.config` (sửa spec 000 mục 7 và test bảng quyền)
- [x] T3 `services/formula.py` + test TC9, TC10
- [x] T4 `services/qltc_catalog.py` + routes + test TC1, TC2
- [x] T5 `services/approval.py` + routes + test TC3–TC8
- [x] T6 Khai nhật ký ở `tests/audited_routes.py`, hộp thư "Việc chờ tôi"
- [x] T7 Giao diện 4 trang + test tĩnh TC12
- [x] T8 Hướng dẫn `docs/huong-dan/15`, cập nhật CLAUDE.md, README, quyet-dinh, test toàn bộ, thử trên app

Đã làm xong 01/12/2026. Test: `test_013_formula.py`, `test_013_catalog.py`, `test_013_approval.py` (TC1–TC11); TC12 nhật ký ở các file trên và `tests/audited_routes.py`, giao diện ở `test_001_static_ui.py`. Đã xem bằng trình duyệt: đối tác (thêm, tài khoản), hồ sơ cần xử lý (mở, duyệt), sửa quy trình, 375px, giao diện tối. **Chưa kiểm:** các vai trò khác ngoài QT trên giao diện, trang Danh mục dùng chung bằng mắt, PostgreSQL.
