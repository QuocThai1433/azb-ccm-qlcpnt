# Cơ sở dữ liệu: chống lỗi "Hệ thống gặp sự cố" (mã E-xxxxxxxx)

Lỗi này từng lặp lại nhiều lần (lão đại báo 27/11/2026): màn hình báo "Hệ thống gặp sự cố... mã E-4F092DC7".
Nguyên nhân thường gặp nhất là **CSDL chưa đúng bản mới nhất** (thiếu bảng/cột) chứ không phải lỗi mã:
worktree mới có `data/` riêng và trống, hoặc gộp nhánh có migration mới mà chưa chạy `scripts\migrate.bat`.

## Cơ chế đã có (đừng gỡ)
- `backend/schema_check.py` → `ensure_schema()` gọi ở `backend/main.py` mỗi lần máy chủ khởi động. SQLite: tự sao lưu
  (`ccm.db.truoc-nang-cap-<ngày giờ>.bak`, chỉ khi đã có dữ liệu) rồi nâng cấp lên `head`. CSDL khác: dừng, báo chạy `migrate.bat`.
- `backend/errors.py`: lỗi thiếu bảng/cột giữa chừng trả 503 mã `schema_outdated` (nói rõ chưa nâng cấp), không trả "sự cố" mơ hồ.
- `tests/test_schema_check.py` giữ hai cơ chế trên; phải xanh trước khi merge.

## Quy tắc khi làm việc
1. **Thêm hoặc sửa bảng/cột = thêm file trong `migrations/versions/`** (số tăng dần, không sửa migration đã gộp). Không dùng
   `create_all()` ở mã chạy thật; test dựng CSDL bằng Alembic (`template_db`).
2. Gộp nhánh có migration mới: khởi động lại máy chủ là đủ (SQLite tự nâng cấp). Với PostgreSQL phải chạy `scripts\migrate.bat` trước.
3. Migration không import mã ứng dụng (mã đổi thì migration cũ vẫn phải chạy được).
4. Khi nhận báo lỗi "sự cố" kèm mã `E-...`: **đọc log máy chủ tìm đúng mã đó trước khi đoán**
   (`Lỗi chưa lường trước [E-...]` kèm vết gọi hàm, ghi ở `backend/errors.py`). Không sửa mò.
5. Test hay chạy thử ở worktree: worktree không có `.venv` và `data/` của thư mục chính; chạy máy chủ ở đó sẽ tạo CSDL riêng, trống
   (nay tự nâng cấp). Dữ liệu thật nằm ở thư mục chính, đừng nhầm.
6. Tuyệt đối không xoá `*.bak` do cơ chế trên sinh ra khi chưa kiểm tra CSDL sau nâng cấp.
