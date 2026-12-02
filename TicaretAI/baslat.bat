@echo off
chcp 65001 >nul
title TicaretAI - Musteri Avcisi
echo ============================================
echo   TICARETAI - AI Musteri/Satici Avcisi
echo   http://localhost:5002
echo   Kapatma: Ctrl+C
echo ============================================
cd /d "%~dp0"
python -m pip install -q -r requirements.txt 2>nul
python app.py
pause
