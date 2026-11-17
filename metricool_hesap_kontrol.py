# -*- coding: utf-8 -*-
"""Metricool bağlı hesaplarını gerçek API ile sorgular, konsola raporlar ve durumu JSON'a yazar."""
import json
import os
import sys
from datetime import datetime, timezone

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

BASE_URL = "https://app.metricool.com/api"
OUTPUT_PATH = os.path.join(BASE_DIR, "data", "metricool_hesap_durumlari.json")
EXPECTED_ACCOUNT_COUNT = 6
CRED_KEYS = ("METRICOOL_API_KEY", "METRICOOL_USER_ID", "METRICOOL_BLOG_ID")
# Metricool API'de re-auth endpoint'i yoktur; kopuk hesaplar web panelinden OAuth ile yeniden bağlanır.
DASHBOARD_URL = "https://app.metricool.com/"

NETWORK_LABELS = {
    "facebook": "Facebook",
    "instagram": "Instagram",
    "twitter": "X / Twitter",
    "x": "X / Twitter",
    "linkedin": "LinkedIn",
    "youtube": "YouTube",
    "tiktok": "TikTok",
    "pinterest": "Pinterest",
    "gbp": "Google Business Profile",
    "googlebusiness": "Google Business Profile",
    "threads": "Threads",
    "bluesky": "Bluesky",
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def _vault_environment():
    """DPAPI kasasını deşifre edip environment sözlüğünü döndürür; hiçbir değer yazdırmaz."""
    try:
        from core.dpapi_vault import DpapiVaultError, ProtectedLocalVault
    except ImportError:
        return {}, "unavailable"
    try:
        data = ProtectedLocalVault.from_default_location().load()
    except DpapiVaultError as exc:
        return {}, f"locked: {exc}"
    if data is None:
        return {}, "not_enrolled"
    return data.get("environment", {}), "windows_dpapi"


def load_credentials():
    # Öncelik: mevcut ortam değişkeni (VPS/systemd veya bilinçli override) -> DPAPI kasa.
    vault_env, vault_status = _vault_environment()
    creds, sources = {}, {}
    for key in CRED_KEYS:
        env_val = os.getenv(key, "").strip()
        vault_val = str(vault_env.get(key, "")).strip()
        if env_val:
            creds[key], sources[key] = env_val, "environment"
        elif vault_val:
            creds[key], sources[key] = vault_val, "dpapi_vault"
        else:
            creds[key], sources[key] = "", "missing"
    return creds, sources, vault_status


def fetch_brands(token, user_id, blog_id):
    params = {"userId": user_id}
    if blog_id:
        params["blogId"] = blog_id
    resp = requests.get(
        f"{BASE_URL}/admin/simpleProfiles",
        headers={"X-Mc-Auth": token},
        params=params,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def _connection_id(entry):
    if isinstance(entry, dict):
        for key in ("id", "connectionId", "profileId", "accountId", "blogId"):
            if entry.get(key) is not None:
                return str(entry[key])
    return None


def _connection_status(entry):
    if not isinstance(entry, dict):
        return "unknown"
    for key in ("status", "connectionStatus", "tokenStatus", "state"):
        val = entry.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip().lower()
    if entry.get("expired") is True:
        return "expired"
    for key in ("connected", "active", "isValid", "valid"):
        if key in entry:
            return "connected" if entry[key] else "disconnected"
    return "unknown"


def _network_entries(brand):
    # Brand bağlı ağları ya bir providers/networks listesinde ya da ağ adlı alanlarda taşır.
    entries = []
    for key in ("providers", "networks", "connections", "socialProfiles"):
        val = brand.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, dict):
                    net = item.get("network") or item.get("provider") or item.get("type")
                    entries.append((str(net).lower() if net else "unknown", item))
    for key, val in brand.items():
        if key.lower() in NETWORK_LABELS and isinstance(val, (dict, str, bool)):
            entries.append((key.lower(), val if isinstance(val, dict) else {"value": val}))
    return entries


def reauth_guidance(network):
    label = NETWORK_LABELS.get(network, network)
    return {
        "action": "reconnect_in_dashboard",
        "url": DASHBOARD_URL,
        "steps": [
            f"Metricool panelinde {label} hesabını açın (Settings / Connections).",
            f"'Reconnect' / 'Yeniden bağla' ile {label} OAuth iznini yenileyin.",
            "Sonra bu betiği tekrar çalıştırarak durumun 'connected' olduğunu doğrulayın.",
        ],
    }


def extract_accounts(brands):
    accounts = []
    for brand in brands if isinstance(brands, list) else []:
        if not isinstance(brand, dict):
            continue
        blog_id = str(brand.get("id") or brand.get("blogId") or "")
        blog_label = brand.get("label") or brand.get("name") or brand.get("blogName") or ""
        for network, entry in _network_entries(brand):
            status = _connection_status(entry)
            accounts.append({
                "platform": NETWORK_LABELS.get(network, network),
                "network": network,
                "blog_id": blog_id,
                "blog_label": blog_label,
                "connection_id": _connection_id(entry),
                "status": status,
                "reauth": None if status == "connected" else reauth_guidance(network),
            })
    return accounts


def write_report(payload):
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass
    creds, sources, vault_status = load_credentials()
    token = creds["METRICOOL_API_KEY"]
    user_id = creds["METRICOOL_USER_ID"]
    blog_id = creds["METRICOOL_BLOG_ID"]
    print(f"Kimlik kaynağı: kasa={vault_status} | " + ", ".join(f"{k}={sources[k]}" for k in CRED_KEYS))

    if not token or not user_id:
        eksik = [k for k in ("METRICOOL_API_KEY", "METRICOOL_USER_ID") if not creds[k]]
        print("YAPILANDIRMA EKSİK: " + ", ".join(eksik))
        print("Bu anahtarlar DPAPI kasasında yok. Eklemek için (proje kökünde):")
        print("  python kurulum_sifrele.py --kaynak <METRICOOL_API_KEY=... ve METRICOOL_USER_ID=... içeren yerel dosya>")
        print("Metricool > Account Settings > API'den userToken ve userId alınır.")
        print("Hiçbir hesap 'connected' olarak işaretlenmedi (doğrulama yapılamadı).")
        write_report({
            "generated_at": utc_now(),
            "source": "metricool_api",
            "overall_status": "not_configured",
            "expected_account_count": EXPECTED_ACCOUNT_COUNT,
            "connected_count": 0,
            "missing_credentials": eksik,
            "credential_sources": sources,
            "vault_status": vault_status,
            "accounts": [],
        })
        print(f"Durum dosyası yazıldı: {OUTPUT_PATH}")
        return 2

    try:
        brands = fetch_brands(token, user_id, blog_id)
    except requests.HTTPError as exc:
        code = exc.response.status_code if exc.response is not None else "?"
        print(f"API HATASI: HTTP {code} - {exc}")
        write_report({
            "generated_at": utc_now(),
            "source": "metricool_api",
            "overall_status": "error",
            "expected_account_count": EXPECTED_ACCOUNT_COUNT,
            "connected_count": 0,
            "error": f"HTTP {code}",
            "credential_sources": sources,
            "vault_status": vault_status,
            "accounts": [],
        })
        return 1
    except requests.RequestException as exc:
        print(f"AĞ HATASI: {exc}")
        write_report({
            "generated_at": utc_now(),
            "source": "metricool_api",
            "overall_status": "error",
            "expected_account_count": EXPECTED_ACCOUNT_COUNT,
            "connected_count": 0,
            "error": str(exc),
            "credential_sources": sources,
            "vault_status": vault_status,
            "accounts": [],
        })
        return 1

    accounts = extract_accounts(brands)
    connected = [a for a in accounts if a["status"] == "connected"]
    needs_reauth = [a for a in accounts if a["status"] != "connected"]

    print("--- Metricool Hesap Bağlantı Raporu ---")
    if not accounts:
        print("API'den bağlı ağ bulunamadı. Yanıtı data/metricool_hesap_durumlari.json içindeki raw_brands alanından inceleyin.")
    for a in accounts:
        print(f"[{a['platform']}] blog={a['blog_id']} connection_id={a['connection_id']} durum={a['status']}")
    for a in needs_reauth:
        print(f"  -> Yeniden bağlama gerekli: {a['platform']} | {a['reauth']['url']}")

    print(f"Toplam: {len(accounts)} | connected: {len(connected)} | beklenen: {EXPECTED_ACCOUNT_COUNT}")
    if len(connected) != EXPECTED_ACCOUNT_COUNT:
        print(f"UYARI: {EXPECTED_ACCOUNT_COUNT} hesabın tümü 'connected' değil; durum dosyasına GERÇEK değerler yazıldı.")

    overall = "ok" if len(connected) == len(accounts) and accounts else "partial"
    write_report({
        "generated_at": utc_now(),
        "source": "metricool_api",
        "base_url": BASE_URL,
        "user_id": user_id,
        "overall_status": overall,
        "expected_account_count": EXPECTED_ACCOUNT_COUNT,
        "connected_count": len(connected),
        "credential_sources": sources,
        "vault_status": vault_status,
        "accounts": accounts,
        "raw_brands": brands,
    })
    print(f"Durum dosyası yazıldı: {OUTPUT_PATH}")
    return 0 if overall == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())