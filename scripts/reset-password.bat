@echo off
rem Dat lai mat khau va mo khoa mot tai khoan (khi quen mat khau, khong ai dang nhap duoc). Mat khau duoc hoi, khong hien tren man hinh.
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
.venv\Scripts\python -X utf8 -m backend.cli reset-password %*
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
exit /b 1
