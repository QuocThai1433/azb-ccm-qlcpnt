# Hướng dẫn 3: Cài đặt và vận hành trên máy chủ

Dành cho người **quản lý máy chủ** (IT hoặc lập trình viên phụ trách). Viết cho Windows và PowerShell.
Cập nhật: 26/11/2026 · Phạm vi: spec 001, chạy bằng **SQLite**. Chưa có hướng dẫn PostgreSQL vì chưa chọn máy chủ cơ sở dữ liệu (xem mục 9).

## 1. Cần gì
- Windows 10/11 hoặc Windows Server, đã cài **Python 3.12** (kiểm: `python --version`).
- Quyền ghi vào thư mục cài phần mềm.
- Mạng nội bộ nếu nhiều máy cùng dùng; máy chủ cần địa chỉ IP cố định hoặc tên máy dễ nhớ.

## 2. Cài lần đầu
Mở PowerShell **trong thư mục dự án** (thư mục chứa `README.md`).

```powershell
python -X utf8 -m venv .venv
```

```powershell
.\.venv\Scripts\python -X utf8 -m pip install -r requirements.txt
```

`requirements.txt` ghi cố định số bản của từng thư viện. Máy chủ chạy thật chỉ cần file này; máy lập trình dùng `requirements-dev.txt` (có thêm công cụ test).

## 3. Cấu hình (không bắt buộc)
Mặc định chạy được ngay. Muốn đổi cổng, thời hạn phiên…, sao chép `.env.example` thành `.env` rồi sửa:

```powershell
Copy-Item .env.example .env
```

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `CCM_DATABASE_URL` | Nơi lưu dữ liệu | SQLite `data\ccm.db` trong thư mục dự án |
| `CCM_COOKIE_SECURE` | Đặt `1` khi chạy sau HTTPS | `0` |
| `CCM_SESSION_IDLE_MINUTES` | Không thao tác bao lâu thì đăng xuất | 60 |
| `CCM_SESSION_MAX_HOURS` | Đăng nhập tối đa bao lâu | 12 |
| `CCM_LOGIN_MAX_FAILURES`, `CCM_LOGIN_WINDOW_MINUTES`, `CCM_LOGIN_LOCK_MINUTES` | Sai quá số lần trong cửa sổ thì khoá | 5, 15, 15 |
| `CCM_PASSWORD_MIN_LENGTH` | Độ dài mật khẩu tối thiểu (từ 8) | 10 |
| `CCM_SELF_REGISTER` | `1` hiện nút Đăng ký ở trang đăng nhập, `0` tắt (API đăng ký trả 404) | 1 |
| `CCM_REGISTER_EMAIL_DOMAIN` | Chỉ nhận email đăng ký đúng tên miền này | `azb.com.vn` |
| `CCM_REGISTER_MAX_PER_HOUR` | Số lần gửi đăng ký tối đa mỗi giờ cho một địa chỉ máy (nhiều người dùng chung một địa chỉ mạng thì tăng lên) | 5 |

File `.env` **không được commit** và không chứa khoá bí mật nào phải đặt sẵn. Giá trị sai (ví dụ chữ ở chỗ cần số) được báo bằng tiếng Việt khi khởi động.

## 4. Tạo cơ sở dữ liệu
```
scripts\migrate.bat
```
Lệnh này tạo hoặc nâng cấp cấu trúc bảng lên bản mới nhất (Alembic). **Chạy lại mỗi lần cập nhật phần mềm.** Ứng dụng không tự làm việc này khi khởi động, để việc nâng cấp luôn do người quản lý chủ động.

## 5. Tạo quản trị viên đầu tiên
Hệ thống **không có tài khoản hay mật khẩu mặc định**. Chạy một lần:
```
scripts\create-admin.bat
```
Lệnh hỏi email, họ tên và mật khẩu tạm (gõ không hiện trên màn hình, không để lại trong lịch sử lệnh). Mật khẩu phải đạt chính sách (ít nhất 10 ký tự, không phổ biến…). Người này bị buộc đổi mật khẩu ở lần đăng nhập đầu, rồi tạo người dùng khác trong giao diện.

- Khi đã có quản trị viên, chạy lại lệnh sẽ bị từ chối. Muốn thêm một quản trị viên bằng dòng lệnh (ví dụ mất hết tài khoản quản trị), thêm cờ `--force`: `scripts\create-admin.bat --force`.
- **Quên mật khẩu, không ai đăng nhập được** (26/11/2026): `scripts\reset-password.bat --email nguoi@azb.com.vn`. Lệnh đặt mật khẩu tạm mới, mở khoá đăng nhập, bật lại tài khoản nếu bị vô hiệu, đăng xuất mọi phiên và buộc đổi mật khẩu lần sau; có ghi nhật ký, không ghi mật khẩu.
- Báo "Cơ sở dữ liệu chưa được khởi tạo" nghĩa là chưa chạy `migrate.bat`.

## 6. Chạy
| Cách chạy | Lệnh | Ai truy cập được |
|---|---|---|
| Chỉ trên máy này | `scripts\run.bat` | `http://127.0.0.1:8100` từ chính máy chủ |
| Cho cả mạng nội bộ | `scripts\run-lan.bat` | `http://<địa chỉ-IP-máy-chủ>:8100`; lệnh in sẵn các địa chỉ IPv4 của máy |

Cả hai lệnh tự chạy `alembic upgrade head` trước khi mở server (từ 26/11/2026), nên cập nhật code xong chỉ cần chạy lại, không còn lỗi 500 do CSDL cũ. Nếu cổng 8100 đang có server khác, lệnh dừng và báo cách tắt. `run.bat` còn bật `--reload` (tự nạp lại khi sửa file trong `backend/`); `run-lan.bat` không bật vì dùng cho máy chủ thật.

Dừng bằng **Ctrl + C** trong cửa sổ đang chạy. Cửa sổ phải **mở liên tục** thì phần mềm mới chạy; để chạy nền hoặc tự khởi động cùng Windows, nhờ IT đăng ký thành dịch vụ (ví dụ bằng Task Scheduler "chạy khi khởi động" hoặc công cụ như NSSM). Phần này chưa được làm sẵn.

**Tường lửa:** máy khác chỉ truy cập được nếu Windows cho phép cổng 8100 đi vào (cần quyền quản trị, nhờ IT): 

```powershell
New-NetFirewallRule -DisplayName "CCM 8100" -Direction Inbound -Protocol TCP -LocalPort 8100 -Action Allow -Profile Domain,Private
```

Kiểm máy chủ còn sống: mở `http://<địa chỉ>:8100/api/health`, thấy `{"status":"ok"}` là được.

## 7. Sao lưu và phục hồi
Toàn bộ dữ liệu nằm trong **một thư mục `data\`** (tệp `ccm.db`, có thể kèm `ccm.db-wal` và `ccm.db-shm` khi đang chạy).

**Sao lưu an toàn:** dừng phần mềm (Ctrl + C), chép cả thư mục `data\` sang nơi khác, rồi chạy lại.

```powershell
Copy-Item -Recurse data "D:\SaoLuu\ccm-$(Get-Date -Format yyyyMMdd-HHmm)"
```

**Phục hồi:** dừng phần mềm, chép thư mục sao lưu về thành `data\`, chạy lại.

- Thư mục `datailes` (hoặc `CCM_FILES_DIR`) chứa **mọi file người dùng tải lên** (tệp đính kèm B0, file của Thư viện mẫu) với tên ngẫu nhiên: sao lưu **cùng lúc** với cơ sở dữ liệu, thiếu một trong hai thì file không tìm lại được. Mỗi file tối đa 50 MB, mỗi lần tải tối đa 20 file; nếu có phần mềm trung gian (proxy) phía trước, cho phép thân yêu cầu ít nhất 1 GB.
- Nên sao lưu **hằng ngày** và giữ ít nhất 30 bản; đặt bản sao ở **máy khác**.
- Bản sao chứa dữ liệu nhạy cảm (ngân sách, hợp đồng, nhật ký): bảo vệ như chính hệ thống.
- Chưa có sao lưu tự động trong phần mềm.

## 8. Cập nhật phần mềm
1. Sao lưu `data\` (mục 7).
2. Dừng phần mềm.
3. Thay mã nguồn bằng bản mới.
4. Nếu `requirements.txt` đổi: chạy lại lệnh `pip install` ở mục 2.
5. Chạy `scripts\migrate.bat`.
6. Chạy lại phần mềm, kiểm `/api/health` và đăng nhập thử.

**Lên spec 002 (dự án và mã chi phí):** bắt buộc chạy `scripts\migrate.bat` (bản `0006`). Bản này thêm cột cho bảng dự án (dự án đang có giữ nguyên, nhận mặc định: ngưỡng 5 %, hạn NCR 7 ngày, bước Bàn giao), thêm 5 bảng mã chi phí và nạp sẵn **8 code cấp 1** kèm phòng mặc định vào danh mục chuẩn. Dự án đang có **chưa có cây mã**: vào từng dự án, mục Mã chi phí, bấm Nhập từ Excel (hoặc nhờ lập trình viên sao chép từ danh mục chuẩn). Cần quay về bản cũ thì chạy `alembic downgrade 0005` (mất các bảng mã chi phí mới).

## 9. Chuyển sang PostgreSQL (chưa làm)
Chưa quyết đặt PostgreSQL ở đâu nên đợt 1 chạy SQLite. Khi chuyển:
1. Đặt `CCM_DATABASE_URL=postgresql+psycopg://nguoidung:matkhau@maychu:5432/ccm` và cài thêm trình điều khiển `psycopg`.
2. Chạy `scripts\migrate.bat` trên cơ sở dữ liệu trống.
3. **Chạy toàn bộ test và kiểm tay trên PostgreSQL trước khi dùng thật.** Trigger chặn sửa nhật ký cho PostgreSQL đã được viết nhưng **chưa từng chạy thử**.
4. Tài khoản cơ sở dữ liệu của ứng dụng chỉ nên có quyền `SELECT`, `INSERT` trên bảng `audit_log` (thu hồi `UPDATE`, `DELETE`, `TRUNCATE`).
5. Chuyển dữ liệu từ SQLite sang là một việc riêng, chưa có công cụ.

## 10. HTTPS (khuyến nghị trước khi dùng thật)
Phần mềm chạy HTTP. Trong HTTP, mật khẩu và mật khẩu tạm đi qua mạng **không mã hoá**. Nên nhờ IT đặt một proxy ngược có chứng chỉ HTTPS trước phần mềm, rồi đặt `CCM_COOKIE_SECURE=1` (cookie phiên có cờ `Secure`, máy chủ gửi thêm `Strict-Transport-Security`). Cách dễ nhất không cần mở cổng router là Cloudflare Tunnel (mục 11). Khi có proxy cần cấu hình thêm để nhật ký ghi đúng địa chỉ IP người dùng.

## 11. Link công khai qua Cloudflare Tunnel (thêm 26/11/2026)
Tunnel cho người ở ngoài mạng nội bộ vào CCM bằng một link HTTPS (ví dụ `https://ccm.ten-mien.vn`) mà **không mở cổng router**. `cloudflared` chạy trên chính máy chủ, nối ra Cloudflare và chuyển yêu cầu về `127.0.0.1:8100`. Cần tên miền đã thêm vào tài khoản Cloudflare. Phần mềm không đổi mã; Cloudflare lo chứng chỉ HTTPS.

**Cách nhanh, không cần đăng nhập (thêm 01/12/2026):** chỉ cần cài `cloudflared` (`winget install --id Cloudflare.cloudflared`), chạy `scriptsun.bat` rồi `scriptsun-tunnel.bat`. Khi chưa có `config.yml`, script mở tunnel nhanh và in link dạng `https://xxxx.trycloudflare.com` (tìm trong cửa sổ). Link **đổi mỗi lần chạy**, không cần tên miền. Muốn link cố định thì làm tiếp phần dưới.

**Link cố định (cài một lần, cần tên miền trên Cloudflare)** (PowerShell, trên máy chủ):
```powershell
winget install --id Cloudflare.cloudflared
```
```powershell
cloudflared tunnel login
```
```powershell
cloudflared tunnel create ccm
```
```powershell
cloudflared tunnel route dns ccm ccm.ten-mien.vn
```
(`ccm.ten-mien.vn` thay bằng tên miền thật.) Rồi tạo file `%USERPROFILE%\.cloudflared\config.yml`:
```yaml
tunnel: ccm
credentials-file: C:\Users\<tên-người-dùng>\.cloudflared\<mã-tunnel>.json
ingress:
  - hostname: ccm.ten-mien.vn
    service: http://127.0.0.1:8100
  - service: http_status:404
```
`<mã-tunnel>.json` là file `cloudflared tunnel create` vừa sinh ra: **là khoá bí mật, không commit, không chép vào kho mã**.

**Chạy mỗi lần:** mở hai cửa sổ: `scripts\run.bat` (CCM) và `scripts\run-tunnel.bat` (tunnel; đặt biến `CCM_TUNNEL_NAME` nếu tên tunnel khác `ccm`). Muốn chạy nền hoặc tự khởi động: `cloudflared service install` (cần quyền quản trị).

**Sau khi có link:**
- Đặt `CCM_COOKIE_SECURE=1` trong `.env` rồi chạy lại CCM (cookie phiên có cờ `Secure`).
- Uvicorn mặc định tin tiêu đề `X-Forwarded-For` từ `127.0.0.1` (nơi `cloudflared` nối vào), nên khoá đăng nhập và giới hạn đăng ký vẫn tính theo IP người dùng. Kiểm bằng cách đăng nhập thử rồi xem địa chỉ IP trong Nhật ký: không được toàn là `127.0.0.1`.
- Link công khai nghĩa là **ai trên internet cũng thấy trang đăng nhập**. Nên bật Cloudflare Access (đăng nhập bằng email `@azb.com.vn`) hoặc tắt tự đăng ký (`CCM_SELF_REGISTER=0`) nếu chưa muốn mở rộng.

## 12. Xử lý sự cố
| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| "Chưa có thư mục .venv" khi chạy `.bat` | Chưa cài (mục 2) | Làm mục 2 |
| "Cơ sở dữ liệu chưa được khởi tạo" (khi chạy `create-admin.bat`) | Chưa chạy `migrate.bat` | Chạy `scripts\migrate.bat` |
| Màn hình "Hệ thống gặp sự cố... mã E-..." hoặc "Cơ sở dữ liệu chưa được nâng cấp" | CSDL cũ/trống so với mã (gộp nhánh có migration mới, hoặc worktree mới có `data/` riêng) | Từ 27/11/2026 máy chủ SQLite **tự sao lưu rồi nâng cấp khi khởi động**: tắt và chạy lại `run.bat`. PostgreSQL: chạy `scripts\migrate.bat` trước. Bản sao lưu: `data\ccm.db.truoc-nang-cap-*.bak` |
| Máy khác không vào được | Chạy bằng `run.bat` thay vì `run-lan.bat`; hoặc tường lửa chặn cổng 8100 | Dùng `run-lan.bat`; mở cổng (mục 6) |
| Báo "Cong 8100 dang co mot server CCM khac chay san" | Có chương trình khác (hoặc một bản CCM khác) đang dùng cổng | Tắt bản cũ, hoặc chạy cổng khác: `.\.venv\Scripts\python -X utf8 -m uvicorn backend.main:app --host 0.0.0.0 --port 8200` |
| Mọi người bị khoá đăng nhập | Có người dò mật khẩu hoặc nhập sai nhiều | Khoá tự hết sau 15 phút; xem Nhật ký để biết email nào bị dò |
| Giao diện hiện bản cũ sau khi cập nhật | Trình duyệt giữ bộ nhớ đệm | Nhấn Ctrl + F5 |
| Lỗi "mã E-xxxxxxxx" | Lỗi chưa lường trước | Tìm mã đó trong cửa sổ chạy (log máy chủ) để thấy chi tiết, rồi báo lập trình viên |
| Lỗi font hoặc chữ vuông | Thiếu tệp font | Kiểm `frontend\static\fonts\` còn đủ 6 tệp `.woff2` |

## 13. Điều cần biết về dữ liệu
- Phần mềm **không gửi dữ liệu ra ngoài** và không gọi internet khi chạy (font và logo lưu cục bộ). Không có dịch vụ AI nào được gọi.
- Không có dữ liệu thật trong kho mã. Thư mục `data\`, tệp `.env` và `.venv\` không được commit.
- **Tải tệp Excel lên (nhập mã chi phí, ánh xạ):** giới hạn 25 MB mỗi tệp (nâng từ 10 MB ngày 27/11/2026), 5.000 dòng, 100 MB khi giải nén; nhận `.xlsx` và `.xlsm`. Phần mềm không ghi tệp tải lên ra đĩa. Đọc tệp 25 MB tốn bộ nhớ của tiến trình trong lúc xử lý; máy chủ nhỏ có nhiều người nhập cùng lúc nên theo dõi. Giới hạn nằm ở `backend\cost_codes.py` (`IMPORT_*`).
