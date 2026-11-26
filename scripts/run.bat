@echo off
rem Chay CCM tren may nay (chi truy cap duoc tu chinh may nay): http://127.0.0.1:8100
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
.venv\Scripts\python -X utf8 -m uvicorn backend.main:app --host 127.0.0.1 --port 8100
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
exit /b 1
