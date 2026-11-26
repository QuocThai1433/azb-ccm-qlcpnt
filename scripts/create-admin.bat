@echo off
rem Tao quan tri vien dau tien (chay mot lan khi moi cai). Mat khau duoc hoi, khong hien tren man hinh.
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
.venv\Scripts\python -X utf8 -m backend.cli create-admin %*
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
exit /b 1
