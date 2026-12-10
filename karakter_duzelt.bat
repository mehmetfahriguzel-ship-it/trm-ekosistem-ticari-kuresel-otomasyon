@echo off
chcp 65001 >nul
title TURKCE KARAKTER DUZELTME (i ve I)

cd /d "%~dp0"

echo ==========================================
echo  TURKCE KARAKTER DUZELTME ISLEMI BASLIYOR
echo ==========================================
echo.

echo [1] Dosya isimleri duzeltiliyor...

:: Bilinen hatalı dosyaları tek tek ve güvenli şekilde yeniden adlandırma
ren "drıve_socıal_manager.py" "drive_social_manager.py" 2>nul
ren "apı_keys_ascıı.py" "api_keys_ascii.py" 2>nul
ren "apı_keys_status.py" "api_keys_status.py" 2>nul
ren "apı_ıntegratıon_manager.py" "api_integration_manager.py" 2>nul
ren "fınancıal_dıspatch_agent.py" "financial_dispatch_agent.py" 2>nul
ren "mesajlasma_bıldırım.py" "mesajlasma_bildirim.py" 2>nul
ren "securıty_manager.py" "security_manager.py" 2>nul
ren "sentıment_trend_agent.py" "sentiment_trend_agent.py" 2>nul
ren "trm_automatıon_engıne.py" "trm_automation_engine.py" 2>nul
ren "trm_mobıle_node.py" "trm_mobile_node.py" 2>nul

:: Özel durum: Eğer hem "uı_maskıng_agent.py" hem de "ui_masking_agent.py" varsa
if exist "uı_maskıng_agent.py" (
    if exist "ui_masking_agent.py" (
        echo    UYARI: ui_masking_agent.py zaten var. Hatalı olan '_ESKI' olarak kaydediliyor.
        ren "uı_maskıng_agent.py" "ui_masking_agent_ESKI.py"
    ) else (
        ren "uı_maskıng_agent.py" "ui_masking_agent.py"
    )
)

echo.
echo ==========================================
echo  ISLEM BASARIYLA TAMAMLANDI!
echo  Artik dosya isimlerinde Python uyumlu 'i' harfi kullaniliyor.
echo ==========================================
echo.
pause