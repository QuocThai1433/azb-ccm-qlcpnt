@echo off
rem Cai dat lan dau: nang cap co so du lieu roi tao quan tri vien dau tien. Chay mot lan khi moi cai.
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
echo === Buoc 1/2: nang cap co so du lieu ===
.venv\Scripts\python -X utf8 -m alembic upgrade head
if errorlevel 1 goto loi
echo.
echo === Buoc 2/2: tao quan tri vien dau tien (mat khau khong hien khi go) ===
.venv\Scripts\python -X utf8 -m backend.cli create-admin
if errorlevel 1 goto loi
echo.
echo Xong. Mo http://127.0.0.1:8100/login.html va dang nhap bang tai khoan vua tao.
pause
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
pause
exit /b 1
:loi
echo.
echo Co loi o buoc tren. Doc thong bao phia tren, sua xong chay lai file nay.
pause
exit /b 1
