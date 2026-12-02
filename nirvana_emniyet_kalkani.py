# -*- coding: utf-8 -*-
"""
NIRVANA EMNIYET KALKANI v1.0 — Sosyal İmece Ağ & Egress Savunma Çekirdeği
=====================================================================
Videodaki 4 güvenlik katmanının savunmacı karşılığı:
  1) DNS doğrulama (geçersiz/boş/loopback/şüpheli çözümleme reddi)
  2) Egress allowlist + izolasyon (tanımsız hedefler engellenir ve loglanır)
  3) Trafik inceleme: rate-limit token bucket + jittered backoff + circuit breaker
  4) İzole ekosistem: test/simülasyon vs canlı kuyruk ayrımı (dry_run bayrağı)

TASARIM İLKELERİ (%99.9 fail-safe):
  - Hiçbir fonksiyon ana akışı kilitlemez; tüm hatalar yutulur ve loglanır.
  - dry_run=True varsayılan güvenli modda harici istek ATMAZ.
  - Tüm durum dosyaları data/nirvana_emniyet/ altında tutulur.
"""
from __future__ import annotations

import json
import os
import random
import socket
import threading
import time
from datetime import datetime
from typing import Any, Optional
from urllib.parse import urlparse

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.path.join(BASE_DIR, "data", "nirvana_emniyet")
EGRESS_LOG = os.path.join(STATE_DIR, "egress_log.json")
BREAKER_STATE = os.path.join(STATE_DIR, "circuit_breaker.json")
os.makedirs(STATE_DIR, exist_ok=True)

# --- Katman 2: Egress allowlist (varsayılan güvenli liste, env ile genişletilebilir) ---
DEFAULT_ALLOWLIST = [
    # --- Kendi sistem & ana domain ---
    "trendurunlermarket.com", "sistem.sosyalimece.org",
    # --- Mesajlaşma / Sosyal API'ler ---
    "api.telegram.org", "t.me", "telegram.me",
    "api.whatsapp.com", "wa.me", "graph.facebook.com", "graph.instagram.com",
    "api.twitter.com", "api.x.com", "x.com", "twitter.com",
    "www.youtube.com", "youtube.com", "youtu.be",
    "www.tiktok.com", "tiktok.com", "open.tiktokapis.com",
    "www.instagram.com", "instagram.com",
    "www.facebook.com", "facebook.com",
    "www.linkedin.com", "linkedin.com",
    "discord.com", "chatapi.viber.com",
    # --- LLM / medya üretim uçları (llm_client.py, uretim_motoru.py) ---
    "api.openai.com", "api.anthropic.com", "api.groq.com",
    "generativelanguage.googleapis.com", "openrouter.ai",
    "api.klingai.com", "image.pollinations.ai", "media.giphy.com",
    # --- E-ticaret / affiliate / scraping hedefleri ---
    "www.trendyol.com", "trendyol.com",
    "magazanolsun.com", "hepsiburada.com", "n11.com",
    "amazon.com", "awin.com", "cj.com",
    # --- İçerik / altyapı ---
    "api.metricool.com", "app.metricool.com", "medium.com",
    "api.netgsm.com.tr", "github.com", "raw.githubusercontent.com",
    "www.googleapis.com", "trends.google.com",
    "oauth2.googleapis.com", "accounts.google.com", "content.googleapis.com",
    "news.ycombinator.com", "hn.algolia.com", "picsum.photos",
    "ty.gl", "search.yahoo.com",
    # --- Yerel geliştirme ---
    "localhost", "127.0.0.1",
]
ALLOWLIST = set(
    h.strip().lower()
    for h in os.getenv("NIRVANA_EGRESS_ALLOWLIST", "").split(",")
    if h.strip()
) or set(DEFAULT_ALLOWLIST)

# Yerel/ağ içi hedefler yalnızca açıkça izinliyse geçer
ALLOW_PRIVATE = os.getenv("NIRVANA_ALLOW_PRIVATE", "0") == "1"

_lock = threading.Lock()

# --- Katman 3: Rate-limit + circuit breaker durumu ---
_rate: dict = {}          # host -> [timestamps]
_breaker: dict = {}       # host -> {"fails": int, "open_until": float}
RATE_LIMIT_PER_MIN = int(os.getenv("NIRVANA_RATE_PER_MIN", "30"))
BREAKER_THRESHOLD = int(os.getenv("NIRVANA_BREAKER_THRESHOLD", "5"))
BREAKER_COOLDOWN = float(os.getenv("NIRVANA_BREAKER_COOLDOWN", "120"))


def _log_egress(kayit: dict) -> None:
    """Egress kararlarını JSONL benzeri günlük dosyasına ekler. Asla hata fırlatmaz."""
    try:
        kayit["ts"] = datetime.now().isoformat()
        with _lock:
            lines = []
            if os.path.exists(EGRESS_LOG):
                with open(EGRESS_LOG, "r", encoding="utf-8") as f:
                    lines = f.read().splitlines()[-500:]
            lines.append(json.dumps(kayit, ensure_ascii=False))
            with open(EGRESS_LOG, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
    except Exception:
        pass


def _load_breaker() -> None:
    try:
        if os.path.exists(BREAKER_STATE):
            with open(BREAKER_STATE, "r", encoding="utf-8") as f:
                _breaker.update(json.load(f))
    except Exception:
        pass

_load_breaker()


def _save_breaker() -> None:
    try:
        with _lock:
            with open(BREAKER_STATE, "w", encoding="utf-8") as f:
                json.dump(_breaker, f)
    except Exception:
        pass


# ---------- Katman 1: DNS doğrulama ----------
def dogrula_dns(hostname: str, timeout: float = 5.0) -> tuple[bool, list[str], str]:
    """DNS çözümlemesini doğrular. (ok, ips, sebep) döner. Asla raise etmez."""
    try:
        host = (hostname or "").strip().lower()
        if not host:
            return False, [], "bos hostname"
        if host in ("localhost",) or host.endswith(".local") or host.endswith(".internal"):
            if not ALLOW_PRIVATE:
                return False, [], "yerel hostname engellendi"
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
        ips = sorted({i[4][0] for i in infos})
        if not ips:
            return False, [], "dns bos sonuc"
        if not ALLOW_PRIVATE:
            for ip in ips:
                if ip.startswith(("127.", "0.", "169.254.")) or ip == "::1":
                    return False, ips, "loopback/link-local cozum engellendi"
        return True, ips, "ok"
    except socket.gaierror:
        return False, [], "dns cozumleme hatasi"
    except Exception as exc:
        return False, [], f"dns beklenmeyen hata: {exc.__class__.__name__}"


# ---------- Katman 2: Egress allowlist ----------
def egress_izinli(url: str) -> tuple[bool, str]:
    """URL'nin allowlist'te olup olmadığını denetler. (izin_var, sebep)"""
    try:
        host = urlparse(url if "://" in url else "https://" + url).hostname or ""
        host = host.lower()
        if not host:
            return False, "url parse edilemedi"
        if host in ALLOWLIST:
            return True, "allowlist"
        for izin in ALLOWLIST:
            if host.endswith("." + izin) or host == izin:
                return True, "allowlist"
        return False, f"allowlist disi hedef: {host}"
    except Exception as exc:
        return False, f"url hata: {exc.__class__.__name__}"


# ---------- Katman 3: Rate limit + jittered backoff + circuit breaker ----------
def _rate_limit_ok(host: str) -> bool:
    now = time.time()
    with _lock:
        hits = [t for t in _rate.get(host, []) if now - t < 60.0]
        if len(hits) >= RATE_LIMIT_PER_MIN:
            _rate[host] = hits
            return False
        hits.append(now)
        _rate[host] = hits
        return True


def _breaker_acik(host: str) -> bool:
    st = _breaker.get(host)
    if not st:
        return False
    return time.time() < float(st.get("open_until", 0))


def _breaker_kaydet(host: str, basarili: bool) -> None:
    st = _breaker.setdefault(host, {"fails": 0, "open_until": 0})
    if basarili:
        st["fails"] = 0
        st["open_until"] = 0
    else:
        st["fails"] = int(st.get("fails", 0)) + 1
        if st["fails"] >= BREAKER_THRESHOLD:
            st["open_until"] = time.time() + BREAKER_COOLDOWN
            st["fails"] = 0
            _log_egress({"tip": "circuit_breaker_open", "host": host, "cooldown_sn": BREAKER_COOLDOWN})
    _save_breaker()


def _jitterli_bekle(deneme: int) -> float:
    """Ustel backoff + jitter: algoritma-dostu sabit örüntü üretmez."""
    taban = min(30.0, 0.5 * (2 ** deneme))
    bekle = taban * (0.5 + random.random())
    return bekle


def guvenli_istek(method: str, url: str, timeout: float = 15.0,
                 max_deneme: int = 3, dry_run: bool = True,
                 **kwargs: Any) -> Optional[Any]:
    """
    Tüm savunma katmanlarından geçen güvenli HTTP isteği.
    dry_run=True (varsayılan): GERÇEK İSTEK ATILMAZ, plan döner.
    Asla exception fırlatmaz; başarısızlıkta None döner.
    """
    try:
        izin, sebep = egress_izinli(url)
        host = urlparse(url).hostname or ""
        _log_egress({"tip": "istek", "method": method.upper(), "url": url[:200],
                     "egress": izin, "sebep": sebep, "dry_run": dry_run})
        if not izin:
            return {"durum": "engellendi", "sebep": sebep, "host": host} if dry_run else None
        if _breaker_acik(host):
            _log_egress({"tip": "circuit_breaker_reject", "host": host})
            return None
        if not _rate_limit_ok(host):
            _log_egress({"tip": "rate_limit", "host": host})
            return None
        dns_ok, ips, dns_sebep = dogrula_dns(host)
        if not dns_ok:
            _log_egress({"tip": "dns_reject", "host": host, "sebep": dns_sebep})
            return None
        if dry_run:
            return {"durum": "planlandi", "host": host, "ips": ips[:3], "dry_run": True}
        import requests  # tembel import: requests yoksa fail-safe
        son_hata = None
        for deneme in range(max_deneme):
            if deneme:
                time.sleep(_jitterli_bekle(deneme - 1))
            try:
                resp = requests.request(method.upper(), url, timeout=timeout, **kwargs)
                _breaker_kaydet(host, resp.status_code < 500)
                return resp
            except Exception as exc:
                son_hata = exc
                _log_egress({"tip": "hata", "host": host, "deneme": deneme,
                             "hata": exc.__class__.__name__})
        _breaker_kaydet(host, False)
        return None
    except Exception as exc:  # son savunma hattı: asla raise yok
        _log_egress({"tip": "kritik_hata", "hata": exc.__class__.__name__})
        return None


def durum_raporu() -> dict:
    """Kalkanın anlık durum özeti (panel/ajanlar için)."""
    try:
        acik_devreler = [h for h, s in _breaker.items()
                         if time.time() < float(s.get("open_until", 0))]
        return {
            "durum": "aktif",
            "allowlist_sayisi": len(ALLOWLIST),
            "rate_limit_per_min": RATE_LIMIT_PER_MIN,
            "breaker_esik": BREAKER_THRESHOLD,
            "acik_devreler": acik_devreler,
            "izlenen_host_sayisi": len(_rate),
            "state_dir": STATE_DIR,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception:
        return {"durum": "bilinmiyor", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    # Kuru çalıştırma (dry-run) doğrulaması
    print("[Nirvana Emniyet Kalkanı] dry-run testleri")
    print(" DNS google.com:", dogrula_dns("google.com"))
    print(" DNS bos:", dogrula_dns(""))
    print(" Egress izinli:", egress_izinli("https://api.telegram.org/botX/sendMessage"))
    print(" Egress izinsiz:", egress_izinli("https://ornek-kotu-site.xyz/x"))
    print(" Istek dry-run:", guvenli_istek("GET", "https://api.telegram.org/", dry_run=True))
    print(" Istek dry-run (engelli):", guvenli_istek("GET", "https://ornek-kotu-site.xyz/", dry_run=True))
    print(" Durum:", json.dumps(durum_raporu(), ensure_ascii=False))
