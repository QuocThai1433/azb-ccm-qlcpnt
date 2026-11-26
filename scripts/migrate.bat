@echo off
rem Nang cap cau truc co so du lieu len ban moi nhat (Alembic). Chay sau khi cap nhat phan mem.
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
.venv\Scripts\python -X utf8 -m alembic upgrade head
goto :eof
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
exit /b 1
