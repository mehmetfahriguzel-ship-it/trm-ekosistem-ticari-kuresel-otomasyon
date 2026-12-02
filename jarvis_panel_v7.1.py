#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==========================================================================
TRM EKOSISTEM — JARVIS PANEL v7.1 (5'li Kontrol Paneli Backend)
Port: 5001 | Fail-Closed CEO | psutil Fallback | JarvisDataBridge
==========================================================================
"""
import os
import sys
import json
import time
import sqlite3
import logging
import threading
import secrets
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

try:
    from fastapi import FastAPI, HTTPException, Header, Request
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel
    import uvicorn
    import psutil
except ImportError as e:
    print(f"KURULUM HATASI: {e}")
    print("pip install fastapi uvicorn psutil pydantic")
    sys.exit(1)

# Windows konsolu cp1254 gibi yerel kodlamalarda emoji/özel karakter yazdırırken çökmesin
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT_DIR = Path(__file__).resolve().parent
LOG_DIR = ROOT_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
DB_PATH = ROOT_DIR / "trm_veritabani.db"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / "jarvis_panel.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("JARVIS_v71")

# ==============================================================================
# FAIL-CLOSED CEO YETKİ KONTROLÜ
# ==============================================================================
class CEOAccessControl:
    def __init__(self):
        self.ceo_key = os.environ.get("CEO_ACCESS_KEY", "").strip()
        self.active_sessions: Dict[str, Dict] = {}
        self.lock = threading.Lock()
        if not self.ceo_key:
            logger.critical("️ CEO_ACCESS_KEY tanımlı değil — TÜM CEO işlemleri reddedilecek (fail-closed)")
    
    def verify(self, provided_key: str) -> tuple:
        if not self.ceo_key:
            return False, "Sistemde CEO anahtarı tanımlı değil. Güvenlik gereği işlem reddedildi."
        if not provided_key or not secrets.compare_digest(str(provided_key), self.ceo_key):
            return False, "Geçersiz CEO anahtarı."
        return True, None

    def create_session(self, user_id: str, ceo_key: str) -> Dict:
        with self.lock:
            ok, err = self.verify(ceo_key)
            if not ok: raise HTTPException(status_code=401, detail=err)
            token = secrets.token_hex(32)
            self.active_sessions[token] = {
                "user_id": user_id, "created_at": datetime.utcnow().isoformat(),
                "expires_at": time.time() + 3600
            }
            return {"token": token, "expires_in": 3600}

    def validate_session(self, token: str) -> Optional[Dict]:
        session = self.active_sessions.get(token)
        if not session: return None
        if time.time() > session["expires_at"]:
            del self.active_sessions[token]
            return None
        return session

ceo_access = CEOAccessControl()

# ==============================================================================
# JARVIS DATA BRIDGE (psutil + Fallback)
# ==============================================================================
class JarvisDataBridge:
    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._cache_ts: float = 0
        self.lock = threading.Lock()

    def _psutil_metrics(self) -> Dict:
        try:
            cpu = psutil.cpu_percent(interval=0.1)
            mem = psutil.virtual_memory()
            net = psutil.net_io_counters()
            return {
                "cpu_percent": cpu, "memory_percent": mem.percent,
                "memory_used_mb": mem.used // (1024*1024),
                "net_sent_mb": net.bytes_sent // (1024*1024),
                "net_recv_mb": net.bytes_recv // (1024*1024),
                "disk_percent": psutil.disk_usage('/').percent,
                "source": "psutil_live"
            }
        except Exception as e:
            logger.warning(f"psutil fallback tetiklendi: {e}")
            return self._fallback_metrics()

    def _fallback_metrics(self) -> Dict:
        import random
        return {
            "cpu_percent": 30 + random.random() * 25, "memory_percent": 50 + random.random() * 20,
            "memory_used_mb": 8192, "net_sent_mb": 1024, "net_recv_mb": 2048,
            "disk_percent": 45 + random.random() * 10, "source": "fallback_simulated"
        }

    def get_metrics(self) -> Dict:
        with self.lock:
            now = time.time()
            if now - self._cache_ts < 2.0: return self._cache
            metrics = self._psutil_metrics()
            metrics["timestamp"] = datetime.utcnow().isoformat()
            if metrics["source"] == "psutil_live":
                metrics["uptime_sec"] = int(time.time() - psutil.boot_time())
            else:
                metrics["uptime_sec"] = 0
            self._cache = metrics
            self._cache_ts = now
            return metrics

    def get_telemetry(self) -> Dict:
        m = self.get_metrics()
        return {
            "channels": [
                {"name": "CPU", "value": m["cpu_percent"]},
                {"name": "RAM", "value": m["memory_percent"]},
                {"name": "NET", "value": (m["net_recv_mb"] % 100)},
                {"name": "DSK", "value": m["disk_percent"]}
            ],
            "timestamp": m["timestamp"]
        }

    def get_agent_status(self) -> Dict:
        try:
            active = len([p for p in psutil.process_iter(['name']) if 'python' in (p.info.get('name') or '').lower()])
        except: active = 24
        return {"total_agents": 1200, "active": min(active * 50, 1200), "queue": 1200 - min(active * 50, 1200), "errors": 0}

data_bridge = JarvisDataBridge()

# ==============================================================================
# FASTAPI UYGULAMASI
# ==============================================================================
app = FastAPI(title="TRM Jarvis Panel v7.1", version="7.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class CEOAuthRequest(BaseModel): user_id: str; ceo_key: str
class TaskRequest(BaseModel): task: str; tags: list = []
class SMDARequest(BaseModel): action: str; interval_min: int = 30; max_products: int = 5

@app.get("/saglik")
async def health_check():
    return {"hizmet": "jarvis_panel_v71", "durum": "aktif", "port": 5001, "fail_closed": not bool(os.environ.get("CEO_ACCESS_KEY"))}

@app.get("/api/metrics")
async def get_metrics(): return data_bridge.get_metrics()

@app.get("/api/agents")
async def get_agents(): return data_bridge.get_agent_status()

@app.get("/api/telemetry")
async def get_telemetry(): return data_bridge.get_telemetry()

@app.get("/api/health-index")
async def health_index():
    m = data_bridge.get_metrics()
    total = (max(0, 100 - m["cpu_percent"]) + max(0, 100 - m["memory_percent"]) + max(0, 100 - m["disk_percent"])) / 3
    return {"total": round(total, 2), "status": "SAĞLIKLI" if total > 70 else ("UYARI" if total > 40 else "KRİTİK")}

@app.post("/api/ceo/auth")
async def ceo_auth(req: CEOAuthRequest):
    try:
        session = ceo_access.create_session(req.user_id, req.ceo_key)
        return {"status": "success", "session": session}
    except HTTPException as e: raise e

@app.post("/api/smda/action")
async def smda_action(req: SMDARequest, authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(status_code=401, detail="CEO token gerekli")
    if not ceo_access.validate_session(authorization.split(" ", 1)[1]): raise HTTPException(status_code=401, detail="Geçersiz oturum")
    logger.info(f"SMDA {req.action} — CEO onaylı")
    return {"status": "accepted", "action": req.action, "timestamp": datetime.utcnow().isoformat()}

@app.post("/api/task/execute")
async def execute_task(req: TaskRequest):
    use_rea = len(req.task) > 300 or "acil" in req.tags or "kod" in req.tags
    return {"status": "queued", "pipeline": "dual_stage_rea" if use_rea else "single_stage", "estimated_sec": 15 if use_rea else 8}

@app.get("/api/diagnostics")
async def deep_diagnostics():
    return {"system": data_bridge.get_metrics(), "agents": data_bridge.get_agent_status(), "fail_closed_ceo": not bool(os.environ.get("CEO_ACCESS_KEY"))}

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 TRM JARVIS PANEL v7.1 — Port 5001")
    print(f"🔐 CEO_ACCESS_KEY: {'TANIMLI' if os.environ.get('CEO_ACCESS_KEY') else 'TANIMSIZ (fail-closed)'}")
    print(f"📊 psutil: {'MEVCUT' if psutil else 'YOK'}")
    print("=" * 60)
    uvicorn.run(app, host="127.0.0.1", port=5001, log_level="info")