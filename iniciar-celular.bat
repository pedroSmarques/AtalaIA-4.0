@echo off
chcp 65001 >nul
cd /d "%~dp0"
title ATALAIA 4.0 — Celular (https)

echo.
echo ============================================================
echo      ATALAIA 4.0 — Acesso pelo celular com HTTPS
echo ============================================================
echo.

REM O tunel so existe enquanto este arquivo estiver aberto.
REM ATALAIA_TUNEL=1: cookies seguros e leitura dos cabecalhos do tunel (ProxyFix).
REM FLASK_DEBUG=0: o depurador do Flask nunca pode ficar exposto na internet.
set ATALAIA_TUNEL=1
set FLASK_DEBUG=0

where cloudflared >nul 2>&1
if errorlevel 1 if not exist "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" if not exist "%ProgramFiles%\cloudflared\cloudflared.exe" (
    echo [ERRO] O cloudflared nao esta instalado. Instale com:
    echo        winget install --id Cloudflare.cloudflared
    pause
    exit /b 1
)

REM Janela do tunel: espera o sistema ligar e mostra o endereco https em destaque
start "ATALAIA - Tunel https" python scripts\tunel_celular.py

echo Ligando o sistema. O endereco https aparece na janela "Tunel https".
echo.
call iniciar.bat
