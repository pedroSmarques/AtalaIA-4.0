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
REM Os cookies seguem a conexao: Secure no https do tunel, sem Secure no http da rede local.
REM FLASK_DEBUG=0: o depurador do Flask nunca pode ficar exposto na internet.
set FLASK_DEBUG=0

where ngrok >nul 2>&1
if errorlevel 1 (
    echo [ERRO] O ngrok nao esta instalado. Instale com:  winget install ngrok.ngrok
    echo        Depois rode uma vez:  ngrok config add-authtoken SEU_TOKEN
    pause
    exit /b 1
)

REM Janela do tunel: espera o sistema ligar e abre o ngrok no dominio fixo do .env (NGROK_DOMINIO, PORTA)
REM cmd /k: a janela fica aberta se der erro, para dar tempo de ler
start "ATALAIA - Tunel https" cmd /k python scripts\tunel_ngrok.py

echo Ligando o sistema. O endereco fixo https aparece na janela "Tunel https".
echo.
call "%~dp0iniciar.bat"
