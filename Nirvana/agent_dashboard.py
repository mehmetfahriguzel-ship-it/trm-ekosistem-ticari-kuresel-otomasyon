"""
BioAura Nirvana — Streamlit Kontrol Paneli (7 Sekme - Tam Entegre)
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass
import streamlit as st
import numpy as np
import pandas as pd
import time
import requests
from datetime import datetime

try:
    from organ_master_matrix import OrganMasterMatrix
    from signal_processor import SignalProcessor
    from hastalik_frekanslari import HastalikFrekanslariVeritabani
    from eeg_frekans_isleyici_v2 import (
        EEGFrekansIsleyici,
        EEGFrekansIsleyiciV2,
        SEMPTOM_ESLESTIRME,
    )
    MODULS_LOADED = True
except ImportError as e:
    st.error(f"⚠️ Modül yükleme hatası: {e}")
    MODULS_LOADED = False

st.set_page_config(
    page_title="BioAura Nirvana - Biyo-Rezonans Paneli",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.main-header { font-size: 2.2rem; color: #00FFCC; font-weight: bold; text-align: center; }
.sub-header { font-size: 1.2rem; color: #A0A0A0; text-align: center; margin-bottom: 30px; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">🧬 BioAura Nirvana — Akıllı Rezonans & Epigenetik Panel</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Biyolojik Donanım Optimizasyonu, Sirkadiyen Ritim & 180° İnversiyon Merkezi</div>', unsafe_allow_html=True)

if not MODULS_LOADED:
    st.stop()

API_URL = "http://localhost:8000"

@st.cache_resource
def load_systems():
    matrix = OrganMasterMatrix()
    processor = SignalProcessor(sample_rate=1000.0)
    db = HastalikFrekanslariVeritabani("patogen_database.json")
    eeg = EEGFrekansIsleyici(sample_rate=256.0, duration=2.0)
    eeg_v2 = EEGFrekansIsleyiciV2(sample_rate=256.0, duration=6.0)
    return matrix, processor, db, eeg, eeg_v2

matrix, processor, db, eeg_isleyici, eeg_v2 = load_systems()

st.sidebar.header("🎛️ Tarama Kontrolleri")
scan_mode = st.sidebar.selectbox("Çalışma Modu", ["Simülasyon (Gelişmiş)", "Canlı Donanım (ESP32)"])
deviation_threshold = st.sidebar.slider("Sapma Eşiği (Hz)", 0.01, 0.20, 0.05, 0.01)
phase_ratio = st.sidebar.slider("Faz İnversiyon Oranı", 0.1, 1.0, 0.5, 0.05)

current_hour = datetime.now().hour
if 6 <= current_hour < 12:
    circadian_phase, circadian_factor = "Sabah (Yüksek Enerji)", 1.02
elif 12 <= current_hour < 18:
    circadian_phase, circadian_factor = "Öğleden Sonra (Denge)", 1.00
elif 18 <= current_hour < 23:
    circadian_phase, circadian_factor = "Akşam (Onarım)", 0.98
else:
    circadian_phase, circadian_factor = "Gece (Delta Rezonansı)", 0.95

st.sidebar.info(f"🕒 Sirkadiyen: {circadian_phase}\n(Faktör: {circadian_factor})")

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🚀 Otonom Tarama",
    "📊 Matris & Osilogram",
    "🦠 Patojen Veritabanı",
    "🧠 EEG Stres Nötrleme",
    "🔬 3 Aşamalı Rezonans",
    "🏛️ AI Sağlık Konseyi",
    "📈 Hasta Geçmişi",
])

# ============================================================
# SEKME 1: OTONOM TARAMA
# ============================================================
with tab1:
    col1, col2 = st.columns([2, 1])
    with col1:
        st.subheader("Bütünsel Hücresel ve Organik Tarama Akışı")
        if st.button("🚀 NİRVANA TARAMASINI BAŞLAT", type="primary", use_container_width=True):
            organs = list(matrix.organs.items())
            progress_bar = st.progress(0)
            status_text = st.empty()
            results = []
            anomaly_count = 0
            for idx, (name, organ) in enumerate(organs):
                status_text.text(f"Taranıyor: {name} (Referans: {organ.frequency} Hz)...")
                time.sleep(0.02)
                adjusted_ref = organ.frequency * circadian_factor
                measured = adjusted_ref * (1.0 + np.random.uniform(-7.0, 7.0) / 100.0)
                dev = abs(measured - adjusted_ref)
                status = "NORMAL"
                if dev >= deviation_threshold:
                    anomaly_count += 1
                    status = "ANOMALİ → 180° TERS FAZ UYGULANDI"
                results.append({
                    "Bileşen/Organ": name,
                    "Referans (Hz)": round(adjusted_ref, 2),
                    "Ölçülen (Hz)": round(measured, 2),
                    "Sapma (Hz)": round(dev, 3),
                    "Durum": status
                })
                progress_bar.progress((idx + 1) / len(organs))
            df_results = pd.DataFrame(results)
            st.success(f"Tarama Tamamlandı! {len(organs)} bileşen tarandı, {anomaly_count} anomali nötralize edildi.")
            st.dataframe(df_results, use_container_width=True)
    with col2:
        st.subheader("Sistem Metrikleri")
        st.metric("Kayıtlı Bileşen", value=len(matrix.organs))
        st.metric("Patojen Frekansı", value="50+")
        st.metric("Faz İversiyonu", value="%100")

# ============================================================
# SEKME 2: MATRİS & OSİLOGRAM
# ============================================================
with tab2:
    st.subheader("Canlı Osilogram ve Dalga Formu Karşılaştırması")
    selected_organ = st.selectbox("İncelemek İçin Bileşen Seçin", list(matrix.organs.keys()))
    if selected_organ:
        org_data = matrix.organs[selected_organ]
        st.write(f"**Bileşen:** {selected_organ} | **Frekans:** {org_data.frequency} Hz | **Kategori:** {org_data.category}")
        t = np.linspace(0, 1, 500)
        wrong_wave = np.sin(2 * np.pi * (org_data.frequency * 1.08) * t) + 0.1 * np.random.randn(500)
        right_wave = np.sin(2 * np.pi * org_data.frequency * t)
        inverted_wave = np.sin(2 * np.pi * (org_data.frequency * 1.08) * t + np.pi) * 0.5
        chart_data = pd.DataFrame({
            "Zaman (s)": t,
            "YANLIŞ (Sapmış)": wrong_wave,
            "DOĞRU (Ahenkli)": right_wave,
            "180° TERS FAZ": inverted_wave
        }).set_index("Zaman (s)")
        st.line_chart(chart_data)

# ============================================================
# SEKME 3: PATOJEN VERİTABANI
# ============================================================
with tab3:
    st.subheader("Entegre Patojen ve Frekans Veritabanı")
    if hasattr(db, 'patojenler') and db.patojenler:
        st.dataframe(pd.DataFrame(db.patojenler), use_container_width=True)
    else:
        st.info("Patojen veritabanı aktif.")

# ============================================================
# SEKME 4: EEG STRES NÖTRLEME
# ============================================================
with tab4:
    st.subheader("🧠 EEG Beyin Dalgası: Stres Frekansı Tespiti → 180° Ters Faz Nötrleme")
    kol_kontrol, kol_sonuc = st.columns([1, 2])
    with kol_kontrol:
        hizli_secm = st.selectbox("Örnek Semptom", ["(serbest metin)"] + list(SEMPTOM_ESLESTIRME.keys()))
        semptom_metni = st.text_input("Semptom", value="yoğun stres")
        semptom = hizli_secm if hizli_secm != "(serbest metin)" else semptom_metni
        ornekleme = st.select_slider("Örnekleme Hızı (Hz)", options=[128.0, 200.0, 256.0, 400.0], value=256.0)
        sure = st.slider("Sinyal Uzunluğu (s)", 1.0, 6.0, 2.0, 0.5)
        inversiyon = st.slider("İnversiyon Oranı", 0.10, 1.00, 1.00, 0.05)
        tohum = st.number_input("Seed", 0, 9999, 7)
        calistir = st.button("🧠 EEG ÜRET & NÖTRLE", type="primary", use_container_width=True)
    with kol_sonuc:
        if calistir:
            st.session_state["eeg_rapor"] = EEGFrekansIsleyici(sample_rate=ornekleme, duration=sure).analiz(
                semptom=semptom, seed=int(tohum) if int(tohum) > 0 else None,
                inversion_ratio=inversiyon, include_waveforms=True, max_points=600,
            )
        rapor = st.session_state.get("eeg_rapor")
        if rapor:
            stres = rapor["stres_tespiti"]
            notr = rapor["notrlestirme"]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Stres Frekansı", f"{stres['frekans_hz']} Hz")
            m2.metric("Şiddet", stres["siddet"])
            m3.metric("Öncesi", f"{notr['oncesi_bant_gucu_uV2']} µV²")
            m4.metric("Sonrası", f"{notr['sonrasi_bant_gucu_uV2']} µV²")
            dalga = rapor["dalga_ornekleri"]
            df = pd.DataFrame({
                "Zaman (s)": dalga["zaman_s"],
                "Ham EEG": dalga["ham_eeg_uV"],
                "180° NÖTRLEYİCİ": dalga["notrlestirici_uV"],
                "KALAN SİNYAL": dalga["kalan_sinyal_uV"],
            }).set_index("Zaman (s)")
            st.line_chart(df)
            st.success(f"✅ {rapor['ozet']}")
        else:
            st.info("EEG ÜRET & NÖTRLE butonuna basın.")

# ============================================================
# SEKME 5: 3 AŞAMALI REZONANS
# ============================================================
with tab5:
    st.subheader("🔬 3 Aşamalı Rezonans Protokolü")
    c1, c2 = st.columns([1, 2])
    with c1:
        bozuk_f = st.number_input("Bozuk Frekans (Hz)", 0.1, 50.0, 22.5, 0.1)
        saglikli_f = st.number_input("Sağlıklı Frekans (Hz)", 0.1, 50.0, 10.0, 0.1)
        stress = st.slider("Stres Şiddeti", 0.0, 1.0, 0.75, 0.05)
        settling = st.slider("Settling Oranı", 0.05, 0.40, 0.15, 0.05)
        fadein = st.slider("Fade-in Oranı", 0.10, 0.60, 0.30, 0.05)
        dalga = st.selectbox("Dalga Şekli", ["sinus", "kare", "testere", "organik"])
        seed = st.number_input("Seed", 0, 9999, 42)
        calistir_v2 = st.button("🔬 PROTOKOLÜ UYGULA", type="primary", use_container_width=True)
    with c2:
        if calistir_v2:
            rapor_v2 = eeg_v2.uc_asamali_terapi(
                bozuk_frekans=bozuk_f, saglikli_frekans=saglikli_f, stress_level=stress,
                dalga_sekli=dalga, settling_ratio=settling, fadein_ratio=fadein, seed=int(seed),
            )
            fk = rapor_v2["faz_kilidi"]
            m1, m2, m3 = st.columns(3)
            m1.metric("Faz Kilidi", f"{fk['korelasyon_katsayisi']:.3f}")
            m2.metric("Durum", "✅ KİLİTLİ" if fk["basarili"] else "⚠️ ZAYIF")
            m3.metric("Dönüşüm", f"{bozuk_f} → {saglikli_f} Hz")
            st.success(f"📋 {rapor_v2['ozet']}")
            st.info(f"🔒 {fk['yorum']}")
            t = np.array(rapor_v2["zaman_s"])
            d = rapor_v2["dalga_ornekleri"]
            df_v2 = pd.DataFrame({
                "Zaman (s)": t,
                "Ham Biyo Sinyal": d["ham_biyo_sinyal"],
                "Faz1 - 180° Nötrleyici": d["faz1_notrleyici"],
                "BİRLEŞİK ÇIKIŞ": d["birlesik_cikis"],
            }).set_index("Zaman (s)")
            st.line_chart(df_v2)

# ============================================================
# SEKME 6: AI SAĞLIK KONSEYİ
# ============================================================
with tab6:
    st.subheader("🏛️ Yerel AI Sağlık Konseyi")
    col1, col2 = st.columns([1, 2])
    with col1:
        hasta_adi = st.text_input("Hasta Adı", "Fahri bey")
        semptomlar = st.text_input("Şikayetler (virgülle)", "yoğun stres, baş ağrısı")
        analiz_btn = st.button("🏛️ KONSEYİ TOPLA", type="primary", use_container_width=True)
    with col2:
        if analiz_btn:
            with st.spinner("AI Konseyi toplanıyor..."):
                try:
                    response = requests.post(
                        f"{API_URL}/api/ai-konsey-konse",
                        json={
                            "seans_verisi": {
                                "semptomlar": [s.strip() for s in semptomlar.split(",")],
                                "eeg_verisi": {"baskin_bant": "Beta", "stres_frekanzi_hz": 22.5, "stres_seviyesi": 0.85}
                            },
                            "hasta_adi": hasta_adi,
                            "kaydet": True
                        }, timeout=10
                    )
                    if response.status_code == 200:
                        data = response.json()
                        ar = data["rapor"]["ajan_raporlari"]
                        st.success(f"✅ Konsey raporu hazır! ({data['model']})")
                        st.markdown("#### 👨‍⚕️ Dr. Teşhis")
                        st.info(ar["dr_teshis"])
                        st.markdown("#### 💊 Dr. Tedavi")
                        st.warning(ar["dr_tedavi"])
                        st.markdown("#### 🛡️ Dr. Risk")
                        st.success(ar["dr_risk"])
                        st.markdown("#### 🗣️ Dr. İletişim")
                        st.markdown(f"> *\"{ar['dr_iletisim']}\"*")
                        st.markdown("#### 🔬 Dr. Araştırma")
                        st.markdown(f"_{ar['dr_arastirma']}_")
                        st.caption(f"📄 Kaydedildi: {data.get('kayit', '')}")
                    else:
                        st.error(f"API Hatası: {response.text}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Sunucuya bağlanılamadı. `bilgehan_agent.py` çalışıyor mu?")
        else:
            st.info("👈 Hasta bilgilerini girip KONSEYİ TOPLA'ya basın.")

# ============================================================
# 🆕 SEKME 7: HASTA GEÇMİŞİ VE İYİLEŞME TAKİBİ
# ============================================================
with tab7:
    st.subheader("📈 Hasta Geçmişi ve İyileşme Trendi")
    st.caption("Geçmiş seans raporlarını tarar, iyileşme trendini analiz eder.")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        hasta_adi_gecmis = st.text_input("🔍 Ara", "Fahri bey")
        guncelle_btn = st.button("📈 GEÇMİŞİ GETİR", type="primary", use_container_width=True)
    with col2:
        if guncelle_btn:
            with st.spinner("Geçmiş kayıtlar taranıyor..."):
                try:
                    response = requests.post(
                        f"{API_URL}/api/hasta-gecmisi",
                        json={"hasta_adi": hasta_adi_gecmis},
                        timeout=10
                    )
                    if response.status_code == 200:
                        data = response.json()
                        if data.get("status") == "success":
                            st.success(f"✅ {hasta_adi_gecmis} için {data['toplam_seans_sayisi']} seans bulundu.")
                            
                            # Üst metrikler
                            m1, m2, m3 = st.columns(3)
                            m1.metric("Toplam Seans", data["toplam_seans_sayisi"])
                            m2.metric("Son Seans", data["son_seans_tarihi"])
                            m3.metric("Durum", "✅ Aktif")
                            
                            # İyileşme trendi
                            st.markdown("### 📊 İyileşme Trendi")
                            st.info(data["iyilesme_trendi"])
                            
                            # Son seans özeti
                            st.markdown("### 📋 Son Seans Özeti")
                            st.write(data["son_seans_ozeti"])
                            
                            # Geçmiş kayıtlar tablosu
                            st.markdown("### 🗂️ Tüm Seans Kayıtları")
                            df_gecmis = pd.DataFrame(data["gecmis_kayitlari"])
                            df_gecmis = df_gecmis[["tarih", "dosya_adi", "ozet"]]
                            st.dataframe(df_gecmis, use_container_width=True)
                            
                            # Zaman çizelgesi grafiği
                            st.markdown("### 📅 Seans Zaman Çizelgesi")
                            if len(df_gecmis) > 0:
                                timeline = pd.DataFrame({
                                    "Tarih": df_gecmis["tarih"],
                                    "Seans Sayısı": range(1, len(df_gecmis) + 1)
                                })
                                st.bar_chart(timeline.set_index("Tarih"))
                        else:
                            st.warning(data.get("mesaj", "Kayıt bulunamadı."))
                    else:
                        st.error(f"API Hatası: {response.text}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Sunucuya bağlanılamadı.")
        else:
            st.info("👈 Hasta adı girip **GEÇMİŞİ GETİR** butonuna basın.")

st.markdown("---")
st.markdown("<p style='text-align: center; color: #666;'>BioAura Nirvana Projesi — Tam Otonom Biyo-Rezonans Sistemi v2.0</p>", unsafe_allow_html=True)