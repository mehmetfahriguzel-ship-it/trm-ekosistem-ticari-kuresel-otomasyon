# -*- coding: utf-8 -*-
"""Esnafa giden WhatsApp tanıtım mesajının TEK kaynağı (metin kilidi).

Bu modül dışındaki hiçbir yer serbest metinle tanıtım göndermemeli;
api_server_2.py ve panel buradaki `esnaf_tanitim_metni()` (panel tanıtımı) veya
`saha_mesaji()` (Derya saha mesajı) çıktısını kullanır.
"""

import re

SABLON = (
    "Sayın {yetkili} Hanım veya bey\n"
    "{isletme} dükkanınızı Kuşadası'ndaki nokta hedef kitleye doğrudan "
    "ulaştırmak için TRM Ekosistemi olarak yanınızdayız.\n"
    "📍 Adresiniz: {adres}\n"
    "🎯 Nokta Atışı Tanıtım: İşletmenizin kalitesini ve hizmetlerini sosyal medya "
    "kanallarımızda doğrudan hedef kitlenize tanıtıyoruz.\n"
    "🔒 TRM Nirvana Güvenlik & Doğrulama Sistemi: Kasaya gelen müşteriden 4 haneli "
    "SMS/Anlık Onay Kodu istenir (Örn: TRM-3126). Kod esnaf paneline girildiğinde "
    "Ad-Soyad, T.C. ve GSM doğrulaması anlık yapılır. Suistimal ve kaçaklara karşı "
    "%100 güvenlidir.\n"
    "🎁 İlk 5 Müşteri Yönlendirmesi Sıfır Komisyon! Sistemi canlı görmeniz için ilk "
    "5 yönlendirmede 1 TL bile talep etmiyoruz.\n"
    "Uygun olduğunuzda dükkanınıza bir çayınızı içmeye gelelim mi?\n"
    "Bu mesajları almak istemiyorsanız yanıt olarak 'DUR' yazmanız yeterli: "
    "numaranız kalıcı olarak listemizden çıkar ve bir daha yazmayız."
)

ZORUNLU_ALANLAR = ("isletme", "adres")
SESSIZ_YETKILI = "Yetkili"

# Onaylı SAHA metni (Derya). Bu kalıbın dışına çıkılmaz; `{kod}` işletmenin
# kasasındaki gerçek onay kodudur, bu yüzden kod boşsa metin hiç üretilmez:
# "kodsuz mesaj" demek, alıcıya var olmayan bir kod göstermek demektir.
SAHA_SABLON = (
    "Merhabalar {isletme}, iyi günler dilerim! 👋\n\n"
    "Ben Derya. Kuşadası'ndaki potansiyel müşteri kitlesini doğrudan "
    "işletmenize yönlendiren TRM Akıllı Refah sisteminden yazıyorum.\n\n"
    "Sistemdeki kaydınız tamamlandı ve size özel Akıllı Onay Kodunuz "
    "oluşturuldu: *{kod}*\n"
    "Üstelik ilk 5 müşteride sizden %0 komisyon alıyoruz, sistemi tamamen "
    "ücretsiz test edebilirsiniz.\n\n"
    "Merak ettiğiniz bir detay olursa her zaman buradan yazabilirsiniz, "
    "bol kazançlar dilerim! 😊"
)
SAHA_ZORUNLU = ("isletme", "kod")


class SablonHatasi(ValueError):
    def __init__(self, eksikler):
        super().__init__("Tanıtım şablonu alanları eksik: " + ", ".join(eksikler))
        self.eksikler = list(eksikler)


def _alanlastir(deger, azami_uzunluk):
    if deger is None:
        return ""
    return re.sub(r"\s+", " ", str(deger)).strip()[:azami_uzunluk].strip()


def esnaf_tanitim_metni(isletme, adres, yetkili=None):
    """Kilitli metni üretir. İşletme adı veya adres boşsa SablonHatasi fırlatır."""
    alanlar = {
        "isletme": _alanlastir(isletme, 80),
        "adres": _alanlastir(adres, 160),
        "yetkili": _alanlastir(yetkili, 60) or SESSIZ_YETKILI,
    }
    eksik = [ad for ad in ZORUNLU_ALANLAR if not alanlar[ad]]
    if eksik:
        raise SablonHatasi(eksik)

    metin = SABLON.format(**alanlar)
    if re.search(r"\[[^\]\n]{0,40}\]", metin):
        raise SablonHatasi(["yer tutucu denetimi"])
    return metin


def saha_mesaji(isletme, kod):
    """Onaylı saha metnini üretir. İşletme adı VEYA onay kodu boşsa
    SablonHatasi fırlatır: kodu olmayan esnafa 'kodsuz' mesaj gitmez."""
    alanlar = {
        "isletme": _alanlastir(isletme, 80),
        "kod": _alanlastir(kod, 40),
    }
    eksik = [ad for ad in SAHA_ZORUNLU if not alanlar[ad]]
    if eksik:
        raise SablonHatasi(eksik)
    metin = SAHA_SABLON.format(**alanlar)
    if re.search(r"\[[^\]\n]{0,40}\]", metin) or "{" in metin or "}" in metin:
        raise SablonHatasi(["yer tutucu denetimi"])
    return metin
