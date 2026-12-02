# -*- coding: utf-8 -*-
"""
referans_video_analiz_motoru.py — Referans Video / Açı Analiz + Kısa Video Planı Motoru

Videodaki "ürün detayındaki referans videolardan açı/sorun çıkarıp kendi
cümlelerinle kısa video üretme" yönteminin sosyal_imece uyarlaması.

Üç aşamalı modüler yapı:
  a) referans_aci_analizi(urun)      → öne çıkan video/tanıtım açıları
  b) sorun_fayda_haritasi(urun)      → hedef kitlenin sorunu + ürünün çözümü
  c) kisa_video_plani(urun, ...)     → sahne sahne, tekrar düşmeyen metin planı

GÜVENLİK / FAİL-SAFE:
  - Tamamen çevrimdışı (stdlib only). Ağ isteği YOK → Nirvana kalkanı gerekmez.
  - Her fonksiyon try/except ile izole; hata durumunda fallback şablon döner.
  - Mevcut servislere/DB'lere dokunmaz; çıktı yalnızca data/video_senaryolari/ altına.
  - Geriye dönük uyumlu: short_video_synthesizer.py ve uretim_motoru.py ile
    çakışmaz; onlara plan "girdi" olarak beslenebilir (sahne gorsel_prompt alanları).
"""
import hashlib
import json
import os
import random
import re
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VARSAYILAN_CIKTI = os.path.join(BASE_DIR, "data", "video_senaryolari")

# ---------------------------------------------------------------------------
# Kategori → sorun/çözüm sözlükleri (kural tabanlı, ağsız)
# ---------------------------------------------------------------------------
KATEGORI_KURALLARI = [
    (r"zeytin|yağ|gıda|organik|kahve|bal\b|reçel|sirke", "mutfak", {
        "sorun": "Pazardan alınan ürünlerin içeriği ve kaynağı belirsiz; sağlıklı beslenmek zor.",
        "cozum": "Organik sertifikalı, kaynağı bilinen doğal ürün; kontrollü üretim zinciri.",
        "kanit": "Sertifika bilgisi + üretici detayı + müşteri yorumları"}),
    (r"deterjan|temizlik|deterjan|sabun|şampuan|kozmetik|losyon|krem", "bakım", {
        "sorun": "Marketteki temizlik/bakım ürünleri ya aşırı kimyasal ya da etkisiz.",
        "cozum": "Konsantre formül; az miktarda daha uzun süre kullanım, cilt dostu içerik.",
        "kanit": "Önce/sonra kullanımı + içerik listesi şeffaflığı"}),
    (r"telefon|kulaklık|şarj|kablo|elektronik|tablet|laptop|akıllı", "teknoloji", {
        "sorun": "Teknoloji aksesuarlarında kalite/fiyat dengesi bozuk; çabuk bozuluyor.",
        "cozum": "Test edilmiş dayanıklı ürün; uzun garanti + hızlı kargo.",
        "kanit": "Garanti belgesi + gerçek kullanım videosu + iade kolaylığı"}),
    (r"giyim|elbise|tişört|ayakkabı|mont|kazak|çanta", "moda", {
        "sorun": "Uygun fiyatlı giyimde kalite düşük, beden/kalıp sorunları sık.",
        "cozum": "Kaliteli kumaş + doğru beden tablosu + kolay iade garantisi.",
        "kanit": "Kumaş yakın çekimi + beden rehberi + iade oranı düşük"}),
    (r"oyuncak|çocuk|bebek|anne", "aile", {
        "sorun": "Çocuk ürünlerinde güvenlik ve dayanıklılık endişesi ön planda.",
        "cozum": "Güvenlik sertifikalı, yıkanabilir ve dayanıklı tasarım.",
        "kanit": "Sertifika + ebeveyn yorumları + stres testi videosu"}),
]

VARSAYILAN_HARITA = {
    "sorun": "İhtiyaç duyulan ürünü güvenilir, uygun fiyatlı ve hızlı kargo ile bulmak zor.",
    "cozum": "Doğrulanmış tedarikçi + şeffaf fiyat + kolay iade ile risksiz alışveriş.",
    "kanit": "Gerçek ürün videosu + müşteri puanı + iade garantisi",
}

# Açı (hook) şablonları — her biri farklı psikolojik tetikleyici
ACI_SABLONLARI = {
    "soru": ["{urun} gerçekten işe yarıyor mu?", "{urun} hakkında duyduklarınız doğru mu?"],
    "istatistik": ["{urun} kullananların {pct}%\'i memnun", "Her {n}. kişiye önerilen ürün: {urun}"],
    "karsilastirma": ["Pahalı {urun} yerine bunu deneyin", "Markettekiyle aynı ama yarı fiyatına"],
    "demo": ["{urun} 10 saniyede kanıtlıyor", "Gözünüzle görün: {urun} nasıl çalışıyor"],
    "fomo": ["Stoklar tükenmeden {urun} elinizde olsun", "Bu fırsat uzun sürmez: {urun}"],
    "hikaye": ["Bir müşteri {urun} ile ne yaşadığını anlattı", "İmece olarak {urun} hikayesini araştırdık"],
}

SAHNE_YAPILARI = {
    "Shorts": [(0, 3, "hook"), (3, 8, "problem"), (8, 18, "solution"), (18, 25, "proof"), (25, 30, "cta")],
    "Reels": [(0, 3, "hook"), (3, 8, "problem"), (8, 18, "solution"), (18, 25, "proof"), (25, 30, "cta")],
    "TikTok": [(0, 3, "hook"), (3, 8, "problem"), (8, 18, "solution"), (18, 25, "proof"), (25, 30, "cta")],
    "Tanitim": [(0, 5, "hook"), (5, 15, "problem"), (15, 40, "solution"), (40, 55, "proof"), (55, 60, "cta")],
}

KELIME_VARYANTLARI = {
    "cta_1": ["Link profilde 👆", "Açıklamadaki linkten ulaşın", "Sepete ekle, link aşağıda"],
    "cta_2": ["Stoklar sınırlı — acele edin", "Bugün alın, yarın kargo", "Fırsatı kaçırmayın"],
}

# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------

def _urun_adi(urun):
    for k in ("urun_adi", "title", "name", "urun", "baslik"):
        v = urun.get(k) if isinstance(urun, dict) else None
        if v:
            return str(v).strip()
    return "Ürün"


def _urun_metin(urun):
    """Ürünle ilgili tüm metin alanlarını tek string'de birleştirir."""
    parcalar = []
    if isinstance(urun, dict):
        for k, v in urun.items():
            if isinstance(v, str) and k not in ("gorsel_url", "urun_linki", "kaynak"):
                parcalar.append(v)
            elif isinstance(v, (int, float)) and k in ("fiyat", "price"):
                parcalar.append(str(v))
    return " ".join(parcalar).lower()


def _secim(urun, havuz, tuz=""):
    """Aynı ürün için deterministik ama ürüne özgü varyant seçimi (tekrar düşürür)."""
    try:
        h = int(hashlib.md5((_urun_adi(urun) + "|" + tuz).encode("utf-8")).hexdigest(), 16)
        rng = random.Random(h)
        return rng.choice(havuz)
    except Exception:
        return havuz[0] if havuz else ""


def _guvenli(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# AŞAMA a) Referans & Açı Analizi
# ---------------------------------------------------------------------------

def referans_aci_analizi(urun):
    """Ürün metninden öne çıkan tanıtım açılarını/hook tiplerini çıkarır."""
    sonuc = _guvenli(_referans_aci_analizi_ic, urun)
    if sonuc is None:
        sonuc = [{"tip": "demo", "metin": f"{_urun_adi(urun)} — detaylı tanıtım", "oncelik": 1}]
    return sonuc


def _referans_aci_analizi_ic(urun):
    metin = _urun_metin(urun)
    ad = _urun_adi(urun)
    fiyat = urun.get("fiyat") or urun.get("price") or ""
    link = urun.get("urun_linki") or urun.get("affiliate_link") or ""

    acilar = []
    # 1) Kategori eşleşmesine göre problem/çözüm kaynaklı açılar
    for desen, kategori, kural in KATEGORI_KURALLARI:
        if re.search(desen, metin):
            acilar.append({"tip": "sorun_cozum", "kategori": kategori,
                           "metin": f"{kural['sorun']} → {kural['cozum']}", "oncelik": 1})
            break
    else:
        acilar.append({"tip": "sorun_cozum", "kategori": "genel",
                       "metin": f"{VARSAYILAN_HARITA['sorun']} → {VARSAYILAN_HARITA['cozum']}",
                       "oncelik": 2})

    # 2) Fiyat varsa karşılaştırma açısı
    if fiyat:
        acilar.append({"tip": "karsilastirma", "kategori": "fiyat",
                       "metin": f"{ad} — {fiyat} fiyatıyla, piyasa ortalamasının altında",
                       "oncelik": 2})

    # 3) Link varsa demo/CTA açısı
    if link:
        acilar.append({"tip": "demo", "kategori": "aksiyon",
                       "metin": f"Canlı inceleme ve satın alma: {link}", "oncelik": 3})

    # 4) Her zaman bir hook açısı (ürüne özel varyant)
    hook_tip = _secim(urun, list(ACI_SABLONLARI.keys()), "hook")
    sablon = _secim(urun, ACI_SABLONLARI[hook_tip], "hook_metin")
    acilar.append({"tip": "hook_" + hook_tip, "kategori": "hook",
                   "metin": sablon.format(urun=ad, pct=94, n=7), "oncelik": 0})

    acilar.sort(key=lambda a: a["oncelik"])
    return acilar[:5]


# ---------------------------------------------------------------------------
# AŞAMA b) Sorun & Fayda Haritası
# ---------------------------------------------------------------------------

def sorun_fayda_haritasi(urun):
    sonuc = _guvenli(_sorun_fayda_haritasi_ic, urun)
    if sonuc is None:
        sonuc = dict(VARSAYILAN_HARITA)
        sonuc["kategori"] = "genel"
    return sonuc


def _sorun_fayda_haritasi_ic(urun):
    metin = _urun_metin(urun)
    for desen, kategori, kural in KATEGORI_KURALLARI:
        if re.search(desen, metin):
            return {"kategori": kategori, "sorun": kural["sorun"],
                    "cozum": kural["cozum"], "kanit": kural["kanit"]}
    out = dict(VARSAYILAN_HARITA)
    out["kategori"] = "genel"
    return out


# ---------------------------------------------------------------------------
# AŞAMA c) Kendi Cümlelerinle Kısa Video Planı
# ---------------------------------------------------------------------------

def kisa_video_plani(urun, platform="Shorts", tohum=None):
    """Referans açı + sorun/fayda haritasından sahne sahne video planı üretir.

    platform: Shorts | Reels | TikTok | Tanitim
    tohum: tekrar üretimde farklı varyant için opsiyonel string
    """
    plan = _guvenli(_kisa_video_plani_ic, urun, platform, tohum)
    if plan is None:
        ad = _urun_adi(urun)
        plan = {"format": platform, "urun": ad, "durum": "fallback",
                "sahneler": [{"saniye": "0-30", "bolum": "cta",
                              "metin": f"{ad} — detaylar linkte", "gorsel_prompt": ad}],
                "metin": f"{ad} — detaylar linkte"}
    return plan


def _kisa_video_plani_ic(urun, platform, tohum):
    ad = _urun_adi(urun)
    platform = platform if platform in SAHNE_YAPILARI else "Shorts"
    tuz = (tohum or "") + "|" + ad
    acilar = referans_aci_analizi(urun)
    harita = sorun_fayda_haritasi(urun)
    link = urun.get("urun_linki") or urun.get("affiliate_link") or ""
    fiyat = urun.get("fiyat") or urun.get("price") or ""

    hook = next((a["metin"] for a in acilar if a["tip"].startswith("hook")),
                f"{ad} — incelemeye değer mi?")

    sahneler = []
    for bas, bit, bolum in SAHNE_YAPILARI[platform]:
        if bolum == "hook":
            metin = hook
        elif bolum == "problem":
            metin = harita["sorun"]
        elif bolum == "solution":
            metin = f"Çözüm: {ad}. {harita['cozum']}" + (f" Sadece {fiyat}." if fiyat else "")
        elif bolum == "proof":
            metin = f"Kanıt: {harita['kanit']}."
        else:  # cta
            cta = _secim(urun, KELIME_VARYANTLARI["cta_1"], tuz + "|cta1")
            acili = _secim(urun, KELIME_VARYANTLARI["cta_2"], tuz + "|cta2")
            metin = f"{cta} {acili}" + (f" → {link}" if link else "")
        sahneler.append({
            "saniye": f"{bas}-{bit}", "bolum": bolum, "metin": metin,
            "gorsel_prompt": f"{ad} — {bolum} sahnesi, 9:16, profesyonel ışık",
        })

    tam_metin = " ".join(s["metin"] for s in sahneler)
    return {
        "format": platform, "urun": ad, "kategori": harita["kategori"],
        "durum": "ready_for_render", "olusturma": datetime.now().isoformat(timespec="seconds"),
        "sahneler": sahneler, "metin": tam_metin,
        "cta_link": link or None,
        "uyumlu_moduller": ["short_video_synthesizer.py (script alani)",
                            "uretim_motoru.py (gorsel_prompt -> kling)"],
    }


# ---------------------------------------------------------------------------
# Toplu üretim + kalıcılık
# ---------------------------------------------------------------------------

def _urunleri_yukle(yollar=None):
    """Bilinen ürün JSON dosyalarını yükler; hiçbiri yoksa boş liste."""
    if yollar is None:
        yollar = [os.path.join(BASE_DIR, "toplanan_urunler.json"),
                  os.path.join(BASE_DIR, "data", "scraped_products.json")]
    urunler = []
    for y in yollar:
        try:
            if os.path.exists(y):
                veri = json.load(open(y, encoding="utf-8"))
                if isinstance(veri, list):
                    urunler.extend(v for v in veri if isinstance(v, dict))
        except Exception:
            continue
    return urunler


def toplu_plan_uret(urunler=None, platform="Shorts", cikti_dizin=VARSAYILAN_CIKTI):
    """Her ürün için plan üretir, JSON olarak diske yazar, özet döner."""
    try:
        os.makedirs(cikti_dizin, exist_ok=True)
    except Exception:
        cikti_dizin = BASE_DIR
    if urunler is None:
        urunler = _urunleri_yukle()

    planlar, hatalar = [], 0
    for i, urun in enumerate(urunler):
        try:
            plan = kisa_video_plani(urun, platform=platform, tohum=f"{i}")
            ad = _urun_adi(urun)
            guvenli_ad = re.sub(r"[^\w\-]+", "_", ad)[:60]
            yol = os.path.join(cikti_dizin, f"video_plani_{guvenli_ad}_{i:03d}.json")
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(plan, f, ensure_ascii=False, indent=2)
            planlar.append({"dosya": yol, "urun": ad, "format": platform})
        except Exception:
            hatalar += 1
            continue

    ozet_yol = os.path.join(cikti_dizin, "_index.json")
    try:
        with open(ozet_yol, "w", encoding="utf-8") as f:
            json.dump({"olusturma": datetime.now().isoformat(timespec="seconds"),
                       "platform": platform, "adet": len(planlar),
                       "hata": hatalar, "planlar": planlar}, f,
                      ensure_ascii=False, indent=2)
    except Exception:
        pass
    return {"uretilen": len(planlar), "hatalar": hatalar, "cikti_dizin": cikti_dizin,
            "index": ozet_yol}


# ---------------------------------------------------------------------------
# Köprü: short_video_synthesizer + uretim_motoru entegrasyonu
# ---------------------------------------------------------------------------

def uretim_koprusu(urun, platform="Shorts", tohum=None):
    """Tek üründen plan üretir ve mevcut üretim modüllerine hazır paket döner.

    Dönüş:
      {
        "plan":           kisa_video_plani çıktısı (tam sahne planı),
        "senaryo":        {"format","script","status"} → ShortVideoSynthesizer
                          .generate_short_creative(product_name, link, plan=...)
                          için 'plan' parametresi olarak da kullanılabilir,
        "kling_prompt":   tüm sahnelerin gorsel_prompt'larını birleştiren metin
                          → UretimMotoru.video_uret_kling_ai(prompt) girdisi,
        "klip_promptlari":[her sahne için ayrı Kling prompt'u] → toplu_klip_uret
      }
    Herhangi bir alt adım hata verirse ilgili alan fallback değer alır.
    """
    sonuc = {"plan": None, "senaryo": None, "kling_prompt": "", "klip_promptlari": []}
    try:
        plan = kisa_video_plani(urun, platform=platform, tohum=tohum)
        sonuc["plan"] = plan
    except Exception:
        plan = None

    ad = _urun_adi(urun)
    link = (urun.get("urun_linki") or urun.get("affiliate_link") or "") if isinstance(urun, dict) else ""

    # Synthesizer uyumlu senaryo paketi (plan doğrudan da geçilebilir)
    try:
        sonuc["senaryo"] = {
            "format": (plan or {}).get("format") or platform,
            "script": (plan or {}).get("metin") or f"{ad} — detaylar linkte: {link}",
            "status": "ready_for_render",
            "sahne_sayisi": len((plan or {}).get("sahneler", [])),
        }
    except Exception:
        sonuc["senaryo"] = {"format": platform, "script": f"{ad}", "status": "fallback"}

    # Kling promptları
    try:
        if plan and plan.get("sahneler"):
            prompts = [s.get("gorsel_prompt", ad) for s in plan["sahneler"]]
            sonuc["klip_promptlari"] = prompts
            sonuc["kling_prompt"] = " | ".join(prompts)
        else:
            sonuc["kling_prompt"] = f"{ad} — 9:16 dikey tanıtım, profesyonel ışık"
            sonuc["klip_promptlari"] = [sonuc["kling_prompt"]]
    except Exception:
        pass
    return sonuc


def uretim_zinciri_calistir(urun, platform="Shorts", uretim_motoru=None):
    """Plan → Synthesizer → (opsiyonel) UretimMotoru uçtan uca kuru test.

    uretim_motoru: UretimMotoru örneği verilirse kling_prompt ile
    video_uret_kling_ai çağrılır (modül simülasyon modunda dosya üretir).
    None bırakılırsa sadece plan+senaryo döner (tamamen çevrimdışı).
    """
    paket = uretim_koprusu(urun, platform=platform)
    sonuc = {"paket": paket, "senaryo_cikti": None, "video_cikti": None}

    try:
        from short_video_synthesizer import ShortVideoSynthesizer
        synth = ShortVideoSynthesizer()
        ad = _urun_adi(urun)
        link = (urun.get("urun_linki") or "") if isinstance(urun, dict) else ""
        sonuc["senaryo_cikti"] = synth.generate_short_creative(ad, link, plan=paket["plan"])
    except Exception as e:
        sonuc["senaryo_cikti"] = {"hata": str(e), "fallback": paket["senaryo"]}

    if uretim_motoru is not None:
        try:
            sonuc["video_cikti"] = uretim_motoru.video_uret_kling_ai(
                paket["kling_prompt"])
        except Exception as e:
            sonuc["video_cikti"] = {"status": "error", "message": str(e)}
    return sonuc


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    import sys
    platform = sys.argv[1] if len(sys.argv) > 1 else "Shorts"
    urunler = _urunleri_yukle()
    if not urunler:
        print("Urun verisi bulunamadi (toplanan_urunler.json / data/scraped_products.json)")
        return
    ozet = toplu_plan_uret(urunler, platform=platform)
    print(f"[ReferansVideoMotoru] {ozet['uretilen']} plan uretildi, {ozet['hatalar']} hata")
    print(f"Cikti: {ozet['cikti_dizin']}")
    # Örnek: ilk ürünün planını göster
    if urunler:
        ornek = kisa_video_plani(urunler[0], platform=platform, tohum="demo")
        print("--- Ornek plan (ilk urun) ---")
        print(ornek["metin"][:400])


if __name__ == "__main__":
    main()
