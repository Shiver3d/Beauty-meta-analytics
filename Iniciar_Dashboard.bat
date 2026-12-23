@echo off
title Beauty Market Analytics - Launcher
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Criando ambiente virtual (.venv)...
    python -m venv .venv
    echo [2/3] Instalando dependencias...
    ".venv\Scripts\pip.exe" install -r requirements.txt
)

echo [3/3] Iniciando Beauty Market Analytics no navegador...
".venv\Scripts\python.exe" src\server.py
pause
