# utils/config_loader.py
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

def load_config(filepath: str = "config.json") -> dict:
    """
    RFC 4627 uyumlu güvenli JSON yükleyici. 
    'Extra data' veya syntax hatalarında sistemi çökertmez, 
    varsa ilk geçerli objeyi döndürür, o da yoksa boş sözlük {} döner.
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
        if not content:
            logger.warning(f"[CONFIG] {filepath} boş bulundu. {{}} dönüyor.")
            return {}
            
        # 1. Standart okuma denemesi
        return json.loads(content)
        
    except json.JSONDecodeError as e:
        logger.error(f"[CONFIG] {filepath} parse hatası: {e}. Kurtarma işlemi başlatıldı...")
        try:
            # 2. "Extra data" senaryosu: İlk geçerli JSON bloğunu ayır
            decoder = json.JSONDecoder()
            recovered_data, end_index = decoder.raw_decode(content)
            extra_data_len = len(content[end_index:].strip())
            
            if extra_data_len > 0:
                logger.warning(f"[CONFIG] {filepath} içinde {extra_data_len} karakter fazladan/garip veri tespit edilip atıldı.")
                
            return recovered_data
        except Exception as recovery_e:
            logger.critical(f"[CONFIG] {filepath} kurtarma başarısız ({recovery_e}). Güvenli varsayılan {{}} dönüyor.")
            return {}
            
    except FileNotFoundError:
        logger.info(f"[CONFIG] {filepath} diskte bulunamadı. Varsayılan {{}} yüklendi.")
        return {}
    except PermissionError:
        logger.critical(f"[CONFIG] {filepath} okuma izni yok! Yetki hatası.")
        return {}