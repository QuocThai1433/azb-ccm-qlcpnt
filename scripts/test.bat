@echo off
rem Chay toan bo test. Them doi so de loc, vi du: scripts\test.bat -k dang_nhap
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
.venv\Scripts\python -X utf8 -m pytest %*
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements-dev.txt truoc (xem README.md).
exit /b 1
