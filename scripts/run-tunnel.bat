@echo off
rem Mo duong ham Cloudflare Tunnel de CCM co link HTTPS tren internet.
rem Can: da cai cloudflared, da tao tunnel ten "ccm" (xem docs\huong-dan\03-cai-dat-may-chu.md muc 11).
rem Chay CCM bang scripts\run.bat o cua so khac truoc (cloudflared noi tu cung may toi 127.0.0.1:8100).
where cloudflared >nul 2>nul
if errorlevel 1 goto thieu_cloudflared
if "%CCM_TUNNEL_NAME%"=="" set CCM_TUNNEL_NAME=ccm
echo Dang mo tunnel "%CCM_TUNNEL_NAME%". Giu cua so nay mo; Ctrl + C de dong.
cloudflared tunnel run %CCM_TUNNEL_NAME%
goto :eof
:thieu_cloudflared
echo Chua cai cloudflared. Cai bang: winget install --id Cloudflare.cloudflared
exit /b 1
