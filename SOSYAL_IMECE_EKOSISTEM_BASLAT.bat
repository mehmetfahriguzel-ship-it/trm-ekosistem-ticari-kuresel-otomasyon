@echo off
chcp 65001 >nul
title Sosyal İmece Küresel Ekosistem — TicaretAI
cd /d "C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem\TicaretAI"
echo ============================================
echo   SOSYAL IMECE KURESEL EKOSISTEM
echo   TicaretAI Panel : http://127.0.0.1:5002/
echo   Kapatma: Ctrl+C
echo ============================================
start "" "http://127.0.0.1:5002/"
python app.py
pause
