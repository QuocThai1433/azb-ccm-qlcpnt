@echo off
rem Chay CCM cho cac may khac trong mang noi bo truy cap, cong 8100. Tu nang cap CSDL truoc khi chay.
cd /d %~dp0..
if not exist .venv\Scripts\python.exe goto thieu_venv
netstat -ano | findstr /R /C:":8100 .*LISTENING" >nul
if %errorlevel%==0 goto cong_ban
echo Dang nang cap co so du lieu len ban moi nhat...
.venv\Scripts\python -X utf8 -m alembic upgrade head
if errorlevel 1 goto loi_migrate
echo.
echo Cac may khac trong mang truy cap bang mot trong cac dia chi IPv4 sau, cong 8100:
ipconfig | findstr /C:"IPv4"
echo.
.venv\Scripts\python -X utf8 -m uvicorn backend.main:app --host 0.0.0.0 --port 8100 
goto :eof
:cong_ban
echo.
echo Cong 8100 dang co mot server CCM khac chay san (co the la ban cu).
echo Cach xu ly: dong cua so terminal dang chay no, hoac chay lenh sau roi chay lai:
echo   Get-NetTCPConnection -LocalPort 8100 -State Listen ^| ForEach-Object { Stop-Process -Id $_.OwningProcess }
exit /b 1
:loi_migrate
echo Nang cap co so du lieu that bai. Xem loi o tren, khong khoi dong server.
exit /b 1
:thieu_venv
echo Chua co thu muc .venv. Hay tao .venv va cai requirements.txt truoc (xem README.md).
exit /b 1
