# -*- coding: utf-8 -*-
"""
VOLKAN 001 — Otonom İş Çekirdeği
================================
Panel kapalıyken de (sunucu çalıştığı sürece) 7/24 otonom işler.
Her iş ayrı klasörde: data/volkan_isler/<is_id>/{is.json, log.txt, cikti/}

Komutlar (yazılı/sesli -> /api/volkan/komut veya /api/command):
  derya <görev>          -> Sanal El DERYA otonom ajanına görev sevk
  iş başlat video        -> affiliate ürün videosu üret
  iş başlat lead         -> potansiyel müşteri toplama
  iş başlat ilan         -> freelance iş ilanı taraması
  iş başlat takip        -> e-posta cevap taraması
  iş başlat mail         -> takip (follow-up) mailleri
  işler / durum          -> aktif iş listesi
  iptal <id>             -> işi durdur
"""
import os, re, sys, json, time, threading, subprocess, urllib.request
from datetime import datetime, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
TICARET = os.path.join(BASE, "TicaretAI")
DEMO = os.path.join(BASE, "DemoAtolye")
IS_KOK = os.path.join(BASE, "data", "volkan_isler")
DERYA_API = "http://127.0.0.1:8000"
TICARET_API = "http://127.0.0.1:5003/ticaret/api"
PY = sys.executable

KILIT = threading.Lock()
_ISLER = {}          # id -> job dict (runtime)
_CEKIRDEK = {"aktif": False, "baslangic": None, "son_tik": None}
_ZAMANLAYICI = None

# Günlük otonom işler: (ad, saat, script)
GUNLUK_ISLER = [
    ("lead_toplama",  "08:00", os.path.join(TICARET, "potansiyel_musteri_topla.py")),
    ("is_ilani",      "08:30", os.path.join(TICARET, "is_ilani_topla.py")),
    ("cevap_takip",   "09:30", os.path.join(TICARET, "cevap_takip.py")),
    ("takip_maili",   "10:00", os.path.join(TICARET, "takip_otomatik.py")),
    ("affiliate_video","11:00", os.path.join(TICARET, "affiliate_video_uret.py")),
    ("sosyal_paylas",  "12:00", os.path.join(BASE, "metricool_yayinci.py")),
]

os.makedirs(IS_KOK, exist_ok=True)


def _simdi(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _is_klasor(is_id):
    d = os.path.join(IS_KOK, is_id)
    os.makedirs(os.path.join(d, "cikti"), exist_ok=True)
    return d


def _log_yaz(is_id, mesaj):
    try:
        with open(os.path.join(IS_KOK, is_id, "log.txt"), "a", encoding="utf-8") as f:
            f.write(f"[{_simdi()}] {mesaj}\n")
    except Exception:
        pass


def _is_kaydet(job):
    try:
        with open(os.path.join(IS_KOK, job["id"], "is.json"), "w", encoding="utf-8") as f:
            json.dump(job, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


def _post(url, body, timeout=15):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def _get(url, timeout=10):
    return json.loads(urllib.request.urlopen(url, timeout=timeout).read())


# ── İŞ YÖNETİMİ ──────────────────────────────────────────────
def is_baslat(tip, baslik, parametre=None, komut=None):
    is_id = datetime.now().strftime("%Y%m%d_%H%M%S_") + re.sub(r"[^\w]", "", tip)[:12]
    with KILIT:
        n = 1
        while is_id in _ISLER:
            is_id = is_id + f"_{n}"; n += 1
    job = {"id": is_id, "tip": tip, "baslik": baslik, "durum": "calisiyor",
           "olusturma": _simdi(), "bitis": None, "parametre": parametre or {},
           "son_adim": "basladi", "ozet": ""}
    _ISLER[is_id] = job
    _is_klasor(is_id)
    _log_yaz(is_id, f"İş başlatıldı: {baslik} (tip={tip})")
    _is_kaydet(job)
    threading.Thread(target=_is_calistir, args=(job, komut), daemon=True,
                     name=f"volkan-{is_id}").start()
    return is_id


def is_durdur(is_id):
    job = _ISLER.get(is_id)
    if not job: return False, "iş bulunamadı"
    job["durum"] = "durduruldu"; job["bitis"] = _simdi()
    _log_yaz(is_id, "İş kullanıcı tarafından durduruldu")
    _is_kaydet(job)
    # DERYA ise ajanı da durdur
    if job.get("tip") == "derya":
        try: _post(DERYA_API + "/action", {"action": "agent_stop"})
        except Exception: pass
    return True, "durduruldu"


def _is_bitir(job, durum, ozet=""):
    job["durum"] = durum; job["bitis"] = _simdi(); job["ozet"] = ozet
    _log_yaz(job["id"], f"İş {durum}: {ozet}")
    _is_kaydet(job)


# ── İŞ ÇALIŞTIRICILAR ────────────────────────────────────────
def _calistir_script_ret(job, script, argumanlar=None):
    """Scripti calistirir, returncode dondurur (is durumunu DEGISTIRMEZ)."""
    logyol = os.path.join(IS_KOK, job["id"], "log.txt")
    try:
        proc = subprocess.Popen(
            [PY, script] + (argumanlar or []),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", cwd=BASE)
        with open(logyol, "a", encoding="utf-8") as lf:
            for satir in proc.stdout:
                lf.write(satir); lf.flush()
                if job["durum"] == "durduruldu":
                    proc.kill(); break
        proc.wait(timeout=5)
        return proc.returncode
    except Exception as e:
        _log_yaz(job["id"], f"HATA: {e}")
        return -1


def _calistir_script(job, script, argumanlar=None):
    """Python scriptini iş klasörüne loglayarak çalıştırır."""
    rc = _calistir_script_ret(job, script, argumanlar)
    _is_bitir(job, "tamamlandi" if rc == 0 else "hata",
              f"script bitti rc={rc}")


def _is_calistir(job, komut):
    tip, p = job["tip"], job.get("parametre") or {}
    try:
        if tip == "derya":
            _derya_is(job, p.get("gorev", ""))
        elif tip == "script":
            _calistir_script(job, p["script"])
        elif tip == "demo_uret":
            kaynak = p.get("kaynak") or os.path.join(DEMO, "ornek")
            if not os.path.isabs(kaynak):
                kaynak = os.path.join(BASE, kaynak)
            cikti = os.path.join(IS_KOK, job["id"], "cikti", "demo.html")
            _log_yaz(job["id"], f"Demo üretiliyor: {kaynak} -> {cikti}")
            rc = _calistir_script_ret(job, os.path.join(DEMO, "demo_uret.py"),
                                      [kaynak, cikti])
            if rc == 0 and os.path.exists(cikti):
                try:
                    import shutil
                    masaustu = os.path.join(os.path.expanduser("~"), "Desktop")
                    hedef = os.path.join(masaustu, "SON_DEMO.html")
                    shutil.copy2(cikti, hedef)
                    _log_yaz(job["id"], f"Masaüstüne kopyalandı: {hedef}")
                    job["ozet"] = f"demo hazır -> {hedef}"
                except Exception as e:
                    _log_yaz(job["id"], f"Masaüstü kopyalama hatası: {e}")
            _is_bitir(job, "tamamlandi" if rc == 0 else "hata",
                      job.get("ozet") or f"script bitti rc={rc}")
        else:
            # gunluk is tipleri -> script eslesmesi
            eslesme = {t[0]: t[2] for t in GUNLUK_ISLER}
            if tip in eslesme:
                _calistir_script(job, eslesme[tip])
            else:
                _is_bitir(job, "hata", f"bilinmeyen tip: {tip}")
    except Exception as e:
        _log_yaz(job["id"], f"Çalıştırıcı hatası: {e}")
        _is_bitir(job, "hata", str(e)[:200])


def _derya_is(job, gorev):
    """Sanal El DERYA otonom ajanına görev sevk eder, durumu izler."""
    try:
        r = _post(DERYA_API + "/action", {"action": "agent_start", "value": gorev}, timeout=10)
    except Exception as e:
        _log_yaz(job["id"], f"DERYA'ya ulaşılamadı: {e}")
        _is_bitir(job, "hata", "DERYA sunucusu kapalı (port 8000)")
        return
    _log_yaz(job["id"], f"DERYA ajanına sevk edildi: {gorev[:100]}")
    job["son_adim"] = "derya_calisiyor"
    # ajan bitene dek izle (max 6 saat)
    son_durum = ""
    for _ in range(6 * 60 * 4):   # 15sn x 1440 = 6 saat
        if job["durum"] == "durduruldu":
            return
        try:
            st = _get(DERYA_API + "/status", timeout=8)
            ag = st.get("agent") or {}
            durum = ag.get("state") or ag.get("durum") or ""
            adim = ag.get("step") or ag.get("adim") or 0
            job["son_adim"] = f"derya:{durum}#{adim}"
            if durum != son_durum:
                _log_yaz(job["id"], f"DERYA durum: {durum} (adım {adim})")
                son_durum = durum
            if durum in ("done", "tamamlandi", "finished", "idle"):
                _is_bitir(job, "tamamlandi", f"DERYA ajanı bitirdi: {ag.get('summary','')[:150]}")
                return
        except Exception:
            pass
        time.sleep(15)
    _is_bitir(job, "zaman_asimi", "6 saat içinde bitmedi")


# ── ZAMANLAYICI (7/24 otonom) ────────────────────────────────
def _calisan_dosyasi(): return os.path.join(IS_KOK, "_zamanlayici.json")

def _son_calismalar():
    try: return json.load(open(_calisan_dosyasi(), encoding="utf-8"))
    except Exception: return {}

def _son_calisma_yaz(ad, tarih):
    d = _son_calismalar(); d[ad] = tarih
    json.dump(d, open(_calisan_dosyasi(), "w", encoding="utf-8"))


def _zamanlayici_dongu():
    """Her 60sn: günlük işlerin saati geldi mi / kaçırıldı mı kontrol et.
    Kaçırılan işler bir sonraki tikte telafi edilir (server kapalıysa)."""
    while _CEKIRDEK["aktif"]:
        try:
            simdi = datetime.now()
            bugun = simdi.strftime("%Y-%m-%d")
            son = _son_calismalar()
            for ad, saat, script in GUNLUK_ISLER:
                hh, mm = map(int, saat.split(":"))
                hedef = simdi.replace(hour=hh, minute=mm, second=0, microsecond=0)
                if simdi >= hedef and son.get(ad) != bugun:
                    # aynı iş zaten çalışıyorsa başlatma
                    if any(j["tip"] == ad and j["durum"] == "calisiyor" for j in _ISLER.values()):
                        continue
                    is_id = is_baslat(ad, f"Otonom: {ad}", {"script": script})
                    _log_yaz(is_id, f"Zamanlayıcı tetikledi ({saat})")
                    # bitince tarih işaretle — basitçe hemen işaretle (idempotent scriptler)
                    _son_calisma_yaz(ad, bugun)
        except Exception:
            pass
        _CEKIRDEK["son_tik"] = _simdi()
        for _ in range(60):
            if not _CEKIRDEK["aktif"]: break
            time.sleep(1)


def _yetim_isleri_isaretle():
    """Sunucu yeniden başlayinca onceki 'calisiyor' isler yetim kalir — isaretle."""
    for j in is_listele(limit=200):
        if j.get("durum") == "calisiyor" and j.get("id") not in _ISLER:
            p = os.path.join(IS_KOK, j["id"], "is.json")
            try:
                tam = json.load(open(p, encoding="utf-8"))
                tam["durum"] = "hata"; tam["bitis"] = _simdi()
                tam["ozet"] = "sunucu yeniden başladı — iş yarım kaldı"
                json.dump(tam, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                _log_yaz(j["id"], "Sunucu yeniden başladı — iş yarım kaldı olarak işaretlendi")
            except Exception:
                pass


def cekirdek_baslat():
    if _CEKIRDEK["aktif"]:
        return True
    try: _yetim_isleri_isaretle()
    except Exception: pass
    _CEKIRDEK.update({"aktif": True, "baslangic": _simdi()})
    global _ZAMANLAYICI
    _ZAMANLAYICI = threading.Thread(target=_zamanlayici_dongu, daemon=True,
                                    name="volkan-cevrimici")
    _ZAMANLAYICI.start()
    return True


def cekirdek_durdur():
    _CEKIRDEK["aktif"] = False


# ── KOMUT İŞLEME ─────────────────────────────────────────────
KOMUT_YARDIM = (
    "Volkan komutları:\n"
    "• derya <görev> — Sanal El DERYA ajanına görev ver\n"
    "• iş başlat video / lead / ilan / takip / mail / sosyal\n"
    "• demo [klasör] — interaktif ürün demosu üret (DemoAtolye)\n"
    "• işler — aktif iş listesi\n"
    "• iptal <iş-id> — işi durdur\n"
    "• durum — sistem özeti"
)


def komut_isle(metin):
    """Kullanıcı komutunu işler -> {success, mesaj, isler?}"""
    t = (metin or "").strip()
    k = t.lower()

    if k in ("", "yardim", "help", "?"):
        return {"success": True, "mesaj": KOMUT_YARDIM}

    if k in ("isler", "işler", "listele", "jobs"):
        return {"success": True, "mesaj": _is_ozet(), "isler": is_listele()}

    if k in ("durum", "status"):
        return {"success": True, "mesaj": _durum_ozet()}

    m = re.match(r"(?:iptal|durdur|stop)\s+(\S+)", k)
    if m:
        ok, msg = is_durdur(m.group(1))
        return {"success": ok, "mesaj": f"İş {m.group(1)}: {msg}"}

    m = re.match(r"derya\s+(duraklat|devam|durdur|baslat|dur)\b", k)
    if m:
        eylem = {"duraklat": "agent_pause", "devam": "agent_resume",
                 "durdur": "agent_stop", "dur": "agent_stop",
                 "baslat": "agent_resume"}[m.group(1)]
        try:
            _post(DERYA_API + "/action", {"action": eylem}, timeout=10)
            return {"success": True, "mesaj": f"DERYA ajanı: {m.group(1)}"}
        except Exception as e:
            return {"success": False, "mesaj": f"DERYA'ya ulaşılamadı: {e}"}

    m = re.match(r"(?:derya|ajan|agent)\s+cevap[:\s]+(.+)", k, re.S)
    if m:
        try:
            _post(DERYA_API + "/action", {"action": "agent_answer",
                                          "value": t.split(None, 2)[-1]}, timeout=10)
            return {"success": True, "mesaj": "DERYA ajanına cevap iletildi."}
        except Exception as e:
            return {"success": False, "mesaj": f"DERYA'ya ulaşılamadı: {e}"}

    m = re.match(r"(?:derya|ajan|agent)\s+(.+)", k, re.S)
    if m:
        gorev = t[m.start(1):].strip() if m.lastindex else t.split(None, 1)[-1]
        is_id = is_baslat("derya", f"DERYA: {gorev[:60]}", {"gorev": gorev})
        return {"success": True, "mesaj": f"DERYA ajanına sevk edildi (iş {is_id}). "
                f"İlerlemeyi 'işler' ile izleyebilirsiniz."}

    if "demo" in k or "gosterim" in k or "tanitim videosu degil demo" in k:
        m2 = re.search(r"demo\s+(\S+)", k)
        kaynak = m2.group(1) if m2 else ""
        is_id = is_baslat("demo_uret", f"Demo üretimi{': '+kaynak if kaynak else ' (örnek)'}",
                          {"kaynak": kaynak})
        return {"success": True, "mesaj": f"Demo üretimi başladı (iş {is_id}). "
                f"Çıktı: data/volkan_isler/{is_id}/cikti/demo.html"}
    if "video" in k:
        is_id = is_baslat("affiliate_video", "Affiliate ürün videosu",
                          {"script": os.path.join(TICARET, "affiliate_video_uret.py")})
        return {"success": True, "mesaj": f"Video üretimi başladı (iş {is_id})"}
    if "lead" in k or "musteri" in k or "potansiyel" in k:
        is_id = is_baslat("lead_toplama", "Potansiyel müşteri toplama")
        return {"success": True, "mesaj": f"Lead toplama başladı (iş {is_id})"}
    if "ilan" in k or "is firsat" in k or "freelance" in k:
        is_id = is_baslat("is_ilani", "İş ilanı taraması")
        return {"success": True, "mesaj": f"İlan taraması başladı (iş {is_id})"}
    if "cevap" in k or "takip tara" in k:
        is_id = is_baslat("cevap_takip", "E-posta cevap taraması")
        return {"success": True, "mesaj": f"Cevap taraması başladı (iş {is_id})"}
    if "takip mail" in k or "follow" in k:
        is_id = is_baslat("takip_maili", "Takip mailleri")
        return {"success": True, "mesaj": f"Takip maili üretimi başladı (iş {is_id})"}
    if "sosyal" in k or "paylas" in k or "metricool" in k or "gonderi" in k:
        is_id = is_baslat("sosyal_paylas", "Sosyal medya paylaşımı")
        return {"success": True, "mesaj": f"Sosyal paylaşım başlatıldı (iş {is_id})"}

    # belirsiz komut -> DERYA'ya serbest görev olarak sevk et
    is_id = is_baslat("derya", f"Serbest görev: {t[:60]}", {"gorev": t})
    return {"success": True,
            "mesaj": f"Komut anlaşılamadı — görev DERYA ajanına sevk edildi (iş {is_id}). "
                     f"İsterseniz 'yardim' yazın."}


def _is_ozet():
    aktif = [j for j in _ISLER.values() if j["durum"] == "calisiyor"]
    if not aktif: return "Şu an çalışan iş yok."
    satir = [f"{len(aktif)} aktif iş:"]
    for j in aktif[-10:]:
        satir.append(f"• {j['id']} [{j['tip']}] {j['baslik']} — {j.get('son_adim','')}")
    return "\n".join(satir)


def _durum_ozet():
    calisan = sum(1 for j in _ISLER.values() if j["durum"] == "calisiyor")
    biten = sum(1 for j in _ISLER.values() if j["durum"] in ("tamamlandi", "hata", "durduruldu"))
    return (f"Volkan çekirdeği: {'AKTİF' if _CEKIRDEK['aktif'] else 'PASİF'} | "
            f"çalışan iş: {calisan} | toplam kayıtlı iş: {biten + calisan} | "
            f"son tick: {_CEKIRDEK.get('son_tik') or '-'}")


def is_listele(limit=50):
    # runtime + diskteki is.json'lari birlestir
    out = {}
    for j in _ISLER.values():
        out[j["id"]] = {k: j.get(k) for k in
                        ("id", "tip", "baslik", "durum", "olusturma", "bitis",
                         "son_adim", "ozet")}
    try:
        for d in os.listdir(IS_KOK):
            p = os.path.join(IS_KOK, d, "is.json")
            if os.path.exists(p) and d not in out:
                try:
                    j = json.load(open(p, encoding="utf-8"))
                    out[d] = {k: j.get(k) for k in
                              ("id", "tip", "baslik", "durum", "olusturma",
                               "bitis", "son_adim", "ozet")}
                except Exception: pass
    except Exception: pass
    return sorted(out.values(), key=lambda x: x.get("olusturma", ""), reverse=True)[:limit]


def is_log(is_id, son=40):
    try:
        p = os.path.join(IS_KOK, is_id, "log.txt")
        if not os.path.exists(p): return ""
        satirlar = open(p, encoding="utf-8", errors="replace").read().splitlines()
        return "\n".join(satirlar[-son:])
    except Exception:
        return ""


def cekirdek_durum():
    return {"aktif": _CEKIRDEK["aktif"], "baslangic": _CEKIRDEK["baslangic"],
            "son_tik": _CEKIRDEK.get("son_tik"),
            "calisan_is": sum(1 for j in _ISLER.values() if j["durum"] == "calisiyor"),
            "toplam_is": len(_ISLER)}
