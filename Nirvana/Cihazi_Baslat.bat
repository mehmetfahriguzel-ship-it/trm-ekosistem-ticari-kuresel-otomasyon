@echo off
TITLE BioAura 3X Nirvana - Komuta Merkezi
color 0A
echo ========================================================
echo   BIAURA 3X NIRVANA - PYTHON SUNUCU VE PANEL BASLatici
echo ========================================================
echo [1/3] Panel sunucusu baslatiliyor (Port: 8787)...
start /b python sunucu.py
echo [2/3] API backend baslatiliyor (Port: 8000 - bilgehan_agent)...
start /b python bilgehan_agent.py
timeout /t 2 >nul
echo [3/3] Tarayici aciliyor ve panel yukleniyor...
start http://localhost:8787
echo.
echo Komuta merkezi aktif! Bu pencereyi kapatmadiginiz surece sunucu calismaya devam eder.
pause