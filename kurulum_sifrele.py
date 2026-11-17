# -*- coding: utf-8 -*-
"""DPAPI kasasını yerel bir KEY=VALUE kaynağından kurar ya da günceller.

Bu dosya SIR DEĞERİ TAŞIMAZ ve var olan kasayı silmez: eski sürüm hem sabit
kodlanmış kırpık anahtarlar içeriyordu hem de gerçek kimliği siliyordu.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from core.dpapi_vault import DpapiVaultError, ProtectedLocalVault, parse_env_assignments

# Kullanıcı bilinçli olarak "canlı" demeden hiçbir yayılım bayrağı açılmaz.
KANITLANMASI_GEREKEN = {
    "TRM_DISTRIBUTION_MODE": {"simulate", "pasif"},
    "TRM_AUTONOMOUS_DISTRIBUTION_ENABLED": {"0"},
    "TRM_MAGAZA_API_ENABLED": {"0"},
    "TRM_STORE_SIMULATE": {"1"},
}


def yukle(kaynak: Path):
    if not kaynak.is_file() or kaynak.is_symlink():
        raise DpapiVaultError(f"Kaynak dosya okunamıyor: {kaynak}")
    return parse_env_assignments(kaynak.read_text(encoding="utf-8", errors="replace"))


def setup_dpapi_vault(kaynak: Path, izin_canli=False):
    values = yukle(kaynak)
    if not values:
        raise DpapiVaultError("Kaynak dosyada hiç KEY=VALUE satırı yok")
    if not izin_canli:
        # Pasif olmayan yayılım bayrakları atılır; kasadaki eski (pasif) değer kalır.
        values = {k: v for k, v in values.items()
                  if k not in KANITLANMASI_GEREKEN or str(v) in KANITLANMASI_GEREKEN[k]}
    vault = ProtectedLocalVault.from_default_location()
    if vault.exists():
        # Operator bu betigi elle bir kaynak dosyayla calistirdigi icin
        # degerler bilincli: kasada ayni adla duran anahtar guncellenir.
        rapor = vault.merge(values, backup_tag="kurulum", cakisma="ez")
    else:
        vault.enroll(environment=values)
        rapor = {"status": "enrolled", "total_environment_keys": len(values)}
    rapor["anahtar_sayisi_girilen"] = len(values)
    rapor["anahtar_adlari"] = sorted(values)
    return rapor


def main(argv=None):
    parser = argparse.ArgumentParser(description="DPAPI kasasını yerel kaynak dosyayla kur/güncelle")
    parser.add_argument("--kaynak", required=False, help="Yerel KEY=VALUE dosyası (ör. secrets.env)")
    parser.add_argument("--kanli", action="store_true", help="Yayılım bayraklarınıda kasaya yaz (bilinçli canlı onayı)")
    parser.add_argument("--durum", action="store_true", help="Yalnızca güvenli kayıt durumunu yaz")
    args = parser.parse_args(argv)
    vault = ProtectedLocalVault.from_default_location()
    if args.durum or not args.kaynak:
        data = vault.load()
        print(json.dumps({
            "enrolled": data is not None,
            "environment_key_count": len(data["environment"]) if data else 0,
            "protected_files": sorted((data or {}).get("protected_files_b64", {})) if data else [],
            "deger_basilmadi": True,
        }, ensure_ascii=False, indent=2))
        return 0 if data else 78
    try:
        rapor = setup_dpapi_vault(Path(args.kaynak).resolve(), izin_canli=args.kanli)
        print(json.dumps(rapor, ensure_ascii=False, indent=2))
        return 0
    except (DpapiVaultError, OSError) as exc:
        print(json.dumps({"status": "reddedildi", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
