#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TRM Otonom Ekosistemi - DNP (Dinamik Niş Profilleme) Ajanı
SON DÜZELTME: Weight (ağırlık) sistemi ve secilen_kategori_adi hatası kalıcı olarak çözüldü.
"""
import logging
from datetime import datetime
from typing import Dict

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DNPAgent:
    def __init__(self, agent_id=160, parametre_esik_degerleri=None):
        self.id = agent_id
        self.name = f"DNPAgent-{agent_id}"
        self.parametre_esik_degerleri = parametre_esik_degerleri or {}
        
        # ÖNEMLİ: Her kategorinin öncelik seviyesi (weight) var.
        self.nis_kategorileri = {
            "ev_mutfak": {
                "weight": 3,
                "keywords": ["mutfak", "robot", "pratik", "ev hanımı", "çeyiz", "dekorasyon", "yemek", "pişirme", "hazırlık"],
                "meta_tags": ["Pratik Ev Aletleri", "Mutfak Çözümleri", "Çeyiz Alışverişi"],
                "target_audience": "Ev ve yemek kategorisine ilgi duyan kitle"
            },
            "teknoloji_elektronik": {
                "weight": 2,
                "keywords": ["kulaklık", "akıllı", "telefon", "şarj", "aparat", "gaming", "aksesuar", "bluetooth"],
                "meta_tags": ["Teknoloji Trendleri", "Akıllı Aksesuarlar", "Fiyat Performans"],
                "target_audience": "Teknoloji ve pratik elektronik meraklıları"
            },
            "kisisel_bakim_moda": {
                "weight": 1,
                "keywords": ["çanta", "makyaj", "bakım", "kombin", "elbise", "kozmetik", "saat"],
                "meta_tags": ["Kişisel Bakım", "Moda Kombinleri", "Günün Trendi"],
                "target_audience": "Moda, kozmetik ve giyim alışverişi yapan kitle"
            }
        }

    def profil_analizi_yap(self, urun_basligi: str) -> Dict:
        baslik_lower = urun_basligi.lower()
        secilen_profil = None
        secilen_kategori_adi = None  # <-- DÜZELTME: Doğru kategori adını burada saklıyoruz
        en_yuksek_skor = 0
        en_yuksek_weight = 0
        
        for kategori, veri in self.nis_kategorileri.items():
            kelime_skor = sum(1 for kw in veri["keywords"] if kw in baslik_lower)
            toplam_skor = kelime_skor * veri["weight"]
            
            if toplam_skor > en_yuksek_skor or (toplam_skor == en_yuksek_skor and veri["weight"] > en_yuksek_weight):
                en_yuksek_skor = toplam_skor
                en_yuksek_weight = veri["weight"]
                secilen_profil = veri
                secilen_kategori_adi = kategori  # <-- Eşleşen kategori adını kaydet

        if not secilen_profil or en_yuksek_skor == 0:
            return {"kategori": "genel_trend", "meta_tags": ["Trend Ürünler"], "target_audience": "Genel kitle", "guven_skoru": 1.0}
            
        guven_skoru = float(en_yuksek_skor / (10 * en_yuksek_weight))
        logger.info(f"✅ Kategori eşleşmesi: '{urun_basligi[:50]}' -> {secilen_profil['target_audience']} (Skor: {guven_skoru:.2f})")
        
        return {
            "kategori": secilen_kategori_adi,  # <-- DÜZELTME: Artık son döngü değerini değil, gerçek eşleşeni döndürür
            "meta_tags": secilen_profil["meta_tags"],
            "target_audience": secilen_profil["target_audience"],
            "guven_skoru": guven_skoru
        }

    def icerik_filtresi_ve_seo_dopingi(self, urun: Dict) -> Dict:
        profil = self.profil_analizi_yap(urun.get("title", ""))
        return {
            **urun, 
            "dnp_kategori": profil["kategori"], 
            "dnp_target": profil["target_audience"], 
            "seo_tags": [f"#{t.replace(' ', '')}" for t in profil["meta_tags"]], 
            "processed_at": datetime.now().isoformat()
        }

    def run(self):
        logger.info(f"🎯 {self.name} çalışıyor. DNP profilleme aktif.")
        self.icerik_filtresi_ve_seo_dopingi({"title": "Pratik Mutfak Robotu - Otonom Test"})

    def denetle(self, tum_ajanlar=None):
        logger.info(f"🛡️ {self.name} denetim yapıyor. Kontrol edilen ajan: {len(tum_ajanlar) if tum_ajanlar else 0}")