@echo off
chcp 65001 >nul
title TRM URUN Klonlama Makinesi
cd /d "%~dp0"

echo ==========================================
echo  TRM URUN KLASORU OLUSTURULUYOR...
echo ==========================================
echo.
echo Lutfen olusturmak istediginiz urun klasorunun
echo adini yazin (Ornek: TRM_URUN_01_Mutfak)
echo.
set /p URUN_ADI=Yeni Klasor Adi: 

echo.
echo [1] Hedef klasor olusturuluyor: %URUN_ADI%
if not exist "%URUN_ADI%" mkdir "%URUN_ADI%"

echo [2] Dosyalar kopyalaniyor (.git ve .venv haric)...
echo Bu islem biraz zaman alabilir, lutfen bekleyin.
echo.

:: Robocopy ile .git, .venv ve gereksiz cache klasorlerini haric tutarak kopyala
robocopy "%CD%" "%CD%\%URUN_ADI%" /E /XD .git .venv venv __pycache__ node_modules .aider.tags.cache.v4 99_Guvenli_Kasa /NFL /NDL /NJH /NJS /nc /ns /np

echo.
echo ==========================================
echo  Klonlama BASARIYLA TAMAMLANDI!
echo  Yeni klasor: %URUN_ADI%
echo ==========================================
pause