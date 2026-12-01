@echo off
rem Mo duong ham Cloudflare Tunnel de CCM co link HTTPS tren internet.
rem Can: da cai cloudflared, da tao tunnel ten "ccm" (xem docs\huong-dan\03-cai-dat-may-chu.md muc 11).
rem Chay CCM bang scripts\run.bat o cua so khac truoc (cloudflared noi tu cung may toi 127.0.0.1:8100).
where cloudflared >nul 2>nul
if errorlevel 1 goto thieu_cloudflared
if "%CCM_TUNNEL_NAME%"=="" set CCM_TUNNEL_NAME=ccm
if exist "%USERPROFILE%\.cloudflared\config.yml" goto chay
echo Chua co file "%USERPROFILE%\.cloudflared\config.yml", nen chua the mo tunnel.
echo Lam theo muc 11 trong docs\huong-dan\03-cai-dat-may-chu.md:
echo   1. cloudflared tunnel login        (tao cert.pem)
echo   2. cloudflared tunnel create %CCM_TUNNEL_NAME%   (tao file ma-tunnel.json)
echo   3. cloudflared tunnel route dns %CCM_TUNNEL_NAME% ten-mien-cua-ban
echo   4. Tao file config.yml (mau trong muc 11)
exit /b 1
:chay
echo Dang mo tunnel "%CCM_TUNNEL_NAME%". Giu cua so nay mo; Ctrl + C de dong.
cloudflared tunnel run %CCM_TUNNEL_NAME%
goto :eof
:thieu_cloudflared
echo Chua cai cloudflared. Cai bang: winget install --id Cloudflare.cloudflared
exit /b 1
