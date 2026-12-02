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

where ngrok >nul 2>&1
if errorlevel 1 (
    echo [ERRO] O ngrok nao esta instalado. Instale com:  winget install ngrok.ngrok
    echo        Depois rode uma vez:  ngrok config add-authtoken SEU_TOKEN
    pause
    exit /b 1
)

REM Janela do tunel: espera o sistema ligar e abre o ngrok no dominio fixo do .env (NGROK_DOMINIO, PORTA)
start "ATALAIA - Tunel https" python scripts\tunel_celular.py

echo Ligando o sistema. O endereco fixo https aparece na janela "Tunel https".
echo.
call iniciar.bat
