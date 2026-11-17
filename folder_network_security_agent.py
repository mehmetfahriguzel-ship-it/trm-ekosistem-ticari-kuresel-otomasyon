#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==========================================================================
GÖREV: KLASÖR VE AĞ İZLEYEN TAM GÜVENLİ AJAN (FNS-Agent)
PROJE: TRM Ekosistem - Küresel İmece Dünyası
SÜRÜM: 7.2-NIRVANA-SEC (DeprecationWarning + Tekrar Uyarı Düzeltmesi)
==========================================================================
"""

import os
import sys
import time
import hashlib
import sqlite3
import json
import logging
import threading
from datetime import datetime
from pathlib import Path

try:
    import psutil
except ImportError:
    print("HATA: 'psutil' kütüphanesi eksik. Kurulum: pip install psutil")
    sys.exit(1)

# ==============================================================================
# YAPILANDIRMA
# ==============================================================================

class SecurityConfig:
    CRITICAL_FILES = [
        "database.db",
        "trm_dashboard.db",
        "config.json",
        ".env",
        "api_keys.json"
    ]
    MONITORED_PORTS = [5000, 5001, 5057, 5080]
    LOG_DB_PATH = "security_audit_log.db"
    HASH_BASELINE_FILE = "file_integrity_baseline.json"
    FILE_SCAN_INTERVAL = 60
    NETWORK_SCAN_INTERVAL = 5
    MAX_CONNECTIONS_PER_PORT = 50

# ==============================================================================
# VERİTABANI & LOG
# ==============================================================================

class JarvisLogger:
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()
        
    def init_db(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS security_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    event_type TEXT,
                    severity TEXT,
                    message TEXT,
                    details TEXT
                )
            ''')
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[LOG HATASI] Veritabanı başlatılamadı: {e}")

    def log_event(self, event_type, severity, message, details=None):
        timestamp = datetime.now().isoformat()
        detail_json = json.dumps(details) if details else "{}"
        color_code = "\033[91m" if severity == "CRITICAL" else "\033[93m" if severity == "WARNING" else "\033[92m"
        reset_code = "\033[0m"
        print(f"{color_code}[{timestamp}] [{severity}] {event_type}: {message}{reset_code}")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO security_events (timestamp, event_type, severity, message, details)
                VALUES (?, ?, ?, ?, ?)
            ''', (timestamp, event_type, severity, message, detail_json))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[DB HATASI] Log yazılamadı: {e}")

# ==============================================================================
# DOSYA BÜTÜNLÜĞÜ MODÜLÜ
# ==============================================================================

class FileIntegrityMonitor:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.baseline_hashes = {}
        self._permission_warned = set()  # Tekrar eden uyarıları bastırmak için
        self.load_or_create_baseline()

    def calculate_hash(self, filepath):
        if not os.path.exists(filepath):
            return None
        sha256_hash = hashlib.sha256()
        try:
            with open(filepath, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except PermissionError:
            # Sadece ilk kez uyarı ver
            if filepath not in self._permission_warned:
                self._permission_warned.add(filepath)
                self.logger.log_event("FILE_ACCESS", "WARNING", 
                    f"Erişim reddedildi (kilitli dosya, izleme devam ediyor): {os.path.basename(filepath)}")
            return "PERMISSION_DENIED"
        except Exception as e:
            self.logger.log_event("FILE_ERROR", "ERROR", f"Hesaplama hatası ({filepath}): {str(e)}")
            return "ERROR"

    def load_or_create_baseline(self):
        baseline_file = self.config.HASH_BASELINE_FILE
        if os.path.exists(baseline_file):
            try:
                with open(baseline_file, 'r') as f:
                    self.baseline_hashes = json.load(f)
                self.logger.log_event("SYSTEM_INIT", "INFO", "Dosya bütünlüğü temel referansı yüklendi.")
            except json.JSONDecodeError:
                self.logger.log_event("SYSTEM_INIT", "WARNING", "Referans dosyası bozuk. Yeniden oluşturuluyor...")
                self.create_new_baseline()
        else:
            self.logger.log_event("SYSTEM_INIT", "INFO", "İlk kurulum. Referans hash'ler oluşturuluyor...")
            self.create_new_baseline()

    def create_new_baseline(self):
        new_baseline = {}
        root_dir = os.getcwd()
        for filename in self.config.CRITICAL_FILES:
            filepath = os.path.join(root_dir, filename)
            if os.path.exists(filepath):
                h = self.calculate_hash(filepath)
                if h and h != "ERROR":
                    new_baseline[filename] = h
        self.baseline_hashes = new_baseline
        self.save_baseline()
        self.logger.log_event("BASELINE_UPDATE", "INFO", 
            f"Yeni referans noktası kaydedildi. Toplam {len(new_baseline)} dosya izleniyor.")

    def save_baseline(self):
        try:
            with open(self.config.HASH_BASELINE_FILE, 'w') as f:
                json.dump(self.baseline_hashes, f, indent=4)
        except Exception as e:
            self.logger.log_event("SAVE_ERROR", "CRITICAL", f"Referans dosyası kaydedilemedi: {e}")

    def scan_files(self):
        changes_detected = []
        root_dir = os.getcwd()
        for filename in self.config.CRITICAL_FILES:
            filepath = os.path.join(root_dir, filename)
            if not os.path.exists(filepath):
                if filename in self.baseline_hashes:
                    changes_detected.append({"file": filename, "status": "MISSING", "msg": "Kritik dosya silinmiş!"})
                continue
            current_hash = self.calculate_hash(filepath)
            baseline_hash = self.baseline_hashes.get(filename)
            if baseline_hash is None:
                changes_detected.append({"file": filename, "status": "NEW", "msg": "Yeni kritik dosya eklendi."})
                self.baseline_hashes[filename] = current_hash
                self.save_baseline()
            elif current_hash != baseline_hash and current_hash != "PERMISSION_DENIED":
                severity = "CRITICAL" if filename.endswith(".db") or filename == ".env" else "WARNING"
                changes_detected.append({
                    "file": filename, "status": "MODIFIED",
                    "old_hash": baseline_hash[:10], "new_hash": current_hash[:10],
                    "msg": "Yetkisiz değişiklik tespit edildi!"
                })
        if changes_detected:
            for change in changes_detected:
                sev = "CRITICAL" if change["status"] in ["MISSING", "MODIFIED"] else "INFO"
                self.logger.log_event("FILE_INTEGRITY", sev, change["msg"], {"details": change})
            critical_changes = [c for c in changes_detected if c["status"] in ["MODIFIED", "MISSING"]]
            if critical_changes:
                self.trigger_alert("DOSYA GÜVENLİĞİ İHLALİ", "Kritik sistem dosyalarında yetkisiz değişiklik algılandı.")

    def trigger_alert(self, title, message):
        print(f"\n{'='*50}\n!!! GÜVENLİK İHLALİ !!!\n{title}\n{message}\n{'='*50}\n")

# ==============================================================================
# AĞ GÜVENLİĞİ MODÜLÜ (DÜZELTİLMİŞ)
# ==============================================================================

class NetworkSecurityAgent:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger
        self.known_suspicious_ips = set()

    def get_active_connections(self):
        connections = []
        try:
            # DÜZELTME: proc.connections() yerine psutil.net_connections() kullan
            for conn in psutil.net_connections(kind='inet'):
                if conn.laddr.port in self.config.MONITORED_PORTS and conn.status == 'ESTABLISHED':
                    connections.append({
                        "local_port": conn.laddr.port,
                        "remote_ip": conn.raddr.ip if conn.raddr else None,
                        "remote_port": conn.raddr.port if conn.raddr else None,
                        "status": conn.status,
                        "pid": conn.pid
                    })
        except psutil.AccessDenied:
            self.logger.log_event("NETWORK_SCAN", "WARNING", "Ağ taraması için yönetici yetkisi gerekli")
        except Exception as e:
            self.logger.log_event("NETWORK_SCAN", "ERROR", f"Ağ taramasında hata: {e}")
        return connections

    def analyze_traffic(self):
        connections = self.get_active_connections()
        port_counts = {}
        for con in connections:
            p = con['local_port']
            port_counts[p] = port_counts.get(p, 0) + 1
        for port, count in port_counts.items():
            if count > self.config.MAX_CONNECTIONS_PER_PORT:
                self.logger.log_event("NETWORK_ALERT", "CRITICAL",
                    f"Port {port} aşırı trafik altında! ({count} bağlantı)",
                    {"action": "RATE_LIMIT_RECOMMENDED"})
        external_conns = [c for c in connections if c['remote_ip'] and c['remote_ip'] not in ['127.0.0.1', '::1']]
        if len(external_conns) > 0:
            severity = "WARNING" if len(external_conns) > 10 else "INFO"
            sample_ips = list(set([c['remote_ip'] for c in external_conns]))[:5]
            self.logger.log_event("NETWORK_TRAFFIC", severity,
                f"{len(external_conns)} adet harici/dış bağlantı tespit edildi.",
                {"sample_ips": sample_ips})

    def run_cycle(self):
        self.analyze_traffic()

# ==============================================================================
# ANA ORKESTRATÖR
# ==============================================================================

class SecureFolderNetworkAgent:
    def __init__(self):
        self.config = SecurityConfig()
        self.logger = JarvisLogger(self.config.LOG_DB_PATH)
        self.fim = FileIntegrityMonitor(self.config, self.logger)
        self.net_agent = NetworkSecurityAgent(self.config, self.logger)
        self.running = False
        self.alert_callback = None

    def register_alert_handler(self, callback_func):
        self.alert_callback = callback_func

    def start_monitoring(self):
        self.running = True
        self.logger.log_event("AGENT_START", "INFO", "Tam Güvenli Ajan Başlatıldı. İzleme aktif.")
        self.fim.scan_files()
        self.net_agent.run_cycle()
        while self.running:
            try:
                self.fim.scan_files()
                time.sleep(self.config.FILE_SCAN_INTERVAL)
                self.net_agent.run_cycle()
                time.sleep(self.config.NETWORK_SCAN_INTERVAL)
            except KeyboardInterrupt:
                self.stop_monitoring()
            except Exception as e:
                self.logger.log_event("RUNTIME_ERROR", "CRITICAL", f"Beklenmeyen hata: {e}")
                time.sleep(10)

    def stop_monitoring(self):
        self.running = False
        self.logger.log_event("AGENT_STOP", "INFO", "Ajan durduruldu.")
        print("Ajan kapatılıyor...")

if __name__ == "__main__":
    print("=" * 60)
    print("🛡️  KÜRESEL İMECE DÜNYASI - GÜVENLİK AJANI v7.2")
    print("=" * 60)
    agent = SecureFolderNetworkAgent()
    try:
        agent.start_monitoring()
    except Exception as e:
        print(f"FATAL ERROR: {e}")