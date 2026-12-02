# -*- coding: utf-8 -*-
"""
Tam Otomasyon — Tek tıkla çalışır B2B pipeline:
  1) KEŞİF   : Web'den üretici/toptancı + perakende firma toplama (TR + yurt dışı)
  2) SKOR    : Uygunluk skorlama, eşleştirme
  3) ULAŞIM  : Doğru dilde tanıtım/tedarik e-postası taslakları (SMTP varsa gönderim)
  4) SÖZLEŞME: Ürün-komisyon sözleşmesi taslakları (TR/EN/DE)
  5) TAKİP   : Yanıt → görüşme → sözleşme → satış → komisyon pipeline takibi
Kullanıcı sadece izler; tüm adımlar loglanır.
"""
import json, threading, time
from datetime import datetime
import veritabani as db
import skor_motoru as sk
import email_motoru as em
import musteri_avcisi as avci
import kaynak_toplayici as kt
import sozlesme_motoru as sm
import ayarlar

KILIT = threading.Lock()
CALISAN = {}   # oid -> True

PIPELINE_ASAMALAR = ["kesif", "ulasilan", "gorusme", "sozlesme", "satis", "komisyon"]


def _log(oid, mesaj, seviye="bilgi"):
    db.otomasyon_log_ekle(oid, mesaj, seviye)
    print(f"[OTOMASYON #{oid}] {mesaj}")


def _asama(oid, ad):
    db.otomasyon_guncelle(oid, asama=ad)
    _log(oid, f"═══ AŞAMA: {ad.upper()} ═══", "ok")


def _calisiyor_mu():
    return any(CALISAN.values())


def baslat(urun, ulke="", sektor="", limit=8, komisyon=10.0,
           yonler=None, gonder=False, gonderen=""):
    """Tam otomasyon sürecini başlatır. Dönen: (ok, mesaj, oid)"""
    if _calisiyor_mu():
        return False, "Zaten çalışan bir otomasyon var", None
    yonler = yonler or ["tedarikci", "perakende"]
    oid = db.otomasyon_olustur(
        f"{urun} — {ulke or 'Dünya'} ({datetime.now():%d.%m %H:%M})",
        {"urun": urun, "ulke": ulke, "sektor": sektor, "limit": limit,
         "komisyon": komisyon, "yonler": yonler, "gonder": gonder})
    CALISAN[oid] = True
    threading.Thread(target=_calistir,
                     args=(oid, urun, ulke, sektor, int(limit),
                           float(komisyon), yonler, gonder, gonderen),
                     daemon=True).start()
    return True, "baslatildi", oid


def durdur(oid=None):
    """Çalışan otomasyonu durdur (mevcut adım bitsin, yenisi başlamasın)."""
    if oid is None:
        for k in CALISAN: CALISAN[k] = False
    elif oid in CALISAN:
        CALISAN[oid] = False
    return True


def _calistir(oid, urun, ulke, sektor, limit, komisyon, yonler, gonder, gonderen):
    try:
        _log(oid, f"Tam otomasyon başladı | ürün={urun} ülke={ulke or 'dünya'} "
                  f"sektör={sektor or '-'} limit={limit} komisyon=%{komisyon} "
                  f"yönler={'+'.join(yonler)} gönder={gonder}", "ok")

        # ── AŞAMA 1: KEŞİF ──────────────────────────────
        _asama(oid, "kesif")
        toplam_eklenen = 0
        for rol in yonler:
            sorgular = kt.sektor_sorgulari(urun, ulke, rol=rol)[:6]
            for s in sorgular:
                if not CALISAN.get(oid, True):
                    _log(oid, "⏹ Durduruldu", "hata"); return _bitir(oid, "durdu")
                try:
                    r = kt.topla(s, ulke=ulke, sektor=sektor or urun,
                                 limit=max(2, limit // 2), rol=rol)
                    toplam_eklenen += r["eklenen"]
                    _log(oid, f"  🔎 '{s}' → {r['bulunan']} bulundu, "
                              f"{r['eklenen']} eklendi ({rol})")
                except Exception as e:
                    _log(oid, f"  ⚠ arama hatası '{s}': {e}", "hata")
                time.sleep(1)
        _log(oid, f"Keşif bitti: {toplam_eklenen} yeni firma eklendi", "ok")

        # ── AŞAMA 2: SKOR + KAMPANYALAR ──────────────────
        _asama(oid, "skorlama")
        kampanya_idler = []
        for rol in yonler:
            yon = "tedarikci" if rol == "tedarikci" else "perakende"
            kid = db.kampanya_olustur(
                f"OTO-{urun[:20]}-{yon}", urun=urun,
                hedef_ulke=ulke, hedef_sektor=sektor, hedef_skor=40, yon=yon)
            kampanya_idler.append(kid)
            _log(oid, f"Kampanya #{kid} oluşturuldu (yön={yon})")

        # ── AŞAMA 3: ULAŞIM (taslak/gönderim) ────────────
        _asama(oid, "ulasim")
        for kid in kampanya_idler:
            if not CALISAN.get(oid, True):
                _log(oid, "⏹ Durduruldu", "hata"); return _bitir(oid, "durdu")
            _log(oid, f"Kampanya #{kid} çalışıyor (gonder={gonder})...")
            try:
                avci.kampanya_calistir(kid, gonder=gonder,
                                       gonderen=gonderen or "Sirketimiz")
            except Exception as e:
                _log(oid, f"  ⚠ kampanya hatası: {e}", "hata")
            # skoru yüksek firmaları pipeline'a 'ulasilan' işaretle
            k = db.kampanya_getir(kid) or {}
            for f in db.firma_listele(limit=500):
                if f.get("skor", 0) >= 40 and not f.get("pipeline"):
                    db.firma_pipeline_guncelle(f["id"], "ulasilan")

        # ── AŞAMA 4: SÖZLEŞME TASLAKLARI ─────────────────
        _asama(oid, "sozlesme")
        uretilen = 0
        for rol in yonler:
            for f in db.firma_listele(rol=rol, limit=500):
                if (f.get("skor") or 0) < 40:
                    continue
                # bu ürün için zaten sözleşme var mı?
                c = db.baglan()
                var = c.execute(
                    "SELECT COUNT(*) FROM sozlesmeler WHERE firma_id=? AND urun=?",
                    (f["id"], urun)).fetchone()[0]
                c.close()
                if var:
                    continue
                icerik = sm.sozlesme_uret(f, urun=urun, komisyon=komisyon,
                                          dil=None, yon=rol)
                sid = db.sozlesme_ekle(f["id"], urun=urun, komisyon=komisyon,
                                       dil=sk.firma_dili(f), yon=rol,
                                       konu=f"{urun} — Komisyon Sözleşmesi",
                                       icerik=icerik)
                db.firma_pipeline_guncelle(f["id"], "sozlesme")
                db.aktivite_ekle(f["id"], None, "sozlesme_taslak",
                                 f"Sözleşme taslağı #{sid} oluşturuldu (%{komisyon})")
                uretilen += 1
                _log(oid, f"  📄 Sözleşme #{sid}: {f['ad']} ({rol}, "
                          f"{sk.firma_dili(f)})")
        _log(oid, f"Sözleşme aşaması bitti: {uretilen} taslak üretildi", "ok")

        # ── AŞAMA 5: TAKİP PLANI ─────────────────────────
        _asama(oid, "takip")
        n = avci.takip_planla(gun=3)
        _log(oid, f"Takip planı: {n} takip taslağı üretildi", "ok")

        _bitir(oid, "tamamlandi")
    except Exception as e:
        _log(oid, f"HATA: {e}", "hata")
        try:
            db.otomasyon_guncelle(oid, durum="hata")
        except Exception:
            pass
    finally:
        CALISAN.pop(oid, None)


def _bitir(oid, durum):
    ist = db.istatistik()
    soz = len(db.sozlesme_listele())
    db.otomasyon_guncelle(oid, durum=durum, asama=durum,
                          bitis=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                          istatistik=json.dumps({**ist, "sozlesme": soz},
                                                ensure_ascii=False))
    _log(oid, f"■ Otomasyon {durum.upper()} | firma={ist['firma']} "
              f"taslak={ist['taslak']} sözleşme={soz}", "ok")
    return durum
