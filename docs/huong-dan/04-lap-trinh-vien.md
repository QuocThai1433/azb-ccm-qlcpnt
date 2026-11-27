# Hướng dẫn 4: Dành cho lập trình viên (người mới học Python)

Giải thích cách mã của CCM được tổ chức và cách thêm một chức năng mới đúng khuôn. Viết ngắn, có ví dụ.
Cập nhật: 26/11/2026 · Phạm vi: spec 001. Đọc kèm `specs/001-nen-tang/plan.md` (kiến trúc) và `CLAUDE.md` (quy ước).

## 1. Quy trình làm việc
Làm theo **spec**: viết `spec.md` (cái gì), `plan.md` (thế nào), `tasks.md` (việc nhỏ), được duyệt rồi mới viết mã. Mỗi tiêu chí chấp nhận `TC1, TC2…` trong spec phải có ít nhất một test mang mã đó. Muốn đổi hành vi thì **sửa spec trước**, rồi ghi một dòng vào `docs/quyet-dinh.md`.

## 2. Chạy và kiểm thử
```powershell
.\.venv\Scripts\python -X utf8 -m pip install -r requirements-dev.txt
scripts\test.bat
```
- Một file: `scripts\test.bat tests\test_001_auth.py`
- Một nhóm theo tên: `scripts\test.bat -k tc2` (mọi test có "tc2" trong tên)
- Test JavaScript (định dạng số, ngày): `node --test "tests/js/*.test.mjs"`

Test dùng **cơ sở dữ liệu tạm**, **không đọc `.env` thật**, và **đồng hồ giả** (để thử "chờ 16 phút" mà không phải chờ). Xem `tests/conftest.py`, mọi dụng cụ dùng chung nằm ở đó.

## 3. Bản đồ thư mục
```
backend/
  app.py          dựng ứng dụng (create_app); main.py là điểm vào chạy thật
  config.py       đọc cấu hình từ biến môi trường
  clock.py        "bây giờ" (luôn gọi clock.now(), không gọi datetime.now() rải rác)
  db.py           kết nối cơ sở dữ liệu
  errors.py       lỗi tiếng Việt; messages.py chứa mọi câu lỗi
  permissions.py  ma trận quyền (bảng ở spec 000 mục 7); quyền hệ thống không gắn dự án dùng cờ anywhere_roles, ccm_members, any_role (spec 010)
  models/         các bảng dữ liệu (SQLAlchemy)
  services/       nghiệp vụ, KHÔNG biết gì về HTTP
  routes/         lớp HTTP mỏng: kiểm quyền, gọi service, trả JSON
  security/       mật khẩu, phiên, CSRF, khoá đăng nhập
migrations/       nâng cấp cấu trúc bảng (Alembic)
frontend/         HTML, CSS, JS thuần (không build, không framework)
tests/            mỗi nhóm một file test_001_*.py
```
**Quy tắc chia việc:** route chỉ làm ba việc (kiểm quyền, gọi service, trả kết quả). Mọi luật nghiệp vụ nằm trong service để test được mà không dựng web.

## 4. Các khái niệm hay gặp
- **Service**: hàm Python làm một việc nghiệp vụ, ví dụ `users.create_user(db, actor, ...)`.
- **Session (phiên CSDL)**: `db`, "cuốn sổ" các thay đổi đang làm dở. Service gọi `db.commit()` để lưu, hoặc không commit thì mọi thay đổi bị huỷ khi xong yêu cầu.
- **Xoá mềm**: không xoá dòng, chỉ đặt `deleted_at`. Không có `DELETE` nghiệp vụ nào (có test quét).
- **Khoá lạc quan**: mỗi dòng có số `version`; người sửa gửi kèm số họ đã đọc, lệch thì bị từ chối (409) thay vì ghi đè.
- **Migration**: một file ghi lại "bảng thay đổi thế nào". Sửa `models/` mà quên migration thì test `test_migrations_match_models` đỏ.

## 5. Thêm một quyền mới
1. Sửa **spec 000 mục 7** (bảng quyền) trước.
2. Thêm một dòng vào `PERMISSIONS` trong `backend/permissions.py`:
   ```python
   "b4.export": _p(R.QS, R.PM),                    # vai trò được phép, phạm vi mặc định là dự án
   "b4.view_cost": _p(R.QS, code_scoped=True),     # dấu * ở spec: chỉ trên code của phòng mình
   ```
3. Trong route dùng `Depends(require_permission("b4.export", "project_id"))` (tham số thứ hai là tên biến chứa id dự án trong đường dẫn).
4. Sửa bảng `EXPECTED` trong `tests/test_001_permissions.py` cho khớp. Test `test_permission_table_matches_spec_000` sẽ đỏ nếu code và bảng lệch nhau.

## 6. Thêm một route ghi dữ liệu
Mọi thao tác ghi phải để lại **nhật ký** trong cùng giao dịch:
```python
audit.record(db, action="rev.approve", user_id=actor.id, email=actor.email,
             object_type="rev", object_id=rev.id, project_id=rev.project_id,
             before={"status": "cho_duyet"}, after={"status": "da_duyet"}, summary="Duyệt Rev01")
db.commit()
```
Rồi thêm route vào bảng `AUDITED_WRITES` trong `tests/test_001_audit.py` (nếu quên, test đỏ). Đừng đưa mật khẩu, mã phiên vào `before`/`after`: hàm `record` tự che các khoá nhạy cảm, nhưng cứ tránh từ đầu.

**Mọi route phải để `include_in_schema=True`** (mặc định). Các test quét (đăng nhập, nhật ký) lấy danh sách route từ bảng OpenAPI.

## 7. Thêm một bảng dữ liệu
1. Viết lớp trong `backend/models/<ten>.py` kế thừa `BaseEntity` và `Base` (có sẵn `id`, thời điểm tạo/sửa, `version`, các cột xoá mềm):
   ```python
   class CostCode(BaseEntity, Base):
       __tablename__ = "cost_codes"
       project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
       code: Mapped[str] = mapped_column(String(30))
   ```
2. Import nó trong `backend/models/__init__.py`.
3. Sinh migration:
   ```powershell
   $env:CCM_DATABASE_URL = "sqlite:///C:/duong/dan/tam.db"
   .\.venv\Scripts\python -m alembic upgrade head
   .\.venv\Scripts\python -m alembic revision --autogenerate -m "bang ma chi phi" --rev-id 0005
   ```
4. **Đọc và chỉnh file vừa sinh** trong `migrations/versions/`: kiểu thời điểm phải là `sa.DateTime()` (không phụ thuộc mã ứng dụng), thêm dữ liệu khởi tạo nếu cần.
5. Chạy `scripts\migrate.bat` và test.

## 8. Cho một bảng vào thùng rác
Gọi `trash.register(...)` khi khởi động (xem `tests/conftest.py`, mô hình giả `Widget`):
```python
trash.register(trash.TrashType(
    name="cost_code", label="Mã chi phí", model=CostCode, describe=lambda o: f"{o.code}",
    project_column=CostCode.project_id, restore_action="codes.edit",
    usage_counters=lambda db, o: [("dòng ngân sách", dem_dong_ngan_sach(db, o))]))
```
Trả về số nơi đang dùng > 0 thì `soft_delete` từ chối, đúng spec.

## 9. Thêm một loại "việc chờ tôi"
```python
def phieu_cho_duyet(db, access, user):
    # trả về danh sách InboxItem của người này; bộ gom tự lọc lại theo dự án và nhóm code
    return [InboxItem("rev_approve", "Rev01 chờ duyệt", since, "/du-an/3/ngan-sach", project_id=3)]
inbox.register_provider("rev_approve", phieu_cho_duyet)
```
Đặt `code_department_ids` nếu việc gắn với code của một phòng, để người phòng khác không thấy.

## 10. Giao diện
- **Không** dùng `alert(`, `confirm(`, `prompt(` gốc: dùng `confirmBox`, `ask`, `askChoice`, `toast` trong `frontend/static/js/ui/dialogs.js` và **luôn `await`**. Test `test_no_native_dialogs` và `test_tc16_dialogs_are_awaited` kiểm việc này.
  ```js
  if (!(await confirmBox("Xoá mã này?", "Mã sẽ vào thùng rác và khôi phục được.", { okText: "Xoá", danger: true }))) return;
  ```
- **Không** viết `style="..."`, `<script>` nội tuyến hay gọi tài nguyên ngoài (CSP chặn, có test quét). Màu, cỡ chữ lấy từ biến trong `css/tokens.css`.
- Chữ hiển thị nằm trong `js/texts.js`, dùng `t("nhom.khoa")`. Thêm khoá mới thì thêm vào đó.
- Muốn **thêm trang**: tạo `js/pages/ten.js` có `export async function render()` trả về phần tử, rồi thêm một dòng vào `ROUTES` trong `js/shell.js`. Địa chỉ là đường dẫn thật (`path: "/ten-trang"`, không dấu `#`); liên kết viết `href: link("/ten-trang")` hoặc `"/ten-trang"`, bộ định tuyến tự chuyển trang không tải lại. Máy chủ trả `index.html` cho mọi đường dẫn không có đuôi tệp.
- Dựng phần tử bằng `h("tag", {thuộc tính}, ...con)` trong `js/dom.js`; **không** ghép chuỗi HTML từ dữ liệu người dùng.
- Sửa JS/CSS xong: tăng số `?v=` trong các file `.html` và kiểm khổ 375px (skill `mobile-check`).

## 11. Những cái bẫy đã gặp (đừng giẫm lại)
| Bẫy | Cách tránh |
|---|---|
| pip tự cài SQLAlchemy 2.1 | `requirements.txt` ghim `sqlalchemy==2.0.58` |
| FastAPI 0.162 không cho duyệt `app.routes` | Dùng `api_operations(app)` trong `conftest.py` (đọc bảng OpenAPI) |
| Thời gian lưu trong SQLite mất múi giờ | Kiểu `UTCDateTime`: ghi UTC, đọc ra có múi giờ; luôn `clock.now()` |
| Đồng hồ giả đặt sau khi đăng nhập làm phiên "hết hạn" | Trong fixture, yêu cầu `fake_clock` **trước** `login_as` |
| Đọc `.env` làm test phụ thuộc máy | Chỉ `backend/main.py` và `cli.py` nạp `.env` |
| `.bat` chạy lỗi vì có dấu tiếng Việt | `.bat` thuần ASCII, xuống dòng CRLF |

## 12. Cây mã chi phí và dự án (spec 002)
Mọi quy tắc cây mã nằm ở `backend/services/code_tree.py`; không viết lại luật ở route, giao diện hay nhập Excel.
| Việc | Cách làm |
|---|---|
| Thêm, sửa, chuyển, ngừng dùng nút | `create_node`, `update_node`, `set_active`, `set_departments` (truyền `model` là `ProjectCostCode` hoặc `CostCodeTemplate`); tự kiểm cấp, mã trùng, chỗ đặt, tự ghi nhật ký |
| Cộng tổng cha từ con (báo cáo, ngân sách) | `rollup(nodes, leaf_values)`: nhận số nguyên VND ở **nút lá**, trả tổng mọi nút. Không lưu tổng ở đâu cả. Gán giá trị cho nút đã có con là lỗi (sẽ cộng đôi) |
| Nhập Excel gặp mã của nguồn khác (Bravo, công trường) | `resolve_source_code(db, project_id, source, source_code)` trả nút hoặc ném lỗi có trường `suggest_mapping` để giao diện hiện nút "Thêm vào ánh xạ" |
| Cho biết nút đã có số liệu (khoá đổi mã, chuyển nhánh, xoá) | Spec của bạn đăng ký một bộ đếm: `code_usage.register("dòng ngân sách", lambda db, node: ...)` trả số dòng đang dùng nút |
| Thêm **nguồn ánh xạ** hoặc **đơn vị tính** | Thêm một dòng vào `SOURCES` hoặc `UNITS` trong `backend/cost_codes.py` |
| Nút nào người này được thấy | `effective_departments` (phòng hiệu lực, kế thừa từ cha) rồi `filter_by_scope` (trả thêm tổ tiên với cờ `context_only` để vẽ đường dẫn) |
| Đổi cột Excel khi có file mẫu | Sửa `TREE_COLUMNS` / `MAP_COLUMNS` ở `backend/services/excel_import.py`, cập nhật `build_template`, hướng dẫn 06 và test `test_002_import.py`. Quy trình xem trước rồi nhập không đổi |
| Thêm một trang dùng cây mã ở giao diện | `codeTreeView({ mode, base, canEdit, ... })` trong `js/pages/code-tree-view.js`; thành phần cây `js/ui/tree.js`, phần tính toán thuần `js/ui/tree-model.js` (có test `tests/js/tree.test.mjs`) |
| Nhập Excel từ một trang mới | `openImport({ title, url, columns, templateKind })` trong `js/ui/import-dialog.js`; phía máy chủ thêm một loại tệp vào `excel_import.KINDS` |

Hai điều dễ quên: mã so khớp **không phân biệt hoa thường** (dùng `code_key`), và mã nút nằm trong thùng rác **vẫn giữ chỗ**.

## 13. Nhật ký thay đổi của hướng dẫn này
- 26/11/2026: viết lần đầu cho spec 001.
- 26/11/2026: thêm mục 12 (cây mã chi phí) khi làm spec 002.
- 26/11/2026: mục 12 thêm cách đổi cột Excel khi có file mẫu và cây mã ở giao diện (spec 002 giai đoạn F).
- 27/11/2026: spec 010 (Thư viện mẫu): quyền `library.view`/`library.edit` với ba cờ mới của `Permission`; `TrashType` có thêm `after_restore` (khôi phục dây chuyền) và `hide_cascaded`; `files.validate_upload` nhận `extra_ext`; `files.read_upload` dùng chung; `/trash` nhận `type_prefix`. Xem hướng dẫn 12 mục 9.
