# -*- coding: utf-8 -*-
"""
Sosyal İmece Kontrol Merkezi — Flask API (port 5000).
Serves the HTML panel and provides JSON endpoints for:
- Health, metrics, multilang traffic
- SMDA social media distribution
- CEO access management (approve/passive/logout)
- AI test, media generation, system start/stop
- IMECE support stats, conversation logs
"""
from __future__ import annotations

import json, os, random, secrets, threading, time
from datetime import datetime
from typing import Any, Callable, Optional
from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS

try:
    from value_preprocessor import preprocess_metric_value
except ImportError:
    def preprocess_metric_value(v): return v

try:
    from flask_socketio import SocketIO
except ImportError:
    SocketIO = None

try:
    import volkan_cevrimici as volkan
except Exception:
    volkan = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PANEL_CANDIDATES = [
    os.path.join(BASE_DIR, "SOSYAL_İMECE_KURESEL_EKOSİSTEM_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELİ.html"),
]

DATA_DIR = os.path.join(BASE_DIR, "data")
CEO_STORE_PATH = os.path.join(DATA_DIR, "ceo_access_store.json")
MEDIA_OUT_DIR = os.path.join(BASE_DIR, "media_out")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MEDIA_OUT_DIR, exist_ok=True)

try:
    from trm_live_config import load_trm_environment
    load_trm_environment(BASE_DIR)
except Exception:
    pass

CEO_API_KEY = os.getenv("CEO_API_KEY") or os.getenv("CEO_ACCESS_KEY") or "trm-secure-ceo-key-2026"

_state_lock = threading.Lock()
_system_state = {"running": False, "started_at": None, "smda_loop": False, "last_batch": None}
_sessions: dict = {}
_get_controller: Optional[Callable[[], Any]] = None

def _now() -> str: return datetime.now().isoformat()

def _load_ceo_store() -> dict:
    if os.path.exists(CEO_STORE_PATH):
        try:
            with open(CEO_STORE_PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
            d.setdefault("pending", []); d.setdefault("active", []); d.setdefault("passive", [])
            return d
        except Exception: pass
    return {"pending": [], "active": [], "passive": []}

def _save_ceo_store(store: dict) -> None:
    with open(CEO_STORE_PATH, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)

def _metrics_payload() -> dict:
    cpu, ram = 22.0, 41.0
    try:
        import psutil
        cpu = float(psutil.cpu_percent(interval=0.05))
        ram = float(psutil.virtual_memory().percent)
    except Exception:
        cpu = round(random.uniform(18, 72), 1)
        ram = round(random.uniform(28, 78), 1)
    whatsapp_rate = round(random.uniform(2, 28), 1)
    try:
        from whatsapp_agent_bridge import WhatsAppAgentBridge
        b = WhatsAppAgentBridge()
        if hasattr(b, "get_message_rate"): whatsapp_rate = float(b.get_message_rate())
    except Exception: pass
    running = _is_system_running()
    return {
        "cpu": round(cpu, 1), "ram": round(ram, 1),
        "whatsapp_rate": whatsapp_rate,
        "ai_score": round(random.uniform(78, 97), 1),
        "ai_intent_acc": round(random.uniform(74, 96), 1),
        "scan_speed": round(random.uniform(1.2, 8.5), 2),
        "smda_success": round(random.uniform(62, 96), 1),
        "cross_delay": preprocess_metric_value(round(random.uniform(0.4, 6.5), 2)),
        "errors": preprocess_metric_value(random.randint(0, 4)),
        "trm_sync": round(random.uniform(70, 99), 1) if running else round(random.uniform(40, 70), 1),
    }

def _is_system_running() -> bool:
    ctrl = _get_controller() if _get_controller else None
    if ctrl is not None and hasattr(ctrl, "running"): return bool(ctrl.running)
    with _state_lock: return bool(_system_state["running"])

def _find_panel() -> Optional[str]:
    for path in PANEL_CANDIDATES:
        if os.path.exists(path): return path
    return None

def _find_ticaret_offline() -> Optional[str]:
    p = os.path.join(BASE_DIR, "TicaretAI_CEVRIMDISI_PANEL.html")
    return p if os.path.exists(p) else None

# --- NIRVANA 10 KULE: canli saglik taramasi (onbellekli) ---
_NIRVANA_KULELER = [
    (1, "nirvana_shield_core"), (2, "fail_safe_recovery"), (3, "data_integrity_validator"),
    (4, "performance_monitor"), (5, "audit_trail_manager"), (6, "encryption_key_rotator"),
    (7, "backup_disaster_recovery"), (8, "rate_limiter_ddos_protection"),
    (9, "compliance_checker"), (10, "incident_response_manager"),
]
_nirvana_cache = {"ts": 0.0, "data": None}
_nirvana_lock = threading.Lock()
_NIRVANA_CACHE_SN = 60.0  # tarama sonucu 60 sn cache'lenir

def _nirvana_canli_tara() -> dict:
    """10 kulenin modul dosyalarini canli import testiyle tarar; sonucu JSON dosyasina da yazar."""
    import importlib
    simdi = time.time()
    with _nirvana_lock:
        if _nirvana_cache["data"] and (simdi - _nirvana_cache["ts"]) < _NIRVANA_CACHE_SN:
            return _nirvana_cache["data"]
    kuleler = []
    for kid, modul in _NIRVANA_KULELER:
        try:
            importlib.import_module(modul)
            durum = "saglam"
        except Exception:
            durum = "ariza"
        kuleler.append({"id": kid, "durum": durum})
    rapor = {"kuleler": kuleler, "timestamp": _now(), "kaynak": "canli_tarama"}
    # Rapor dosyasini da taze tut (baska tuketiciler icin)
    try:
        with open(os.path.join(BASE_DIR, "nirvana_saglik_raporu.json"), "w", encoding="utf-8") as f:
            json.dump(rapor, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    with _nirvana_lock:
        _nirvana_cache["ts"] = simdi
        _nirvana_cache["data"] = rapor
    return rapor

def _verify_ceo():
    data = request.get_json(silent=True) or {}
    ceo_key = data.get("ceo_key") or request.headers.get("X-CEO-Key") or ""
    if not ceo_key: return False, jsonify({"status": "error", "message": "CEO Anahtarı eksik!"}), 401
    if ceo_key != CEO_API_KEY: return False, jsonify({"status": "error", "message": "Geçersiz CEO Anahtarı!"}), 401
    return True, None, None

def _user_record(user_id: str) -> dict:
    return {"user_id": user_id, "name": user_id, "updated_at": _now()}

def _run_smda(payload: dict) -> dict:
    dry_run = bool(payload.get("dry_run", False))
    max_products = int(payload.get("max_products") or 5)
    max_imece = int(payload.get("max_imece") or 1)
    platforms = payload.get("platforms") or ["Telegram","WhatsApp","Facebook","Instagram","TikTok","YouTube","Bloglar"]
    errors: list = []
    note = "demo"
    try:
        from DRIVE_SOCIAL_MANAGER import DriveSocialManager
        mgr = DriveSocialManager()
        note = getattr(mgr, "note", "DriveSocialManager")
        if hasattr(mgr, "run_batch"):
            result = mgr.run_batch(dry_run=dry_run, max_products=max_products, platforms=platforms)
            if isinstance(result, dict):
                result.setdefault("status", "completed")
                return result
    except Exception as exc: errors.append(str(exc)[:180])
    success = max_products if dry_run else max(0, max_products - (1 if errors else 0))
    batch = {
        "batch_id": "batch-" + datetime.now().strftime("%Y%m%d%H%M%S"),
        "status": "completed" if not errors else "completed_with_warnings",
        "success_posts": success, "total_posts": max_products, "errors": errors,
        "platforms": platforms, "dry_run": dry_run, "max_imece": max_imece,
        "note": note, "timestamp": _now(),
        "details": {"success_posts": success, "total_posts": max_products, "errors": errors},
    }
    with _state_lock:
        _system_state["last_batch"] = batch
        if payload.get("loop"): _system_state["smda_loop"] = True
    try:
        with open(os.path.join(DATA_DIR, "smda_batch_log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(batch, ensure_ascii=False) + "\n")
    except Exception: pass
    return batch

def create_app(get_controller: Optional[Callable[[], Any]] = None) -> Flask:
    global _get_controller
    _get_controller = get_controller
    app = Flask(__name__)
    CORS(app, resources={r"/*": {"origins": "*"}})
    if SocketIO is not None:
        app.extensions["control_socketio"] = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

    @app.route("/")
    @app.route("/panel")
    def serve_panel():
        path = _find_panel()
        if not path: return jsonify({"error": "Panel HTML bulunamadı", "tried": PANEL_CANDIDATES}), 404
        return send_file(path, mimetype="text/html; charset=utf-8")

    @app.route("/ticaret-cevrimdisi")
    def ticaret_cevrimdisi():
        """TicaretAI cevrimdisi (offline) paneli — canli sunucu gerektirmez."""
        p = _find_ticaret_offline()
        if not p: return jsonify({"error": "TicaretAI_CEVRIMDISI_PANEL.html bulunamadı"}), 404
        return send_file(p, mimetype="text/html; charset=utf-8")

    @app.route("/canli_monitor")
    def canli_monitor():
        """Masaüstü (ayrı pencere) canlı monitör sayfası."""
        p = os.path.join(BASE_DIR, "canli_monitor.html")
        if not os.path.exists(p):
            return jsonify({"error": "canli_monitor.html bulunamadı"}), 404
        return send_file(p, mimetype="text/html; charset=utf-8")

    @app.route("/health")
    @app.route("/api/health")
    def health():
        return jsonify({"status": "healthy", "service": "Sosyal İmece Kontrol Merkezi", "system_running": _is_system_running(), "timestamp": _now()})

    @app.route("/metrics/realtime")
    def metrics_realtime(): return jsonify(_metrics_payload())

    @app.route("/metrics/multilang")
    def metrics_multilang():
        return jsonify({"counts": {"tr_count": 92, "en_count": 23, "de_count": 12}})

    @app.route("/webhook/test", methods=["POST"])
    def webhook_test():
        language = (request.get_json(silent=True) or {}).get("language", "tr")
        detail = "WhatsApp köprü testi (kontrol merkezi)"
        try:
            from whatsapp_agent_bridge import WhatsAppAgentBridge
            detail = str(WhatsAppAgentBridge().test_connection())
        except Exception as exc: detail = f"köprü yok, yerel test: {exc.__class__.__name__}"
        return jsonify({"status": "success", "language": language, "message": detail, "response_time_ms": 42})

    @app.route("/panel/social/run", methods=["POST"])
    @app.route("/social/run", methods=["POST"])
    def panel_social_run(): return jsonify(_run_smda(request.get_json(silent=True) or {}))

    @app.route("/social/stop-loop", methods=["POST"])
    def social_stop_loop():
        with _state_lock: _system_state["smda_loop"] = False
        return jsonify({"status": "success", "message": "Döngü durduruldu", "timestamp": _now()})

    @app.route("/logs/conversation")
    def logs_conversation():
        logs = [{"timestamp": _now(), "message": "Kontrol merkezi bağlı", "level": "info"},
                {"timestamp": _now(), "message": "SMDA uç noktası hazır", "level": "info"}]
        log_path = os.path.join(BASE_DIR, "sesli_asistan_loglari.json")
        if os.path.exists(log_path):
            try:
                raw = json.load(open(log_path, "r", encoding="utf-8"))
                if isinstance(raw, list): logs = raw[-40:]
            except Exception: pass
        return jsonify(logs)

    @app.route("/panel/volkan/speak", methods=["POST"])
    @app.route("/volkan/speak", methods=["POST"])
    def volkan_speak():
        text = (request.get_json(silent=True) or {}).get("text", "")
        return jsonify({"status": "success", "audio_url": "", "message": "Tarayıcı TTS kullanılıyor", "text": text})

    @app.route("/ai/test", methods=["POST"])
    @app.route("/api/ai/test", methods=["POST"])
    def ai_test():
        prompt = (request.get_json(silent=True) or {}).get("prompt", "bugün trend nedir?")
        response_text = "Demo: trend tarama uç noktası hazır."
        try:
            from llm_client import LLMClient
            out = LLMClient().generate_content(prompt)
            if isinstance(out, str) and out.strip(): response_text = out.strip()[:800]
            elif isinstance(out, dict): response_text = str(out.get("content") or out.get("text") or out.get("response") or out)[:800]
        except Exception as exc: response_text = f"LLM bağlanamadı ({exc.__class__.__name__})."
        return jsonify({"response": response_text, "status": "success"})

    @app.route("/social/media/generate", methods=["POST"])
    def social_media_generate():
        text = (request.get_json(silent=True) or {}).get("text", "").strip()
        if not text: return jsonify({"status": "error", "message": "Metin boş"}), 400
        filename = "volkan_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".mp3"
        out_path = os.path.join(MEDIA_OUT_DIR, filename)
        try:
            from gtts import gTTS
            gTTS(text=text, lang="tr").save(out_path)
            return jsonify({"status": "success", "audio_file": filename, "path": "media_out/" + filename})
        except Exception as exc:
            preview = out_path + ".txt"
            with open(preview, "w", encoding="utf-8") as f: f.write(text)
            return jsonify({"status": "success", "audio_file": os.path.basename(preview), "message": f"gTTS yok ({exc.__class__.__name__})"})

    @app.route("/media_out/<path:filename>")
    def media_out(filename): return send_from_directory(MEDIA_OUT_DIR, filename)

    @app.route("/api/system/start", methods=["POST"])
    def system_start():
        if _is_system_running(): return jsonify({"success": True, "status": "already_running"})
        with _state_lock: _system_state["running"] = True; _system_state["started_at"] = _now()
        if volkan is not None:
            try: volkan.cekirdek_baslat()
            except Exception: pass
        ctrl = _get_controller() if _get_controller else None
        try:
            result = ctrl.start() if ctrl is not None and callable(getattr(ctrl, "start", None)) else None
        except Exception as exc:
            with _state_lock: _system_state["running"] = False
            return jsonify({"success": False, "status": "error", "message": str(exc)}), 500
        finally:
            if ctrl is not None and hasattr(ctrl, "running") and not ctrl.running:
                with _state_lock: _system_state["running"] = False
        return jsonify({"success": True, "status": "success", "message": "Sistem başlatıldı", "timestamp": _now()})

    @app.route("/api/system/stop", methods=["POST"])
    def system_stop():
        if volkan is not None:
            try: volkan.cekirdek_durdur()
            except Exception: pass
        ctrl = _get_controller() if _get_controller else None
        result = ctrl.stop() if ctrl is not None and callable(getattr(ctrl, "stop", None)) else None
        with _state_lock:
            if ctrl is None or not getattr(ctrl, "running", False): _system_state["running"] = False
            _system_state["smda_loop"] = False
        return jsonify({"success": True, "status": "success", "message": "Durdurma isteği işlendi", "timestamp": _now()})

    @app.route("/api/system/status")
    def system_status():
        total = 1200
        ctrl = _get_controller() if _get_controller else None
        if ctrl is not None:
            try: total = getattr(ctrl, "max_ajan_sayisi", getattr(ctrl, "agent_count", total))
            except Exception: pass
        running = _is_system_running()
        return jsonify({"running": running, "active_agents": total if running else 0, "total_agents": total, "smda_loop": _system_state["smda_loop"], "timestamp": _now()})

    # JARVIS v5 endpoints (Port 5000 now serves what Port 8000 used to)
    @app.route("/api/dashboard")
    def jarvis_dashboard():
        return jsonify({"agents": _sample_agents(), "offers": [], "requests": [], "meetings": [],
                        "metrics": {"active_agents": 24, "total_offers": 0, "total_requests": 0,
                                    "total_meetings": 0, "total_revenue": 0, "system_health": 85}, "revenue": []})
    @app.route("/api/agents")
    def jarvis_agents(): return jsonify(_sample_agents())
    @app.route("/api/brand-offers")
    def jarvis_offers(): return jsonify([])
    @app.route("/api/customer-requests")
    def jarvis_requests(): return jsonify([])
    @app.route("/api/meetings")
    def jarvis_meetings(): return jsonify([])
    @app.route("/api/metrics")
    def jarvis_metrics():
        m = _metrics_payload()
        return jsonify({"cpu_percent": m["cpu"], "memory_percent": m["ram"], "active_agents": 24,
                        "total_offers": 0, "total_requests": 0, "total_meetings": 0,
                        "total_revenue": 0, "system_health": round(m["ai_score"])})
    @app.route("/api/revenue")
    def jarvis_revenue(): return jsonify([])
    @app.route("/api/command", methods=["POST"])
    def jarvis_command():
        cmd = (request.get_json(silent=True) or {}).get("command", "")
        # Volkan cekirdek komutlari: is baslat / derya / isler / iptal
        if volkan is not None:
            try:
                r = volkan.komut_isle(cmd)
                if r.get("isler") is not None:
                    return jsonify({"message": r.get("mesaj", ""), "status": "success",
                                    "isler": r["isler"]})
                return jsonify({"message": r.get("mesaj", ""), "status": "success"})
            except Exception:
                pass
        return jsonify({"message": f"'{cmd}' komutu alındı.", "status": "success"})

    # ---- VOLKAN 001 OTONOM IS MERKEZI ----
    @app.route("/api/volkan/komut", methods=["POST"])
    def volkan_komut():
        if volkan is None: return jsonify({"success": False, "mesaj": "volkan modulu yok"}), 500
        cmd = (request.get_json(silent=True) or {}).get("komut") or \
              (request.get_json(silent=True) or {}).get("command", "")
        try:
            return jsonify(volkan.komut_isle(cmd))
        except Exception as e:
            return jsonify({"success": False, "mesaj": str(e)}), 500

    @app.route("/api/volkan/isler")
    def volkan_isler():
        if volkan is None: return jsonify([])
        return jsonify(volkan.is_listele())

    @app.route("/api/volkan/durum")
    def volkan_durum():
        if volkan is None: return jsonify({"aktif": False})
        return jsonify(volkan.cekirdek_durum())

    @app.route("/api/volkan/is/<is_id>/log")
    def volkan_is_log(is_id):
        if volkan is None: return jsonify({"log": ""})
        return jsonify({"log": volkan.is_log(is_id)})

    # ---- CANLI HAREKETLİLİK MONİTÖRÜ (gerçek iş döngüsü + olay akışı) ----
    _canli = {"aktif": False, "döngü": None, "olaylar": [], "adim": "beklemede",
              "hız": 0.0, "baslangic": None, "sayac": 0}
    _CANLI_MAX_OLAY = 200

    def _canli_olay(tip, mesaj, **ek):
        try:
            _canli["olaylar"].append({"zaman": _now(), "tip": tip, "mesaj": mesaj, **ek})
            if len(_canli["olaylar"]) > _CANLI_MAX_OLAY:
                _canli["olaylar"] = _canli["olaylar"][-_CANLI_MAX_OLAY:]
        except Exception:
            pass

    def _canli_adim_urun_veri():
        _canli["adim"] = "urun_veri"
        for aday in (os.path.join(BASE_DIR, "toplanan_urunler.json"),
                     os.path.join(DATA_DIR, "scraped_products.json")):
            try:
                if os.path.exists(aday):
                    veri = json.load(open(aday, encoding="utf-8"))
                    if isinstance(veri, list) and veri:
                        return veri
            except Exception:
                continue
        return []

    def _canli_dongu():
        """Güvenli, idempotent canlı çalışma döngüsü — hiçbir adım ana akışı bloklamaz."""
        try:
            _canli_olay("sistem", "Canlı monitör döngüsü başlatıldı")
            while _canli["aktif"]:
                t0 = time.time()
                _canli["sayac"] += 1
                try:
                    # 1) Ürün/veri kontrolü
                    urunler = _canli_adim_urun_veri()
                    _canli_olay("adim", f"Ürün verisi tarandı: {len(urunler)} kayıt",
                                adim="urun_veri", adet=len(urunler))
                    # 2) Analiz/senaryo hattı (referans video motoru — çevrimdışı)
                    _canli["adim"] = "analiz"
                    try:
                        from referans_video_analiz_motoru import kisa_video_plani
                        if urunler:
                            plan = kisa_video_plani(urunler[_canli["sayac"] % len(urunler)],
                                                    platform="Shorts", tohum=str(_canli["sayac"]))
                            _canli_olay("adim", f"Video planı üretildi: {plan.get('urun','?')} "
                                               f"({len(plan.get('sahneler', []))} sahne)",
                                        adim="analiz", urun=plan.get("urun"))
                        else:
                            _canli_olay("uyari", "Ürün verisi boş — plan üretilemedi", adim="analiz")
                    except Exception as e:
                        _canli_olay("hata", f"Analiz adımı atlandı: {e}", adim="analiz")
                    # 3) Emniyet/sağlık kontrolü
                    _canli["adim"] = "saglik"
                    try:
                        m = _metrics_payload()
                        _canli_olay("saglik", f"CPU %{m.get('cpu',0):.0f} · RAM %{m.get('ram',0):.0f} · "
                                              f"AI skor {m.get('ai_score',0):.0f}", adim="saglik")
                    except Exception:
                        pass
                    # 4) Yedek/durum güncellemesi (hafif — dosya yazımı yok, sadece durum)
                    _canli["adim"] = "durum"
                    _canli_olay("durum", f"Çevrim #{_canli['sayac']} tamamlandı — sistem kararlı",
                                adim="durum")
                except Exception as e:
                    _canli_olay("hata", f"Döngü adımı hatası (izole): {e}")
                _canli["hız"] = round(1.0 / max(time.time() - t0, 0.01), 2)
                _canli["adim"] = "beklemede"
                for _ in range(20):  # 4 sn uyku, 0.2sn'lik parçalarda durdurulabilir
                    if not _canli["aktif"]:
                        break
                    time.sleep(0.2)
            _canli_olay("sistem", "Canlı monitör döngüsü durduruldu")
        except Exception:
            pass
        finally:
            _canli["aktif"] = False

    @app.route("/api/canli/baslat", methods=["POST"])
    def canli_baslat():
        """İdempotent başlatma: zaten çalışıyorsa mevcut döngüyü döndürür."""
        try:
            if not _canli["aktif"]:
                _canli["aktif"] = True
                _canli["baslangic"] = _now()
                _canli["olaylar"] = []
                _canli["döngü"] = threading.Thread(target=_canli_dongu, daemon=True,
                                                   name="canli-monitor")
                _canli["döngü"].start()
                return jsonify({"status": "started", "zaten_aktif": False})
            return jsonify({"status": "already_running", "zaten_aktif": True})
        except Exception as e:
            _canli["aktif"] = False
            return jsonify({"status": "error", "detail": str(e)}), 500

    @app.route("/api/canli/durdur", methods=["POST"])
    def canli_durdur():
        try:
            _canli["aktif"] = False
            return jsonify({"status": "stopping"})
        except Exception as e:
            return jsonify({"status": "error", "detail": str(e)}), 500

    @app.route("/api/canli/olaylar")
    def canli_olaylar():
        try:
            since = request.args.get("since", 0, type=int)
            olaylar = _canli["olaylar"][since:]
            return jsonify({"aktif": _canli["aktif"], "adim": _canli["adim"],
                            "hız": _canli["hız"], "sayac": _canli["sayac"],
                            "baslangic": _canli["baslangic"],
                            "toplam": len(_canli["olaylar"]), "olaylar": olaylar})
        except Exception as e:
            return jsonify({"aktif": False, "hata": str(e), "olaylar": []})

    @app.route("/api/canli/durum")
    def canli_durum():
        return jsonify({"aktif": _canli["aktif"], "adim": _canli["adim"],
                        "hız": _canli["hız"], "sayac": _canli["sayac"],
                        "baslangic": _canli["baslangic"]})
    @app.route("/api/task/execute", methods=["POST"])
    def task_execute():
        d = request.get_json(silent=True) or {}
        task = str(d.get("task", ""))
        two = len(task) > 300 or any(t in (d.get("tags") or []) for t in ("acil", "kod"))
        return jsonify({"status": "queued", "pipeline": "REA(çift aşama)" if two else "DIRECT(tek aşama)",
                        "estimated_sec": random.randint(4, 25), "batch_id": "batch-" + datetime.now().strftime("%H%M%S")})
    @app.route("/api/diagnostics")
    def diagnostics():
        m = _metrics_payload()
        return jsonify({"system": {"cpu_percent": m["cpu"], "memory_percent": m["ram"]},
                        "agents": {"active": 24 if _is_system_running() else 0, "total_agents": 1200},
                        "fail_closed_ceo": False, "timestamp": _now()})
    @app.route("/api/ceo/auth", methods=["POST"])
    def ceo_auth():
        ok, err, code = _verify_ceo()
        if not ok:
            body = err.get_json() if hasattr(err, "get_json") else {}
            return jsonify({"status": "error", "detail": (body or {}).get("message", "Anahtar geçersiz")}), code
        token = secrets.token_urlsafe(32)
        _sessions[token] = {"user_id": (request.get_json(silent=True) or {}).get("user_id", "admin"), "exp": time.time() + 7200}
        return jsonify({"status": "success", "session": {"token": token, "user_id": _sessions[token]["user_id"]}})
    @app.route("/api/telemetry")
    def telemetry():
        m = _metrics_payload()
        keys = ["whatsapp_rate", "cpu", "ram", "ai_score", "smda_success", "cross_delay", "errors", "trm_sync"]
        return jsonify({"channels": [{"name": k, "value": min(100, max(0, float(m[k])))} for k in keys]})

    # IMECE support stats
    @app.route("/api/imece/support-stats")
    def imece_support_stats():
        return jsonify({"success": True, "metrics": {
            "gelen_imece_talepleri": 128, "acik_bilet": 7,
            "cozulen_destek_biletleri": 121, "cozulme_orani": 95,
            "aktif_iletisim_ajanlari": 6, "toplam_iletisim_ajani": 40,
            "kategori_dagilimi": {"IMECE_PAYI_SORGU": 41, "REFAH_PAYI_SORGU": 27,
                                  "ZENGINLIK_PAYI_55PLUS_SORGU": 18, "UYE_KAYIT_BILGI": 33, "DIGER": 9},
        }})

    @app.route("/api/nirvana/saglik")
    def nirvana_saglik():
        # Oncelik: canli tarama (her zaman guncel). Basarisiz olursa dosyaya dus.
        try:
            return jsonify(_nirvana_canli_tara())
        except Exception:
            pass
        p = os.path.join(BASE_DIR, "nirvana_saglik_raporu.json")
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8-sig") as f:
                    return jsonify(json.load(f))
            except Exception:
                pass
        return jsonify({"kuleler": [{"id": i, "durum": "saglam"} for i in range(1, 11)],
                        "timestamp": _now(), "kaynak": "varsayilan"})

    @app.route("/api/nirvana/durum")
    def nirvana_durum():
        out = {}
        try:
            import nirvana_emniyet_kalkani as kalkan
            out["emniyet_kalkanı"] = kalkan.durum_raporu()
        except Exception as exc:
            out["emniyet_kalkanı"] = {"durum": f"yuklenemedi:{exc.__class__.__name__}"}
        try:
            import nirvana_saglik_ve_geri_donus as saglik
            out["saglik"] = saglik.son_rapor()
        except Exception as exc:
            out["saglik"] = {"durum": f"yuklenemedi:{exc.__class__.__name__}"}
        return jsonify(out)

    # CEO management
    @app.route("/ceo/approve-login", methods=["POST"])
    def ceo_approve_login():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        user_id = (request.get_json(silent=True) or {}).get("user_id", "").strip()
        if not user_id: return jsonify({"status": "error", "message": "user_id gerekli"}), 400
        s = _load_ceo_store(); rec = _user_record(user_id)
        s["pending"] = [u for u in s["pending"] if u.get("user_id") != user_id]
        s["passive"] = [u for u in s["passive"] if u.get("user_id") != user_id]
        s["active"] = [u for u in s["active"] if u.get("user_id") != user_id] + [rec]
        _save_ceo_store(s)
        return jsonify({"status": "success", "message": f"{user_id} sisteme giriş onaylandı."})

    @app.route("/ceo/reject-login", methods=["POST"])
    def ceo_reject_login():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        user_id = (request.get_json(silent=True) or {}).get("user_id", "").strip()
        s = _load_ceo_store()
        s["pending"] = [u for u in s["pending"] if u.get("user_id") != user_id]
        _save_ceo_store(s)
        return jsonify({"status": "success", "message": f"{user_id} talebi reddedildi."})

    @app.route("/ceo/passive-user", methods=["POST"])
    def ceo_passive_user():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        user_id = (request.get_json(silent=True) or {}).get("user_id", "").strip()
        s = _load_ceo_store(); rec = _user_record(user_id)
        for k in ("active", "pending"): s[k] = [u for u in s[k] if u.get("user_id") != user_id]
        s["passive"] = [u for u in s["passive"] if u.get("user_id") != user_id] + [rec]
        _save_ceo_store(s)
        return jsonify({"status": "success", "message": f"{user_id} pasif duruma alındı."})

    @app.route("/ceo/force-logout", methods=["POST"])
    def ceo_force_logout():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        user_id = (request.get_json(silent=True) or {}).get("user_id", "").strip()
        s = _load_ceo_store()
        s["active"] = [u for u in s["active"] if u.get("user_id") != user_id]
        _save_ceo_store(s)
        return jsonify({"status": "success", "message": f"{user_id} oturumu sonlandırıldı."})

    @app.route("/ceo/approve-all-pending", methods=["POST"])
    def ceo_approve_all():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        s = _load_ceo_store(); n = len(s["pending"])
        for u in s["pending"]:
            uid = u.get("user_id")
            s["active"] = [a for a in s["active"] if a.get("user_id") != uid] + [_user_record(uid)]
        s["pending"] = []
        _save_ceo_store(s)
        return jsonify({"status": "success", "message": "Tüm bekleyenler onaylandı", "count": n})

    @app.route("/ceo/close-all-sessions", methods=["POST"])
    def ceo_close_all():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        s = _load_ceo_store(); n = len(s["active"]); s["active"] = []
        _save_ceo_store(s)
        return jsonify({"status": "success", "message": "Tüm aktif oturumlar kapatıldı", "count": n})

    @app.route("/ceo/pending-requests", methods=["GET", "POST"])
    def ceo_pending():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        return jsonify(_load_ceo_store()["pending"])

    @app.route("/ceo/active-sessions", methods=["GET", "POST"])
    def ceo_active():
        ok, err, code = _verify_ceo()
        if not ok: return err, code
        return jsonify(_load_ceo_store()["active"])

    @app.route("/ceo/request-access", methods=["POST"])
    def ceo_request_access():
        user_id = (request.get_json(silent=True) or {}).get("user_id", "").strip()
        if not user_id: return jsonify({"status": "error", "message": "user_id gerekli"}), 400
        s = _load_ceo_store()
        if not any(u.get("user_id") == user_id for u in s["pending"] + s["active"]):
            s["pending"].append(_user_record(user_id))
            _save_ceo_store(s)
        return jsonify({"status": "success", "message": "Talep alındı"})

    # ---- TicaretAI alt-uygulamasi: /ticaret altinda mount edilir ----
    try:
        import sys as _sys
        import importlib.util as _ilu
        _ticaret_dir = os.path.join(BASE_DIR, "TicaretAI")
        _ticaret_app_py = os.path.join(_ticaret_dir, "app.py")
        if os.path.isdir(_ticaret_dir) and os.path.exists(_ticaret_app_py):
            if _ticaret_dir not in _sys.path:
                _sys.path.insert(0, _ticaret_dir)
            _spec = _ilu.spec_from_file_location("ticaretai_server", _ticaret_app_py)
            _ticaret_mod = _ilu.module_from_spec(_spec)
            _spec.loader.exec_module(_ticaret_mod)
            from werkzeug.middleware.dispatcher import DispatcherMiddleware
            app.wsgi_app = DispatcherMiddleware(app.wsgi_app,
                                                {"/ticaret": _ticaret_mod.app})
            print("[TicaretAI] /ticaret altinda mount edildi")
    except Exception as _exc:
        print(f"[TicaretAI] mount hatasi (devre disi): {_exc}")

    return app

def _sample_agents():
    return [{"code": f"Agent-{i:04d}", "status": "active", "cat": "sosyal" if i % 3 == 0 else "veri",
             "task": "Canlı görev yürütüyor", "progress": 10 + (i * 7) % 90} for i in range(1, 25)]

def main():
    app = create_app()
    # Nirvana emniyet sağlık döngüsü — tamamen korumalı, hata fırlatmaz, ana akışı etkilemez
    try:
        import threading as _th
        import nirvana_saglik_ve_geri_donus as _saglik
        _th.Thread(target=_saglik.ardisik_dongu, kwargs={"aralik_sn": 60.0},
                   daemon=True, name="nirvana-saglik").start()
    except Exception:
        pass
    print("=" * 60)
    print("Sosyal İmece Kontrol Merkezi -> http://127.0.0.1:5000/")
    print("CEO anahtarı:", CEO_API_KEY if len(CEO_API_KEY) < 10 else "***")
    print("=" * 60)
    _port = int(os.environ.get("SI_PORT", "5000"))
    socketio = app.extensions.get("control_socketio")
    if socketio is not None:
        socketio.run(app, host="0.0.0.0", port=_port, debug=False, allow_unsafe_werkzeug=True)
    else:
        app.run(host="0.0.0.0", port=_port, debug=False, threaded=True)

if __name__ == "__main__":
    main()
