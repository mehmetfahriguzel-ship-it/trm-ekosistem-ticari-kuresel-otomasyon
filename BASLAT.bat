@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo [1/4] Config dosyasi hatasiz formata getiriliyor...
python -c "import json; open('config.json', 'w', encoding='utf-8').write(json.dumps({'telegram': {'bot_token': 'YOUR_TELEGRAM_BOT_TOKEN', 'chat_id': 'YOUR_CHAT_ID', 'enabled': False}, 'gateway': {'host': '127.0.0.1', 'port': 8000}}, indent=2))" 2>nul

echo [2/4] Config loader guvenli moda aliniyor...
python -c "
path='utils/config_loader.py'
code = '''import json
import os

def load_config(filepath='config.json'):
    if not os.path.exists(filepath):
        return {}
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read().strip()
        if not content:
            return {}
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            first_brace = content.find('{')
            last_brace = content.rfind('}')
            if first_brace != -1 and last_brace != -1:
                return json.loads(content[first_brace:last_brace+1])
            return {}
'''
open(path, 'w', encoding='utf-8').write(code)
"

echo [3/4] Python ortami kontrol ediliyor...
echo [4/4] TRM Otonom Ekosistemi baslatiliyor...

python main.py
if errorlevel 1 (
    echo Python komutu basarisiz oldu, py komutu deneniyor...
    py main.py
)

echo.
echo ===================================================
echo Islem tamamlandi veya hata olustu. Pencerrenin 
echo kapanmamasi icin durduruldu.
echo ===================================================
pause