@echo off
chcp 65001 >nul
title TEST DOSYALARINI ARSIVLE

cd /d "%~dp0"

echo ==========================================
echo  TEST DOSYALARINI GUVENLI ARSIVLEME
echo ==========================================
echo.

:: Arşiv klasörü oluştur
if not exist "00_TEST_ARSIVI" mkdir "00_TEST_ARSIVI"
if not exist "00_TEST_ARSIVI\%date:~-4%%date:~3,2%%date:~0,2%" mkdir "00_TEST_ARSIVI\%date:~-4%%date:~3,2%%date:~0,2%"

set "ARSIV=00_TEST_ARSIVI\%date:~-4%%date:~3,2%%date:~0,2%"

echo [1] Kok dizindeki test dosyalari tasiniyor...
for %%F in (test_*.py) do (
    echo    TASIYOR: %%F
    move "%%F" "%ARSIV%\" >nul 2>&1
)

echo.
echo [2] tests klasoru tasiniyor...
if exist "tests" (
    xcopy "tests" "%ARSIV%\tests\" /E /I /Y /Q >nul 2>&1
    rmdir /S /Q "tests" 2>nul
    echo    tests klasoru tasindi
) else (
    echo    tests klasoru yok
)

echo.
echo ==========================================
echo  TAMAMLANDI!
echo  Arsiv: %ARSIV%
echo ==========================================
echo.
echo EGER HER SEY CALISIYORSA, 1 HAFTA SONRA
echo 00_TEST_ARSIVI klasorunu silebilirsin.
echo.
pause