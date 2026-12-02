#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
PROJE: KÜRESEL İMECE DÜNYASI - SOSYAL İMECE MODÜLÜ
MODÜL: Klasör ve Ağ İzleyen Tam Güvenli Ajan (FNS Agent)
VERSİYON: 1.0.2-NIRVANA (Windows + WAL Düzeltmesi)
=============================================================================
"""

import os
import sys
import time
import json
import sqlite3
import hashlib
import logging
import threading
import psutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent

# --- KONFİGÜRASYON VE YOLLAR ---
SOCIAL_IMECE_DIR = Path(__file__).resolve().parent
DB_PATH = SOCIAL_IMECE_DIR / "trm_veritabani.db"
LOG_FILE = SOCIAL_IMECE_DIR / "security_agent.log"
CONFIG_FILE = SOCIAL_IMECE_DIR / "agent_config.json"

# .env gibi kilitli dosyaları listeden çıkar (permission hatası önlenir)
CRITICAL_FILES = [
    "yedek_sistemi.py",
    "windsurf_entegrasyon.py",
    "youtube_bot.py",
    "worker_status.json",
    "folder_network_security_agent.py"
]

MONITORED_PORTS = [5000, 5001, 5057, 5080]
ALLOWED_LOCAL_IPS = {"127.0.0.1", "::1", "localhost"}

# --- LOGGING ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("FNS_Agent")

class SecurityAgentConfig:
    def __init__(self):
        self.config = {
            "hash_algorithm": "sha256",
            "network_scan_interval_seconds": 10,
            "alert_threshold_violations": 3
        }
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    self.config.update(json.load(f))
            except Exception as e:
                logger.error(f"Konfigürasyon okuma hatası: {e}")

class DatabaseLogger:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._ensure_table_exists()

    def _get_connection(self):
        conn = sqlite3.connect(str(self.db_path), timeout=10)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _ensure_table_exists(self):
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS trm_loglar (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        source_module TEXT NOT NULL,
                        details TEXT,
                        ip_address TEXT,
                        file_hash_before TEXT,
                        file_hash_after TEXT,
                        resolved BOOLEAN DEFAULT FALSE
                    )
                ''')
                conn.commit()
        except Exception as e:
            logger.critical(f"Veritabanı erişim hatası: {e}")
            raise SystemExit("Güvenlik ajanı başlatılamadı.")

    def log_event(self, event_type: str, severity: str, details: str, 
                  ip: Optional[str] = None, hash_before: Optional[str] = None, 
                  hash_after: Optional[str] = None):
        with self.lock:
            try:
                with self._get_connection() as conn:
                    cursor = conn.cursor()
                    now = datetime.utcnow().isoformat() + "Z"
                    cursor.execute('''
                        INSERT INTO trm_loglar 
                        (timestamp, event_type, severity, source_module, details, ip_address, file_hash_before, file_hash_after)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (now, event_type, severity, "FNS_AGENT", details, ip, hash_before, hash_after))
                    conn.commit()
                    
                    log_msg = f"[{severity}] {event_type}: {details}"
                    if ip: log_msg += f" | IP: {ip}"
                    log_level = severity.lower() if severity.lower() in ['info', 'warning', 'error', 'critical'] else 'warning'
                    getattr(logger, log_level)(log_msg)
            except Exception as e:
                logger.error(f"Log yazma hatası: {e}")

class FileIntegrityMonitor(FileSystemEventHandler):
    def __init__(self, config: SecurityAgentConfig, db_logger: DatabaseLogger):
        super().__init__()
        self.config = config
        self.db_logger = db_logger
        self.baseline_hashes = {}
        self.algorithm = config.config.get('hash_algorithm', 'sha256')
        # Kendi DB'sini ve log dosyasını izlemeden çıkar (false positive önlenir)
        self.excluded_files = {
            DB_PATH.name,
            DB_PATH.with_suffix('.db-wal').name,
            DB_PATH.with_suffix('.db-shm').name,
            LOG_FILE.name,
            "agent_config.json"
        }
        
    def initialize_baseline(self):
        logger.info("Temel dosya imzaları (baseline hashes) oluşturuluyor...")
        for filename in CRITICAL_FILES:
            filepath = SOCIAL_IMECE_DIR / filename
            if filepath.exists():
                h = self._calculate_hash(filepath)
                if h:
                    self.baseline_hashes[filename] = h
                    logger.debug(f"Baseline kaydedildi: {filename}")
            else:
                logger.info(f"Kritik dosya yok, atlandı: {filepath}")
                
    def _calculate_hash(self, filepath: Path) -> str:
        hasher = hashlib.new(self.algorithm)
        try:
            with open(filepath, 'rb') as f:
                while chunk := f.read(8192):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except PermissionError:
            logger.warning(f"İzin hatası (kilitli dosya, atlanıyor): {filepath}")
            return ""
        except Exception as e:
            logger.error(f"Hash hatası ({filepath}): {e}")
            return ""

    def on_modified(self, event):
        if not isinstance(event, FileModifiedEvent):
            return
        filepath = Path(event.src_path)
        filename = filepath.name
        
        # Kendi dosyalarını ve DB'yi izlemeden çıkar
        if filename in self.excluded_files:
            return
            
        if filename in CRITICAL_FILES or (filename.endswith('.py') and filename != 'folder_network_security_agent.py'):
            current_hash = self._calculate_hash(filepath)
            if not current_hash:
                return  # Permission hatası olduysa sessizce geç
                
            stored_hash = self.baseline_hashes.get(filename)
            
            if stored_hash and current_hash != stored_hash:
                self.db_logger.log_event(
                    event_type="FILE_INTEGRITY_FAIL",
                    severity="CRITICAL",
                    details=f"DOSYA BÜTÜNLÜĞÜ İHLALİ: {filename} değiştirildi!",
                    hash_before=stored_hash,
                    hash_after=current_hash
                )
            elif not stored_hash:
                self.baseline_hashes[filename] = current_hash
                self.db_logger.log_event(
                    event_type="NEW_CRITICAL_FILE_DETECTED",
                    severity="HIGH",
                    details=f"Yeni kritik dosya algılandı: {filename}",
                    hash_after=current_hash
                )

class NetworkTrafficGuardian(threading.Thread):
    def __init__(self, config: SecurityAgentConfig, db_logger: DatabaseLogger):
        super().__init__()
        self.daemon = True
        self.running = True
        self.config = config
        self.db_logger = db_logger
        self.monitored_ports = MONITORED_PORTS
        self.violation_counts = {}
    
    def run(self):
        logger.info("Ağ Güvenlik Muhafızı başlatıldı.")
        interval = self.config.config.get('network_scan_interval_seconds', 10)
        while self.running:
            try:
                self.check_active_connections()
            except Exception as e:
                logger.error(f"Ağ taramasında hata: {e}")
            time.sleep(interval)
                
    def check_active_connections(self):
        """Windows uyumlu ağ bağlantısı taraması"""
        try:
            connections = psutil.net_connections(kind='tcp')
        except psutil.AccessDenied:
            logger.warning("Ağ bağlantılarına erişim için yönetici yetkisi gerekli")
            return
            
        for conn in connections:
            if conn.status != 'ESTABLISHED':
                continue
            
            # Windows uyumlu port erişimi: laddr bir (ip, port) tuple'ı
            try:
                local_port = conn.laddr.port
                remote_addr = conn.raddr
                if not remote_addr:
                    continue
                remote_ip = remote_addr.ip
            except (AttributeError, TypeError):
                continue  # Bu bağlantı tipi atlanır
            
            if local_port in self.monitored_ports and remote_ip not in ALLOWED_LOCAL_IPS:
                self.handle_external_access(remote_ip, local_port)
                        
    def handle_external_access(self, ip: str, port: int):
        threshold = self.config.config.get('alert_threshold_violations', 3)
        count = self.violation_counts.get(ip, 0) + 1
        self.violation_counts[ip] = count
        
        if count >= threshold:
            self.db_logger.log_event(
                event_type="NETWORK_BLOCK_ATTEMPT", 
                severity="CRITICAL", 
                details=f"İHLAL EŞİĞİ AŞILDI! IP: {ip}, Port: {port}", 
                ip=ip
            )
            logger.critical(f"GÜVENLİK İHLALİ: {ip}:{port} engellenmeli!")
        else:
            self.db_logger.log_event(
                event_type="NETWORK_SUSPICIOUS_ACTIVITY", 
                severity="MEDIUM", 
                details=f"Şüpheli harici bağlantı: {ip}:{port}", 
                ip=ip
            )
            logger.warning(f"Şüpheli bağlantı: {ip}:{port} (Deneme: {count}/{threshold})")

    def stop(self):
        self.running = False

def main():
    print("="*60)
    print("🛡️  KLASÖR VE AĞ İZLEYEN TAM GÜVENLİ AJAN BAŞLATILIYOR")
    print("="*60)
    
    config = SecurityAgentConfig()
    db_logger = DatabaseLogger(DB_PATH)
    logger.info(f"Veritabanı bağlantısı hazır: {DB_PATH}")
    
    fim_handler = FileIntegrityMonitor(config, db_logger)
    fim_handler.initialize_baseline()
    
    observer = Observer()
    observer.schedule(fim_handler, path=str(SOCIAL_IMECE_DIR), recursive=False)
    observer.start()
    logger.info("Dosya Bütünlük İzleyici (FIM) aktif.")
    
    network_guardian = NetworkTrafficGuardian(config, db_logger)
    network_guardian.start()
    logger.info("Ağ Güvenlik Muhafızı aktif.")
    
    try:
        logger.info("Güvenlik ajanı çalışıyor. Durdurmak için Ctrl+C'ye basın.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Ajana sonlandırma sinyali verildi (Ctrl+C).")
        network_guardian.stop()
        observer.stop()
    finally:
        observer.join()
        logger.info("Güvenlik Ajansı kapatıldı. Kaynaklar serbest bırakıldı.")

if __name__ == "__main__":
    main()