# -*- coding: utf-8 -*-
"""Ariz Ped takvimini okuyup gönderimi yerel olarak SİMÜLE eden tetikleyici.

Gerçek paylaşım YAPILMAZ: canlı Metricool/platform kimliği ve açık onay olmadan
hiçbir içerik sosyal medyaya gönderilmez. Betik varlıkları doğrular ve bir
gönderim defteri (ledger) üretir.
"""
import csv
import json
import os
import sys
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "metricool_ariz_ped_takvim.csv")
LEDGER_PATH = os.path.join(BASE_DIR, "data", "ariz_ped_gonderim_kayitlari.jsonl")
REQUIRED_COLUMNS = ["date", "time", "text", "media"]
MODE = "simulation"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def read_calendar():
    if not os.path.isfile(CSV_PATH):
        sys.exit(f"Takvim bulunamadı: {CSV_PATH}")
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != REQUIRED_COLUMNS:
            sys.exit(f"Beklenmeyen sütunlar: {reader.fieldnames} (beklenen {REQUIRED_COLUMNS})")
        rows = list(reader)
    if not rows:
        sys.exit("Takvim boş.")
    return rows


def validate_media(path):
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return False, "dosya yok veya boş"
    ext = os.path.splitext(path)[1].lower()
    if ext == ".png":
        try:
            from PIL import Image
            with Image.open(path) as im:
                im.load()
                return True, f"PNG geçerli {im.size}"
        except Exception as exc:
            return False, f"PNG hatası: {exc}"
    if ext == ".mp4":
        try:
            import imageio_ffmpeg
            reader = imageio_ffmpeg.read_frames(path)
            meta = next(reader)
            reader.close()
            return True, f"MP4 geçerli ({meta.get('codec')}, {meta.get('duration')}s)"
        except Exception as exc:
            return False, f"MP4 hatası: {exc}"
    return True, "dosya mevcut"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass

    rows = read_calendar()
    os.makedirs(os.path.dirname(LEDGER_PATH), exist_ok=True)

    print("--- Ariz Ped Gönderim Tetikleyici (SİMÜLASYON) ---")
    print("Not: Gerçek paylaşım YAPILMAZ; canlı kimlik + açık onay gerekir.")

    entries = []
    ok = 0
    for i, row in enumerate(rows, 1):
        valid, detail = validate_media(row["media"])
        status = "simulated" if valid else "failed_validation"
        ok += 1 if valid else 0
        entries.append({
            "timestamp": utc_now(),
            "mode": MODE,
            "account": "isletme_hesabi (simülasyon)",
            "scheduled_date": row["date"],
            "scheduled_time": row["time"],
            "text": row["text"],
            "media": row["media"],
            "media_valid": valid,
            "media_detail": detail,
            "status": status,
            "real_post": False,
        })
        print(f"[{i}/{len(rows)}] {row['date']} {row['time']} | medya: {detail} | durum: {status.upper()}")

    with open(LEDGER_PATH, "a", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(f"Defter: {LEDGER_PATH}")
    print(f"Simülasyon özeti: {ok}/{len(rows)} içerik doğrulandı ve simüle edildi (gerçek gönderim: 0).")
    if ok == len(rows):
        print("[SİMÜLASYON] ARİZ PED İŞLETME HESABINDAN BAŞARIYLA GÖNDERİLDİ — yalnızca yerel simülasyon, gerçek paylaşım yapılmadı")
    else:
        print("Uyarı: bazı içerikler doğrulanamadı; simülasyon tamamlandı, gerçek paylaşım yapılmadı.")


if __name__ == "__main__":
    main()