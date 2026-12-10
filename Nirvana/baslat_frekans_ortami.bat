@echo off
chcp 65001 >nul
title Nirvana 3X - Frekans Osilasyon ve Seans Ortami

cd /d "%~dp0"

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [HATA] Sistemde Python bulunamadi. Lutfen Python yukleyin.
    pause
    exit /b 1
)

echo [BASLATILIYOR] tedavi_frekans_ortami.py calistiriliyor...
python tedavi_frekans_ortami.py

pause