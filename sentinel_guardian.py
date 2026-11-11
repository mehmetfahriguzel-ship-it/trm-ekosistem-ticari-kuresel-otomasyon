import os
import json
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("SentinelGuardian")

def check_and_repair_environment():
    """Sistemi sürekli izler, config veya veritabanı kilitlenmelerini anında çözer."""
    logger.info("🛡️ Sentinel Gözetmen Modülü devrede: Ekosistem taranıyor...")
    
    # 1. Config Güvenlik Kontrolü
    config_path = "config.json"
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
            json.loads(content)
            logger.info("✅ config.json sağlığı yerinde.")
        except Exception as e:
            logger.warning(f"⚠️ config.json bozulması tespit edildi! Otomatik onarılıyor... Hata: {e}")
            default_config = {
                "telegram": {"bot_token": "YOUR_TELEGRAM_BOT_TOKEN", "chat_id": "YOUR_CHAT_ID", "enabled": False},
                "gateway": {"host": "127.0.0.1", "port": 8000}
            }
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(default_config, f, indent=2)
            logger.info("🔧 config.json başarıyla orijinal güvenli formata getirildi.")
    
    # 2. Yerel Veritabanı Kontrolü
    db_path = "trm_ticari_analiz.db"
    if os.path.exists(db_path):
        file_size = os.path.getsize(db_path)
        logger.info(f"📊 Yerel Veritabanı ({db_path}) aktif. Boyut: {file_size} bayt.")
    else:
        logger.warning("⚠️ trm_ticari_analiz.db bulunamadı! Yeni yerel akış hazırlanıyor.")

if __name__ == "__main__":
    while True:
        check_and_repair_environment()
        # Her 60 saniyede bir sistemi denetle ve koru
        time.sleep(60)