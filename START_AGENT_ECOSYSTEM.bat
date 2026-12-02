@echo off
chcp 65001 >nul
echo ========================================
echo SOSYAL IMECE AJAN EKOSISTEMI
echo ========================================
echo.

REM Sanal ortamı kontrol et ve aktif et
if exist .venv\Scripts\activate.bat (
    echo [INFO] Sanal ortam bulunuyor, aktif ediliyor...
    call .venv\Scripts\activate.bat
) else if exist venv\Scripts\activate.bat (
    echo [INFO] Sanal ortam bulunuyor, aktif ediliyor...
    call venv\Scripts\activate.bat
) else (
    echo [UYARI] Sanal ortam bulunamadi! Lutfen once venv olusturun:
    echo python -m venv .venv
    echo .venv\Scripts\activate
    echo pip install -r requirements.txt
    pause
    exit /b 1
)

echo.
echo [1/3] Paketler kontrol ediliyor...
pip install -q fastapi uvicorn pydantic

echo.
echo [2/3] Backend sunucusu baslatiliyor...
echo API Dokümantasyonu: http://localhost:8000/docs
echo.

REM Backend'i arka planda başlat
start "Agent Ecosystem Backend" cmd /k "python agent_ecosystem_backend.py"

REM Backend'in başlamasını bekle
timeout /t 3 /nobreak >nul

echo.
echo [3/3] Dashboard tarayicida aciliyor...
echo Dashboard: http://localhost:8000/api/dashboard
echo HTML Panel: agent_ecosystem_dashboard.html
echo.

REM HTML panelini tarayıcıda aç
start agent_ecosystem_dashboard.html

echo.
echo ========================================
echo SISTEM BASLATILDI!
echo ========================================
echo.
echo Backend sunucusu: http://localhost:8000
echo API Dokümantasyonu: http://localhost:8000/docs
echo Dashboard Paneli: Tarayıcıda açıldı
echo.
echo Durdurmak için:
echo 1. Backend terminalini kapatın
echo 2. Tarayıcı sekmesini kapatın
echo.
pause
