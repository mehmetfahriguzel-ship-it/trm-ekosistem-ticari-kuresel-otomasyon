import threading
from urllib.error import URLError
from urllib.request import urlopen
from pathlib import Path

import streamlit as st
from werkzeug.serving import make_server

from kontrol_merkezi import create_app
from trm_agents.CoreNexus import CoreNexus
from trm_agents.account_manager_agent import AccountManagerAgent
from trm_agents.camouflage_agent import CamouflageAgent

try:
    from ilk_uc_saniye_motoru import kanca_ekle
except ImportError:
    kanca_ekle = None

try:
    from muzakere_ajani import tedarikci_analiz_et
except ImportError:
    tedarikci_analiz_et = None

try:
    from sesli_muzakere_ajani import SesliMuzakereAjani
except ImportError:
    SesliMuzakereAjani = None

try:
    from quantum_trend_sentinel import QuantumTrendSentinel, kuyruğa_ekle
except ImportError:
    QuantumTrendSentinel = None
    kuyruğa_ekle = None

try:
    from dream_to_storefront_pipeline import DreamToStorefrontPipeline
except ImportError:
    DreamToStorefrontPipeline = None

try:
    from nor_davranis_gozcusu import NorDavranisGozcusu
except ImportError:
    NorDavranisGozcusu = None

try:
    from coklu_kanal_dagitim_ajani import KANALLAR, CokluKanalDagitimAjani
except ImportError:
    KANALLAR = ()
    CokluKanalDagitimAjani = None

try:
    from oto_onarim_ajani import OtoOnarimAjani
except ImportError:
    OtoOnarimAjani = None

try:
    from kar_optimizatoru import KarOptimizatoru
except ImportError:
    KarOptimizatoru = None

try:
    from geo_spatial_niche_profiler import GeoSpatialNicheProfiler
except ImportError:
    GeoSpatialNicheProfiler = None

try:
    from gelecek_dalga_kehaneti import GelecekDalgaKehaneti
except ImportError:
    GelecekDalgaKehaneti = None

try:
    from otonom_ajanlar_mahkemesi import OtonomAjanlarMahkemesi
except ImportError:
    OtonomAjanlarMahkemesi = None

try:
    from holografik_gorsellestirici import HolografikGorsellestirici
except ImportError:
    HolografikGorsellestirici = None

try:
    from rakip_fiyat_casusu import RakipFiyatCasusu
except ImportError:
    RakipFiyatCasusu = None

try:
    from trm_master_kernel import MasterOrchestrator as TRMMasterKernel
except ImportError:
    TRMMasterKernel = None

try:
    from canli_web_istihbarat import CanliWebIstihbaratCeviricisi
except ImportError:
    CanliWebIstihbaratCeviricisi = None

try:
    from oz_evrilen_kod_ajani import OzEvrilenKodAjani
except ImportError:
    OzEvrilenKodAjani = None


BACKEND_URL = "http://127.0.0.1:5000"


class FactoryRuntime:
    def __init__(self):
        self.nexus = CoreNexus(domain="trm-operations.net")
        self.account_agent = AccountManagerAgent()
        self.camouflage_agent = CamouflageAgent()
        self.nexus.connect_agent("AccountManager", self.account_agent)
        self.nexus.connect_agent("CamouflageAgent", self.camouflage_agent)
        self._lock = threading.Lock()
        self._running = False
        self._last_result = None

    @property
    def running(self):
        with self._lock:
            return self._running

    @property
    def agent_count(self):
        return len(self.nexus.agents)

    def start(self):
        with self._lock:
            if self._running:
                return {"status": "already_running"}
            self._running = True

        self.nexus.reset_stop_request()
        try:
            session_id = self.camouflage_agent.mask_identity()
            results = self.nexus.run_system_sync(context={"session_id": session_id})
            result = {"session_id": session_id, "agents": results}
            with self._lock:
                self._last_result = result
            return {"status": "completed", **result}
        finally:
            with self._lock:
                self._running = False

    def stop(self):
        if not self.running:
            return {"status": "idle"}
        self.nexus.request_stop()
        return {"status": "stop_requested"}


def _publish_live_metrics(socketio, runtime):
    from kontrol_merkezi import _metrics_payload

    while True:
        try:
            metrics = _metrics_payload()
            metrics.update({
                "active_agents": runtime.agent_count if runtime.running else 0,
                "total_agents": runtime.agent_count,
            })
            socketio.emit("metrics_update", {
                "metrics": metrics,
                "multilang": {"tr_count": 92, "en_count": 23, "de_count": 12},
            })
        except Exception:
            pass
        socketio.sleep(2)


@st.cache_resource
def start_backend():
    runtime = FactoryRuntime()
    app = create_app(get_controller=lambda: runtime)
    try:
        server = make_server("127.0.0.1", 5000, app, threaded=True)
    except OSError:
        try:
            with urlopen(f"{BACKEND_URL}/health", timeout=1) as response:
                if response.status != 200:
                    raise RuntimeError("Mevcut kontrol API'si sağlıklı yanıt vermedi")
        except (OSError, URLError) as exc:
            raise RuntimeError("Kontrol API'si başlatılamadı veya mevcut API erişilemiyor") from exc
        return None, None

    server_thread = threading.Thread(
        target=server.serve_forever,
        name="sosyal-imece-control-api",
        daemon=True,
    )
    server_thread.start()

    socketio = app.extensions.get("control_socketio")
    if socketio is not None:
        socketio.start_background_task(_publish_live_metrics, socketio, runtime)
    return runtime, server


st.set_page_config(page_title="Sosyal İmece Kontrol Merkezi", layout="wide")
st.title("Sosyal İmece Kontrol Merkezi")

try:
    runtime, _server = start_backend()
except OSError as exc:
    st.error(f"Kontrol API'si 127.0.0.1:5000 adresinde başlatılamadı: {exc}")
    st.stop()
except Exception as exc:
    st.error(f"Kontrol merkezi başlatılamadı: {exc}")
    st.stop()

with st.sidebar:
    st.subheader("TRM modülleri")
    selected_page = st.selectbox(
        "Modül seçin",
        [
            "Sistem durumu",
            "Kontrol paneli",
            "İlk 3 saniye kancası",
            "Tedarikçi müzakere hazırlığı",
            "Sesli müzakere taslağı",
            "Quantum trend sentinel",
            "Düş Fabrikası",
            "Kitle etkileşim gözcüsü",
            "Çoklu kanal yayın taslakları",
            "Sistem dayanıklılık kontrolü",
            "Kârlılık optimizatörü",
            "Coğrafi niche gözcüsü",
            "Holografik konsept görselleştirici",
            "Rakip fiyat karşılaştırması",
            "Master kernel (15 modül)",
            "Canlı web istihbaratı",
            "Kod ve prompt inceleme",
            "Gelecek dalga senaryoları",
            "Ajanlar mahkemesi",
        ],
        key="module_nav",
    )

if selected_page == "Sistem durumu":
    st.subheader("Sistem özeti")
    try:
        with urlopen(f"{BACKEND_URL}/health", timeout=2) as response:
            backend_status = response.status == 200
    except (OSError, URLError):
        backend_status = False

    status_col, hook_col, negotiation_col = st.columns(3)
    status_col.metric("Kontrol API", "Bağlı" if backend_status else "Erişilemiyor")
    hook_col.metric("Kanca motoru", "Hazır" if kanca_ekle else "Eksik")
    negotiation_col.metric("Müzakere modülü", "Hazır" if tedarikci_analiz_et else "Eksik")
    st.caption("Alarm izleme ve keep-awake servisleri bu Streamlit giriş noktasından başlatılmıyor.")

elif selected_page == "Kontrol paneli":
    panel_path = Path(__file__).resolve().parent / "SOSYAL_İMECE_KURESEL_EKOSİSTEM_KONTROL_PANELI.html"
    if not panel_path.is_file():
        st.error(f"Kontrol paneli dosyası bulunamadı: {panel_path}")
    else:
        st.iframe(f"{BACKEND_URL}/panel", height=1200, tab_index=0)

elif selected_page == "İlk 3 saniye kancası":
    st.subheader("İlk 3 saniye kanca üreticisi")
    if kanca_ekle is None:
        st.error("Kanca modülü yüklenemedi.")
    else:
        with st.form("hook_form"):
            product_name = st.text_input("Ürün adı veya açıklaması", "Trend Akıllı Masaj Aleti")
            audience = st.selectbox(
                "Hedef kitle",
                ["Global / İngilizce", "Türkiye / Türkçe", "Genç Kuşak (Gen-Z)"],
                key="hook_audience",
            )
            create_hook = st.form_submit_button("Kanca üret", icon=":material/movie:")

        if create_hook:
            try:
                hook = kanca_ekle(product_name, audience)
                st.success("Kanca oluşturuldu.")
                st.code(hook, language="text")
            except ValueError as exc:
                st.error(str(exc))

elif selected_page == "Tedarikçi müzakere hazırlığı":
    st.subheader("Tedarikçi müzakere hazırlığı")
    st.caption("Rapor görüşme hazırlığı sunar; yetkili hakkında kişilik profili iddiasında bulunmaz.")
    if tedarikci_analiz_et is None:
        st.error("Müzakere modülü yüklenemedi.")
    else:
        with st.form("negotiation_form"):
            company_name = st.text_input("Firma adı", "Global Tedarik A.Ş.")
            contact_name = st.text_input("Yetkili adı ve unvanı", "Ahmet Bey (Satış Müdürü)")
            create_report = st.form_submit_button("Görüşme hazırlığı oluştur", icon=":material/handshake:")

        if create_report:
            try:
                report = tedarikci_analiz_et(company_name, contact_name)
                st.success("Görüşme hazırlığı oluşturuldu.")
                st.write(f"**Firma:** {report['firma_adi']}  ·  **Yetkili:** {report['yetkili_adi']}")
                st.metric("Profil verisi", report["profil_tipi"])
                st.info(report["tavsiye"])
                st.code(report["ilk_cumle_taslagi"], language="text")
            except ValueError as exc:
                st.error(str(exc))

elif selected_page == "Quantum trend sentinel":
    st.subheader("Quantum Price & Trend Sentinel")
    st.caption("Bu sürüm yerel örnek sinyalleri kullanır; canlı TikTok, Pinterest veya Instagram taraması yapmaz.")
    if QuantumTrendSentinel is None or kuyruğa_ekle is None:
        st.error("Quantum trend sentinel modülü yüklenemedi.")
    else:
        with st.form("quantum_trend_form"):
            target_market = st.text_input("Hedef pazar", "Global (US/EU)")
            scan = st.form_submit_button("Örnek trend sinyalini tara", icon=":material/troubleshoot:")

        if scan:
            try:
                st.session_state["quantum_trend_result"] = QuantumTrendSentinel(
                    hedef_pazar=target_market
                ).sosyal_dalga_tara()
            except ValueError as exc:
                st.error(str(exc))

        trend = st.session_state.get("quantum_trend_result")
        if trend:
            st.warning("Demo sinyali: ivme skoru ve tahmini süre gerçek sosyal platform verisi değildir.")
            st.write(f"**Ürün:** {trend['urun_adi']}  ·  **Kategori:** {trend['kategori']}")
            score_col, timing_col = st.columns(2)
            score_col.metric("Örnek ivme skoru", f"%{trend['sosyal_ivme_skoru']}")
            timing_col.metric("Örnek tahmin", trend["tahmini_patlama_suresi"])
            st.caption(f"Kaynak: {trend['sinyal_kaynagi']}  ·  Durum: {trend['durum']}")

            if kanca_ekle is not None:
                if st.button("Bu ürün için kanca üret", key="quantum_generate_hook", icon=":material/movie:"):
                    try:
                        st.code(kanca_ekle(trend["urun_adi"], trend["hedef_pazar"]), language="text")
                    except ValueError as exc:
                        st.error(str(exc))

            if st.button("İnceleme kuyruğuna ekle", key="quantum_enqueue", icon=":material/add_task:"):
                try:
                    task = kuyruğa_ekle(trend)
                    st.success(f"İnceleme görevi kuyruğa eklendi: {task['post_id']}")
                except (OSError, ValueError) as exc:
                    st.error(f"Kuyruk kaydı oluşturulamadı: {exc}")

elif selected_page == "Sesli müzakere taslağı":
    st.subheader("Sesli müzakere taslağı")
    st.caption("Konuşmaya uygun metin üretir. Ses klonlama veya karşı tarafın sesinden psikolojik çıkarım yapılmaz.")
    if SesliMuzakereAjani is None:
        st.error("Sesli müzakere modülü yüklenemedi.")
    else:
        with st.form("voice_negotiation_form"):
            company_name = st.text_input("Firma adı", "Global Tedarik A.Ş.")
            contact_name = st.text_input("Yetkili adı", "Mehmet Bey")
            include_discount = st.checkbox("Görüşme için iskonto hedefi ekle")
            target_discount = st.number_input(
                "Hedef iskonto (%)",
                min_value=0.0,
                max_value=100.0,
                value=0.0,
                step=0.5,
                disabled=not include_discount,
            )
            create_voice_brief = st.form_submit_button(
                "Konuşma taslağı oluştur",
                icon=":material/record_voice_over:",
            )

        if create_voice_brief:
            try:
                agent = SesliMuzakereAjani(
                    company_name,
                    contact_name,
                    hedef_iskonto=target_discount if include_discount else None,
                )
                report = agent.muzakere_taslagi_olustur()
                st.success("Konuşma taslağı hazır.")
                st.info(report["ses_sentez_durumu"])
                st.write(f"**Firma:** {report['firma']}  ·  **Yetkili:** {report['yetkili']}")
                st.caption(report["ses_tonu_kriteri"])
                st.code(report["ornek_sesli_cumle"], language="text")
                if "hedef_iskonto_notu" in report:
                    st.warning(report["hedef_iskonto_notu"])
                st.write(report["gorusme_hazirligi"])
            except ValueError as exc:
                st.error(str(exc))

elif selected_page == "Düş Fabrikası":
    st.subheader("Autonomous Dream-to-Storefront Pipeline")
    st.caption("Bu modül örnek fikir üretir; canlı tüketici taraması veya mağazada otomatik yayın yapmaz.")
    if DreamToStorefrontPipeline is None:
        st.error("Düş Fabrikası modülü yüklenemedi.")
    else:
        with st.form("dream_factory_form"):
            target_market = st.text_input("Hedef pazar", "Global")
            generate_idea = st.form_submit_button("Örnek ürün konsepti üret", icon=":material/lightbulb:")

        if generate_idea:
            try:
                pipeline = DreamToStorefrontPipeline(hedef_pazar=target_market)
                st.session_state["dream_factory_idea"] = pipeline.pazar_boslugu_ve_fikir_uret()
            except ValueError as exc:
                st.error(str(exc))

        idea = st.session_state.get("dream_factory_idea")
        if idea:
            pipeline = DreamToStorefrontPipeline(hedef_pazar=idea["hedef_pazar"])
            package = pipeline.lansman_paketi_uret(idea)
            st.warning("Simülasyon verisi: talep skoru ve pazar açığı gerçek araştırma sonucu değildir.")
            st.write(f"**Konsept:** {idea['konsept_adi']}  ·  **Kategori:** {idea['kategori']}")
            st.write(f"**Çözülen problem taslağı:** {idea['cozulen_problem']}")
            if idea.get("tahmini_talep_skoru") is not None:
                st.metric("Simüle talep skoru", f"{idea['tahmini_talep_skoru']} / 100")
            st.caption(f"Kaynak: {idea['veri_kaynagi']}  ·  {idea['durum']}")

            with st.expander("Taslak mağaza/lansman paketi"):
                st.write(f"**Ürün açıklaması:** {package['urun_aciklamasi_taslagi']}")
                st.caption(package["durum"])

            if kanca_ekle is not None:
                if st.button("Konsept için tanıtım kancası üret", key="dream_generate_hook", icon=":material/movie:"):
                    try:
                        st.code(kanca_ekle(idea["konsept_adi"], idea["hedef_pazar"]), language="text")
                    except ValueError as exc:
                        st.error(str(exc))

            if st.button("Taslağı inceleme kuyruğuna ekle", key="dream_enqueue", icon=":material/add_task:"):
                try:
                    task = pipeline.inceleme_kuyruguna_ekle(package)
                    st.success(f"İnceleme görevi kuyruğa eklendi: {task['post_id']}")
                except (OSError, ValueError) as exc:
                    st.error(f"Kuyruk kaydı oluşturulamadı: {exc}")

elif selected_page == "Kitle etkileşim gözcüsü":
    st.subheader("Neuro-Behavioral Audience Sentinel")
    st.caption("Toplu içerik etkileşim sinyallerini özetler; kişilerin ruh hâlini veya kişiliğini analiz etmez.")
    if NorDavranisGozcusu is None:
        st.error("Kitle gözcüsü modülü yüklenemedi.")
    else:
        with st.form("audience_sentinel_form"):
            platform = st.selectbox(
                "Platform",
                ["TikTok", "Instagram Reels", "YouTube Shorts"],
                key="audience_platform",
            )
            analyze = st.form_submit_button("Örnek toplu sinyalleri göster", icon=":material/monitoring:")

        if analyze:
            report = NorDavranisGozcusu(platform=platform).kitle_ruh_hali_analiz_et()
            st.session_state["audience_sentinel_report"] = report

        report = st.session_state.get("audience_sentinel_report")
        if report:
            st.warning("Gösterilen oranlar simülasyondur; canlı platform verisinden hesaplanmamıştır.")
            signal = report["gozlemlenen_icerik_sinyali"]
            st.write(f"**Platform:** {report['platform']}  ·  **İçerik biçimi:** {signal['icerik_turu']}")
            completion_col, save_col, share_col = st.columns(3)
            completion_col.metric("Örnek tamamlama oranı", f"%{signal['tamamlama_orani']}")
            save_col.metric("Örnek kaydetme oranı", f"%{signal['kaydetme_orani']}")
            share_col.metric("Örnek paylaşım oranı", f"%{signal['paylasim_orani']}")
            st.info(report["tavsiye_edilen_aksiyon"])
            st.caption(f"Kaynak: {report['veri_kaynagi']}  ·  Bireysel profil çıkarımı: {report['bireysel_profil_cikarimi']}")

elif selected_page == "Çoklu kanal yayın taslakları":
    st.subheader("Autonomous Multi-Channel Broadcaster")
    st.caption("Bu ekran içerik taslağı hazırlar; sosyal ağlara veya bloglara otomatik gönderim yapmaz.")
    if CokluKanalDagitimAjani is None:
        st.error("Çoklu kanal dağıtım modülü yüklenemedi.")
    else:
        with st.form("multichannel_draft_form"):
            product_name = st.text_input("Ürün adı", "Trend Akıllı Ürün")
            product_description = st.text_area("Doğrulanmış ürün açıklaması", "")
            product_link = st.text_input("Ürün bağlantısı (isteğe bağlı)", "")
            selected_channels = st.multiselect(
                "Taslak hazırlanacak kanallar",
                options=list(KANALLAR),
                default=list(KANALLAR),
                key="multichannel_selected",
            )
            prepare_drafts = st.form_submit_button("Kanal taslaklarını hazırla", icon=":material/playlist_add:")

        if prepare_drafts:
            try:
                agent = CokluKanalDagitimAjani(
                    product_name,
                    urun_aciklamasi=product_description,
                    urun_link=product_link,
                )
                st.session_state["multichannel_drafts"] = agent.otonom_yayina_basla(selected_channels)
            except ValueError as exc:
                st.error(str(exc))

        drafts = st.session_state.get("multichannel_drafts")
        if drafts:
            st.warning("Taslaklar hazır; hiçbir kanala gönderilmedi.")
            for index, item in enumerate(drafts):
                with st.expander(item["kanal"], expanded=index == 0):
                    st.caption(item["durum"])
                    st.write(f"**Başlık:** {item['icerik']['baslik']}")
                    st.write(f"**Kanca:** {item['icerik']['kanca']}")
                    st.write(item["icerik"]["metin"])
                    if item["icerik"]["urun_linki"]:
                        st.write(item["icerik"]["urun_linki"])

            if st.button("Taslakları inceleme kuyruğuna ekle", key="multichannel_enqueue", icon=":material/add_task:"):
                try:
                    agent = CokluKanalDagitimAjani(drafts[0]["icerik"]["baslik"])
                    tasks = agent.inceleme_kuyruguna_ekle(drafts)
                    st.success(f"{len(tasks)} taslak inceleme kuyruğuna eklendi; yayın yapılmadı.")
                except (OSError, ValueError) as exc:
                    st.error(f"Taslaklar kuyruğa eklenemedi: {exc}")

elif selected_page == "Sistem dayanıklılık kontrolü":
    st.subheader("Self-Healing Chaos & Resilience Sentinel")
    st.caption("Salt-okunur sağlık taraması. Süreç sonlandırma, dosya değiştirme veya servis yeniden başlatma yapmaz.")
    if OtoOnarimAjani is None:
        st.error("Oto-onarım modülü yüklenemedi.")
    elif st.button("Sistem sağlığını tara", key="run_resilience_scan", icon=":material/health_and_safety:"):
        report = OtoOnarimAjani().sistem_sagligini_tara_ve_onar()
        st.session_state["resilience_report"] = report

    report = st.session_state.get("resilience_report")
    if report:
        status_label = {
            "healthy": "Sağlıklı",
            "needs_setup": "Kurulum bekliyor",
            "degraded": "İnceleme gerekli",
        }.get(report["durum"], report["durum"])
        st.metric("Genel durum", status_label)
        st.table([
            {"Bileşen": item["component"], "Sonuç": item["status"], "Açıklama": item["detail"]}
            for item in report["kontroller"]
        ])
        st.info(report["tavsiye_edilen_aksiyon"])
        st.caption(report["onarim"]["aciklama"])

elif selected_page == "Kârlılık optimizatörü":
    st.subheader("Dynamic Conversion & Profit Yield Maximizer")
    st.caption("Hesaplama yalnızca girdiğiniz dönem verilerini kullanır; fiyatı veya kampanyayı otomatik değiştirmez.")
    if KarOptimizatoru is None:
        st.error("Kârlılık optimizatörü modülü yüklenemedi.")
    else:
        with st.form("profit_optimizer_form"):
            product_name = st.text_input("Ürün adı", "Örnek ürün")
            price_col, cost_col = st.columns(2)
            with price_col:
                sale_price = st.number_input("Satış fiyatı (TL)", min_value=0.0, value=100.0, step=1.0)
                visitors = st.number_input("Ürün sayfası ziyaretleri", min_value=0, value=100, step=1)
                ad_spend = st.number_input("Dönem reklam gideri (TL)", min_value=0.0, value=100.0, step=10.0)
            with cost_col:
                unit_cost = st.number_input("Birim maliyet (TL)", min_value=0.0, value=40.0, step=1.0)
                orders = st.number_input("Sipariş sayısı", min_value=0, value=10, step=1)
                target_margin = st.number_input("Hedef net marj (%)", min_value=0.0, max_value=99.0, value=50.0, step=1.0)
            analyze_profit = st.form_submit_button("Kârlılığı hesapla", icon=":material/monitoring:")

        if analyze_profit:
            try:
                st.session_state["profit_optimizer_report"] = KarOptimizatoru().karlilik_ve_donusum_analizi(
                    urun=product_name,
                    satis_fiyati=sale_price,
                    birim_maliyet=unit_cost,
                    ziyaret_sayisi=visitors,
                    siparis_sayisi=orders,
                    reklam_gideri=ad_spend,
                    hedef_marj=target_margin,
                )
            except ValueError as exc:
                st.error(str(exc))

        report = st.session_state.get("profit_optimizer_report")
        if report:
            conversion_value = "Veri yok" if report["donusum_orani"] is None else f"%{report['donusum_orani']:.2f}"
            margin_value = "Veri yok" if report["reklam_dahil_net_marj"] is None else f"%{report['reklam_dahil_net_marj']:.2f}"
            target_price_value = "Veri yok" if report["hedef_fiyat_onerisi"] is None else f"{report['hedef_fiyat_onerisi']:.2f} TL"
            conversion_col, profit_col, margin_col, target_col = st.columns(4)
            conversion_col.metric("Dönüşüm oranı", conversion_value)
            profit_col.metric("Net kâr", f"{report['net_kar']:.2f} TL")
            margin_col.metric("Reklam dahil net marj", margin_value)
            target_col.metric("Varsayımsal hedef fiyat", target_price_value)
            st.info(report["onerilen_aksiyon"])
            st.warning(report["fiyat_onerisi_varsayimi"])

elif selected_page == "Coğrafi niche gözcüsü":
    st.subheader("Geo-Spatial Trend & Localization Sentinel")
    st.caption("Örnek bölgesel içerik önerileri; canlı koordinat, hava durumu veya turizm akışı değildir.")
    if GeoSpatialNicheProfiler is None:
        st.error("Coğrafi niche modülü yüklenemedi.")
    else:
        with st.form("geo_niche_form"):
            target_region = st.selectbox(
                "Hedef bölge",
                ["Kuşadası / Akdeniz Havzası", "Ankara / İç Anadolu"],
                key="geo_target_region",
            )
            scan_region = st.form_submit_button("Örnek bölgesel fırsatları tara", icon=":material/travel_explore:")

        if scan_region:
            try:
                st.session_state["geo_niche_report"] = GeoSpatialNicheProfiler(
                    hedef_bolge=target_region
                ).bolgesel_niche_tara()
            except ValueError as exc:
                st.error(str(exc))

        report = st.session_state.get("geo_niche_report")
        if report:
            st.warning("Simülasyon verisi: canlı konum, hava veya bölgesel talep ölçümü yapılmadı.")
            st.write(f"**Bölge:** {report['bolge']}")
            st.write(f"**Örnek faktör:** {report['anlik_faktor']}")
            st.write(f"**Niş önerisi:** {report['tespit_edilen_niche']}")
            st.info(report["tavsiye_edilen_aksiyon"])
            st.caption(f"Kaynak: {report['veri_kaynagi']}  ·  {report['aksiyon_durumu']}")

            if kanca_ekle is not None:
                if st.button("Niş önerisi için içerik kancası üret", key="geo_generate_hook", icon=":material/movie:"):
                    try:
                        st.code(kanca_ekle(report["tespit_edilen_niche"], report["bolge"]), language="text")
                    except ValueError as exc:
                        st.error(str(exc))

            if st.button("Öneriyi inceleme kuyruğuna ekle", key="geo_enqueue", icon=":material/add_task:"):
                try:
                    profiler = GeoSpatialNicheProfiler(hedef_bolge=report["hedef_bolge"])
                    task = profiler.inceleme_kuyruguna_ekle(report)
                    st.success(f"Bölgesel öneri inceleme kuyruğuna eklendi: {task['post_id']}")
                except (OSError, ValueError) as exc:
                    st.error(f"Öneri kuyruğa eklenemedi: {exc}")

elif selected_page == "Gelecek dalga senaryoları":
    st.subheader("Predictive Consumer Sentiment & Viral Wave Prophet")
    st.caption("Simüle trend senaryoları gösterir; canlı duygu analizi veya doğrulanmış viral tahmin değildir.")
    if GelecekDalgaKehaneti is None:
        st.error("Gelecek dalga modülü yüklenemedi.")
    else:
        with st.form("future_wave_form"):
            horizon = st.selectbox(
                "Senaryo ufku",
                ["Gelecek 7 Gün", "Gelecek 14 Gün", "Gelecek 30 Gün"],
                index=1,
                key="future_wave_horizon",
            )
            forecast = st.form_submit_button("Örnek trend senaryosu üret", icon=":material/auto_awesome:")

        if forecast:
            try:
                st.session_state["future_wave_report"] = GelecekDalgaKehaneti(
                    analiz_ufku=horizon
                ).viral_dalga_tahmin_et()
            except ValueError as exc:
                st.error(str(exc))

        report = st.session_state.get("future_wave_report")
        if report:
            st.warning(report["tahmin_notu"])
            st.write(f"**Kategori:** {report['kategori']}")
            st.write(f"**Trend senaryosu:** {report['trend_adi']}")
            st.write(f"**Olası sinyal:** {report['olasi_sinyal']}")
            st.caption(f"Ufuk: {report['analiz_ufku']}  ·  Senaryo zirvesi: {report['beklenen_zirve']}")
            st.info(report["stratejik_tavsiye"])
            st.caption(f"Kaynak: {report['veri_kaynagi']}  ·  Güven skoru: hesaplanmadı")

            if kanca_ekle is not None:
                if st.button("Trend senaryosu için kanca üret", key="future_wave_hook", icon=":material/movie:"):
                    try:
                        st.code(kanca_ekle(report["trend_adi"], report["kategori"]), language="text")
                    except ValueError as exc:
                        st.error(str(exc))

            if st.button("Senaryoyu inceleme kuyruğuna ekle", key="future_wave_enqueue", icon=":material/add_task:"):
                try:
                    forecaster = GelecekDalgaKehaneti(analiz_ufku=report["analiz_ufku"])
                    task = forecaster.inceleme_kuyruguna_ekle(report)
                    st.success(f"Senaryo inceleme kuyruğuna eklendi: {task['post_id']}")
                except (OSError, ValueError) as exc:
                    st.error(f"Senaryo kuyruğa eklenemedi: {exc}")

elif selected_page == "Ajanlar mahkemesi":
    st.subheader("Autonomous Multi-Agent Debate & Review")
    st.caption("Bu ekran otomatik ajan oylaması değildir; girilen argümanları düzenler ve nihai kararı insana bırakır.")
    if OtonomAjanlarMahkemesi is None:
        st.error("Ajanlar mahkemesi modülü yüklenemedi.")
    else:
        with st.form("agent_court_form"):
            decision_topic = st.text_input("Karar konusu", "Yeni ürün lansman incelemesi")
            defense_text = st.text_area("Savunma / öneri", "", help="Her iddiayı dayanak veya kaynakla destekleyin.")
            objections_text = st.text_area("İtirazlar (satır başına bir madde)", "")
            evidence_text = st.text_area("Kanıtlar (satır başına bir kaynak/bulgu)", "")
            risks_text = st.text_area("Çözümlenmemiş riskler (satır başına bir madde)", "")
            prepare_review = st.form_submit_button("Karar inceleme taslağı oluştur", icon=":material/gavel:")

        if prepare_review:
            try:
                court = OtonomAjanlarMahkemesi(decision_topic)
                st.session_state["agent_court_report"] = court.ajanlar_arasi_munazara_ve_karar(
                    savunma=defense_text,
                    itirazlar=objections_text.splitlines(),
                    kanitlar=evidence_text.splitlines(),
                    riskler=risks_text.splitlines(),
                )
            except ValueError as exc:
                st.error(str(exc))

        report = st.session_state.get("agent_court_report")
        if report:
            st.warning(report["not"])
            st.metric("İnceleme durumu", report["durum"].replace("_", " ").title())
            st.write(f"**Karar konusu:** {report['karar_konusu']}")
            st.write(f"**Savunma:** {report['ajan_gorusu'] or 'Sunulmadı'}")
            st.write(f"**İtiraz sayısı:** {len(report['itirazlar'])}  ·  **Kanıt sayısı:** {len(report['kanıtlar'])}  ·  **Risk sayısı:** {len(report['riskler'])}")
            st.info(report["nihai_karar"])
            st.caption("Güven puanı hesaplanmadı · Otomatik onay yok")

            if st.button("Raporu insan inceleme kuyruğuna ekle", key="agent_court_enqueue", icon=":material/add_task:"):
                try:
                    court = OtonomAjanlarMahkemesi(report["karar_konusu"])
                    task = court.inceleme_kuyruguna_ekle(report)
                    st.success(f"İnceleme taslağı kuyruğa eklendi: {task['post_id']}")
                except (OSError, ValueError) as exc:
                    st.error(f"Rapor kuyruğa eklenemedi: {exc}")

elif selected_page == "Holografik konsept görselleştirici":
    st.subheader("Holografik ürün konsept görselleştirici")
    st.caption("Bu araç SVG konsept çizimi üretir; fotogerçekçi ürün görseli veya 360° video oluşturmaz.")
    if HolografikGorsellestirici is None:
        st.error("Görselleştirme modülü yüklenemedi.")
    else:
        with st.form("holographic_visual_form"):
            product_concept = st.text_input("Ürün konsepti", "Akıllı Solar Espressör")
            create_visual = st.form_submit_button("Konsept önizlemesi üret", icon=":material/view_in_ar:")

        if create_visual:
            try:
                st.session_state["holographic_visual_report"] = HolografikGorsellestirici(
                    product_concept
                ).gorsel_ve_mockup_uret()
            except ValueError as exc:
                st.error(str(exc))

        report = st.session_state.get("holographic_visual_report")
        if report:
            st.html(report["preview_svg"])
            st.info(report["durum"])
            st.download_button(
                "SVG önizlemesini indir",
                data=report["preview_svg"],
                file_name="urun_konsept_onizlemesi.svg",
                mime="image/svg+xml",
                icon=":material/download:",
            )
            st.subheader("Render prompt taslağı")
            st.code(report["render_prompt_taslagi"], language="text")

elif selected_page == "Rakip fiyat karşılaştırması":
    st.subheader("Sürü Zekası Rakip Fiyat Gözlemi")
    st.caption("Rakip fiyatlarını siz girersiniz; canlı tarama veya otomatik fiyat güncellemesi yapılmaz.")
    if RakipFiyatCasusu is None:
        st.error("Rakip fiyat modülü yüklenemedi.")
    else:
        with st.form("competitor_price_form"):
            product_name = st.text_input("Ürün adı", "Taşınabilir akıllı vantilatör")
            category = st.text_input("Hedef kategori", "Trend E-Ticaret Ürünleri")
            own_price = st.number_input("Bizim fiyatımız (TL)", min_value=0.0, value=620.0, step=1.0)
            st.caption("Rakip fiyatı olmayan alanları 0 bırakın.")
            competitor_cols = st.columns(3)
            competitor_prices = [
                competitor_cols[0].number_input("Gözlem 1 (TL)", min_value=0.0, value=650.0, step=1.0),
                competitor_cols[1].number_input("Gözlem 2 (TL)", min_value=0.0, value=0.0, step=1.0),
                competitor_cols[2].number_input("Gözlem 3 (TL)", min_value=0.0, value=0.0, step=1.0),
            ]
            compare_prices = st.form_submit_button("Fiyatları karşılaştır", icon=":material/compare_arrows:")

        if compare_prices:
            try:
                observed_prices = [price for price in competitor_prices if price > 0]
                report = RakipFiyatCasusu(hedef_kategori=category).pazar_fiyat_gözlemi_yap(
                    product_name,
                    own_price,
                    observed_prices,
                )
                st.session_state["competitor_price_report"] = report
            except ValueError as exc:
                st.error(str(exc))

        report = st.session_state.get("competitor_price_report")
        if report:
            st.warning(report["not"])
            st.write(f"**Ürün:** {report['urun']}  ·  **Kategori:** {report['hedef_kategori']}")
            average_col, median_col, own_col, gap_col = st.columns(4)
            average_col.metric("Girilen pazar ortalaması", f"{report['pazar_ortalama_fiyat']:.2f} TL")
            median_col.metric("Girilen pazar medyanı", f"{report['pazar_medyan_fiyat']:.2f} TL")
            own_col.metric("Bizim fiyatımız", f"{report['bizim_fiyatimiz']:.2f} TL")
            gap_col.metric("Ortalamaya göre fark", f"%{report['ortalama_fiyata_gore_fark_yuzde']:.2f}")
            st.info(report["tavsiye_edilen_aksiyon"])
            st.caption(f"Karşılaştırılan kullanıcı gözlemi: {report['rakip_sayisi']}  ·  Otomatik fiyat değişikliği: hayır")

elif selected_page == "Kod ve prompt inceleme":
    st.subheader("Autonomous Self-Evolving Prompt & Code Review Sentinel")
    st.caption("Kaynakları salt-okunur AST ile inceler; kodu veya promptları otomatik değiştirmez.")
    if OzEvrilenKodAjani is None:
        st.error("Öz-evrilen kod ajanı modülü yüklenemedi.")
    else:
        with st.form("code_review_form"):
            component = st.selectbox(
                "İncelenecek bileşen",
                [
                    "Tüm bileşenler",
                    "DispatchQueueManager (SQLite)",
                    "İlk 3 Saniye Motoru (hook şablonları)",
                ],
                key="code_review_component",
            )
            scan_code = st.form_submit_button("Salt-okunur inceleme yap", icon=":material/search_check:")

        if scan_code:
            try:
                st.session_state["code_review_report"] = OzEvrilenKodAjani().kod_ve_prompt_optimizasyonu_tara(component)
            except (OSError, ValueError) as exc:
                st.error(f"İnceleme yapılamadı: {exc}")

        report = st.session_state.get("code_review_report")
        if report:
            st.warning(report["not"])
            st.caption(f"Kaynak: {report['veri_kaynagi']}  ·  Güven skoru hesaplanmadı")
            for item in report["bilesenler"]:
                with st.expander(f"{item['bilesen']} · {item['durum']}"):
                    st.write("**Bulgular**")
                    for finding in item["bulgular"]:
                        st.write(f"- {finding}")
                    st.write("**Öneriler**")
                    for suggestion in item["oneriler"]:
                        st.write(f"- {suggestion}")

            if st.button("Raporu insan inceleme kuyruğuna ekle", key="code_review_enqueue", icon=":material/add_task:"):
                try:
                    reviewer = OzEvrilenKodAjani(report["hedef_modul"])
                    task = reviewer.inceleme_kuyruguna_ekle(report)
                    st.success(f"İnceleme raporu kuyruğa eklendi: {task['post_id']}")
                except (OSError, ValueError) as exc:
                    st.error(f"Rapor kuyruğa eklenemedi: {exc}")

elif selected_page == "Master kernel (15 modül)":
    st.subheader("TRM Master Kernel · 15 modül preflight")
    st.caption("Analiz ve taslak adımlarını sırayla çalıştırır; yayın, fiyat değişikliği veya kod refactor işlemi yapmaz.")
    if TRMMasterKernel is None:
        st.error("Master kernel modülü yüklenemedi.")
    else:
        with st.form("master_kernel_form"):
            product_col, market_col = st.columns(2)
            with product_col:
                product_name = st.text_input("Ürün adı (isteğe bağlı)", "")
                product_description = st.text_input("Ürün açıklaması (isteğe bağlı)", "")
                product_link = st.text_input("Ürün bağlantısı (isteğe bağlı)", "")
            with market_col:
                target_market = st.text_input("Hedef pazar", "Global")
                target_region = st.text_input("Hedef bölge", "Kuşadası / Akdeniz Havzası")
                target_audience = st.text_input("Hedef kitle", "Genel kitle")

            supplier_col, court_col = st.columns(2)
            with supplier_col:
                supplier_company = st.text_input("Tedarikçi firması (isteğe bağlı)", "")
                supplier_contact = st.text_input("Tedarikçi yetkilisi (isteğe bağlı)", "")
                include_supplier = st.checkbox("Müzakere taslağını çalıştır")
            with court_col:
                evidence_text = st.text_area("Mahkeme için kanıtlar (satır başına bir madde)", "")
                objection_text = st.text_area("Mahkeme itirazları (isteğe bağlı)", "")
                risk_text = st.text_area("Mahkeme riskleri (isteğe bağlı)", "")

            include_market_prices = st.checkbox("Rakip fiyat karşılaştırma girdilerini ekle")
            price_cols = st.columns(3)
            with price_cols[0]:
                own_price = st.number_input("Bizim fiyatımız (TL)", min_value=0.0, value=0.0, step=1.0)
            with price_cols[1]:
                competitor_price_1 = st.number_input("Rakip gözlemi 1 (TL)", min_value=0.0, value=0.0, step=1.0)
            with price_cols[2]:
                competitor_price_2 = st.number_input("Rakip gözlemi 2 (TL)", min_value=0.0, value=0.0, step=1.0)

            include_profit = st.checkbox("Kârlılık/dönüşüm verilerini ekle")
            profit_cols = st.columns(3)
            with profit_cols[0]:
                sale_price = st.number_input("Dönem satış fiyatı (TL)", min_value=0.0, value=0.0, step=1.0)
                unit_cost = st.number_input("Birim maliyet (TL)", min_value=0.0, value=0.0, step=1.0)
            with profit_cols[1]:
                visits = st.number_input("Ziyaret sayısı", min_value=0, value=0, step=1)
                orders = st.number_input("Sipariş sayısı", min_value=0, value=0, step=1)
            with profit_cols[2]:
                ad_spend = st.number_input("Reklam gideri (TL)", min_value=0.0, value=0.0, step=10.0)
                target_margin = st.number_input("Hedef net marj (%)", min_value=0.0, max_value=99.0, value=40.0, step=1.0)

            run_master = st.form_submit_button("Güvenli 15 modül preflight çalıştır", icon=":material/play_arrow:")

        if run_master:
            context = {
                "hedef_pazar": target_market,
                "hedef_bolge": target_region,
                "hedef_kitle": target_audience,
                "urun_aciklamasi": product_description,
                "urun_linki": product_link,
                "mahkeme_girdileri": {
                    "savunma": product_description,
                    "kanitlar": evidence_text.splitlines(),
                    "itirazlar": objection_text.splitlines(),
                    "riskler": risk_text.splitlines(),
                },
            }
            if product_name.strip():
                context["urun_adi"] = product_name.strip()
            if include_supplier and supplier_company.strip() and supplier_contact.strip():
                context["tedarikci_girdileri"] = {
                    "firma_adi": supplier_company.strip(),
                    "yetkili_adi": supplier_contact.strip(),
                }
            if include_market_prices and own_price > 0:
                observed_prices = [price for price in (competitor_price_1, competitor_price_2) if price > 0]
                if observed_prices:
                    context["fiyat_girdileri"] = {
                        "bizim_fiyatimiz": own_price,
                        "rakip_fiyatlari": observed_prices,
                    }
            if include_profit and product_name.strip() and sale_price > 0:
                context["karlilik_girdileri"] = {
                    "satis_fiyati": sale_price,
                    "birim_maliyet": unit_cost,
                    "ziyaret_sayisi": visits,
                    "siparis_sayisi": orders,
                    "reklam_gideri": ad_spend,
                    "hedef_marj": target_margin,
                }
            try:
                st.session_state["master_kernel_report"] = TRMMasterKernel().tam_sistem_dongusunu_baslat(context)
            except (OSError, ValueError) as exc:
                st.error(f"Preflight çalıştırılamadı: {exc}")

        report = st.session_state.get("master_kernel_report")
        if report:
            st.warning(report["not"])
            done_col, input_col, total_col = st.columns(3)
            done_col.metric("Tamamlanan / incelenecek", report["tamamlanan_veya_incelenecek"])
            input_col.metric("Girdi bekleyen modül", len(report["girdi_bekleyen_moduller"]))
            total_col.metric("Toplam adım", report["modul_sayisi"])
            st.table([
                {"Adım": item["adim"], "Modül": item["modul"], "Durum": item["durum"], "Özet": item["ozet"]}
                for item in report["adimlar"]
            ])
            if report["girdi_bekleyen_moduller"]:
                st.caption("Eksik veri: " + ", ".join(report["girdi_bekleyen_moduller"]))
            if st.button("Master raporunu inceleme kuyruğuna ekle", key="master_kernel_enqueue", icon=":material/add_task:"):
                try:
                    task = TRMMasterKernel().inceleme_kuyruguna_ekle(report)
                    st.success(f"Master rapor inceleme kuyruğuna eklendi: {task['post_id']}")
                except (OSError, ValueError) as exc:
                    st.error(f"Master raporu kuyruğa eklenemedi: {exc}")

elif selected_page == "Canlı web istihbaratı":
    st.subheader("Canlı Web Scraping ve İstihbarat Ağı")
    st.caption("Yalnızca public HTTP(S) sayfalarında, robots.txt izin verirse en çok 3 başlık okunur. Yerel ağ adresleri ve yönlendirmeler engellenir.")
    if CanliWebIstihbaratCeviricisi is None:
        st.error("Canlı web scraper modülü veya BeautifulSoup bağımlılığı yüklenemedi.")
    else:
        with st.form("live_web_intel_form"):
            target_url = st.text_input("Herkese açık kaynak URL’si", "https://news.ycombinator.com/")
            scan_and_queue = st.form_submit_button("Başlıkları tara ve incelemeye kaydet", icon=":material/travel_explore:")

        if scan_and_queue:
            report = CanliWebIstihbaratCeviricisi().web_taramasi_yap(target_url)
            st.session_state["live_web_intel_report"] = report

        report = st.session_state.get("live_web_intel_report")
        if report:
            if report["durum"] == "draft_ready":
                st.success(report["mesaj"])
                st.write(f"**Kaynak:** {report['taranan_url']}")
                st.write(f"**Durum:** `{report['kuyruk_durumu']}` · {len(report['bulgular'])} başlık kaydedildi")
                for headline in report["bulgular"]:
                    st.write(f"- {headline}")
            elif report["durum"] == "blocked":
                st.warning(report["mesaj"])
            elif report["durum"] == "no_data":
                st.info(report["mesaj"])
            else:
                st.error(report["mesaj"])