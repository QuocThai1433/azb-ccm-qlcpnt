@echo off
rem Chay CCM cho cac may khac trong mang noi bo truy cap, cong 8100.
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
echo.
echo Cac may khac trong mang truy cap bang mot trong cac dia chi IPv4 sau, cong 8100:
ipconfig | findstr /C:"IPv4"
echo.
.venv\Scripts\python -X utf8 -m uvicorn backend.main:app --host 0.0.0.0 --port 8100
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
exit /b 1
