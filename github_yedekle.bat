@echo off
chcp 65001 > nul
title TRM Nirvana v3.0 - GitHub Otomatik Bulut Yedekleme

cd /d "%~dp0"

echo ========================================================
echo   TRM NIRVANA v3.0 - GITHUB OTOMATIK YEDEKLEME BASLATILDI
echo ========================================================
echo.

echo [1/3] Degisiklikler taraniyor ve sahneye aliniyor (git add)...
git add .

echo [2/3] Tarih-saat damgali kayit olusturuluyor (git commit)...
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set datetime=%%I
set ZAMAN=%datetime:~6,2%.%datetime:~4,2%.%datetime:~0,4%_%datetime:~8,2%:%datetime:~10,2%
git commit -m "Otomatik Yedek: %ZAMAN%"

echo [3/3] Bulut deposuna gonderiliyor (git push)...
git push -u origin main

echo.
echo ========================================================
echo   ISLEM TAMAMLANDI! Pencereyi kapatabilirsiniz.
echo ========================================================
pause