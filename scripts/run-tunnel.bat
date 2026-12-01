@echo off
rem Mo link HTTPS tren internet tro ve CCM dang chay o 127.0.0.1:8100.
rem Chay CCM bang scripts\run.bat o cua so khac truoc.
rem - Khong co config.yml: tunnel nhanh, KHONG can dang nhap/ten mien, link dang https://xxxx.trycloudflare.com (doi moi lan chay).
rem - Co config.yml (da cai tunnel co dinh, xem docs\huong-dan\03-cai-dat-may-chu.md muc 11): chay tunnel ten "ccm".
where cloudflared >nul 2>nul
if errorlevel 1 goto thieu_cloudflared
if "%CCM_TUNNEL_NAME%"=="" set CCM_TUNNEL_NAME=ccm
if exist "%USERPROFILE%\.cloudflared\config.yml" goto codinh
echo Tunnel nhanh: tim dong co chu trycloudflare.com ben duoi, do la link cua ban.
echo Giu cua so nay mo; Ctrl + C de dong. Moi lan chay se co link moi.
cloudflared tunnel --url http://127.0.0.1:8100
goto :eof
:codinh
echo Dang mo tunnel "%CCM_TUNNEL_NAME%". Giu cua so nay mo; Ctrl + C de dong.
cloudflared tunnel run %CCM_TUNNEL_NAME%
goto :eof
:thieu_cloudflared
echo Chua cai cloudflared. Cai bang: winget install --id Cloudflare.cloudflared
exit /b 1
