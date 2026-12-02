@echo off
chcp 65001 >nul
title ACIL COP TEMIZLIGI - FAZA 1
cd /d "%~dp0"

echo [1] Devasa log ve rapor dosyalari siliniyor...
del /F /Q "model_guardian.log" >nul 2>&1
del /F /Q "model_guardian_report.txt" >nul 2>&1
del /F /Q "orchestrator_service.log" >nul 2>&1
del /F /Q "trm_worker.log" >nul 2>&1
del /F /Q "trm_watchdog.log" >nul 2>&1

echo [2] Gecici scriptler ve olusturulan raporlar siliniyor...
del /F /Q "dosya_agaci.txt" >nul 2>&1
del /F /Q "TRM_RAPOR.bat" >nul 2>&1
del /F /Q "karakter_duzelt.bat" >nul 2>&1
del /F /Q "test_arsivle.bat" >nul 2>&1
del /F /Q "_root_listing.txt" >nul 2>&1
del /F /Q "_syntax_scan.txt" >nul 2>&1

echo [3] 0 byte'lik (bos) cop dosyalar siliniyor...
del /F /Q "To" >nul 2>&1
del /F /Q "You" >nul 2>&1
del /F /Q "Warning" >nul 2>&1
del /F /Q "git" >nul 2>&1
del /F /Q "curl" >nul 2>&1
del /F /Q "python" >nul 2>&1
del /F /Q "cross-origin" >nul 2>&1
del /F /Q "Hedef" >nul 2>&1
del /F /Q "config.env.py" >nul 2>&1

echo [4] Kok dizindeki videolar ve gorseller '03_Medya_Gorsel' klasorune tasinıyor...
if not exist "03_Medya_Gorsel" mkdir "03_Medya_Gorsel"
move /Y "*.mp4" "03_Medya_Gorsel\" >nul 2>&1
move /Y "*.png" "03_Medya_Gorsel\" >nul 2>&1

echo.
echo ==========================================
echo  TEMIZLIK TAMAMLANDI!
echo ==========================================
pause