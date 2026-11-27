@echo off
rem Nap du lieu mau B1 (du an DEMO-01 o buoc Lap ngan sach + tai khoan mau). Chi dung cho CSDL phat trien.
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
.venv\Scripts\python -X utf8 -m backend.cli seed-demo %*
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
exit /b 1
