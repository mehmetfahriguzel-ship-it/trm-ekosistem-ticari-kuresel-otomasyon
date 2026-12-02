@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   TRM EKOSISTEM + TicaretAI - Tek Panel Baslatici
echo   Panel   : http://127.0.0.1:5000/
echo   JARVIS  : http://127.0.0.1:5001/
echo   Ticaret : http://127.0.0.1:5002/
echo ============================================================

:: JARVIS v7.1 backend (port 5001)
start "JARVIS v7.1 Backend" cmd /k "py -3 jarvis_panel_v7.1.py"

:: TicaretAI backend (port 5002) - panel icindeki TicaretAI sekmesi
start "TicaretAI Backend" cmd /k "cd /d %~dp0\TicaretAI && py -3 app.py"

:: Ana panel (port 5000)
py -3 kontrol_merkezi.py
if errorlevel 1 python kontrol_merkezi.py
pause
