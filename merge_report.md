# Birleştirme Raporu — sosyal_imece_kuresel_ekosistem
Tarih: 2026-12-05

## 1. Kaynaklar ve Yedekleme
| Kaynak | Hedefe kopyalanan | Durum |
|---|---|---|
| `Desktop\sosyal_imece` | ~1.933 dosya | Kopyalandı, kaynak korunuyor |
| `Desktop\trm-ekosistem-ticari-kuresel-otomasyon` | ~2.339 dosya | Kopyalandı, kaynak korunuyor |
| `Desktop\BioRezonansFrekans Düzenleyici Cihaz Klasörü` → `Nirvana\` | 69/69 dosya | Kopyalandı (NBSP karakter sorunu robocopy ile aşıldı) |

Kaynak klasörler **silinmedi** — geri dönüş için birebir duruyorlar. Ayrıca `Desktop\TicaretAI_eski_yedek_20261205` mevcut.

## 2. Çakışma Kararları
- `sosyal_imece` ve `trm-ekosistem` büyük ölçüde aynı projenin kopyaları olduğundan robocopy `/E` ile birleştirildi; aynı adlı dosyalarda **trm-ekosistem sürümü (daha güncel TicaretAI dahil)** esas alındı, sosyal_imece'ye özgü dosyalar korundu.
- `data/`, `db`, `.env`, config dosyaları: trm-ekosistem tarafındaki güncel sürümler (TicaretAI veritabanı dahil) hedefte.
- **Önemli:** Birleştirme sonrası `TicaretAI\data\ticaret.db`'nin eski kopya olduğu tespit edildi (0 firma); masaüstündeki canlı `Desktop\TicaretAI` (54 firma, 271 kontak, 103 taslak) robocopy ile birleştirilmiş klasöre kopyalandı — artık canlı veri yeni ekosistemde. Masaüstü kısayolu: `SOSYAL_IMECE_EKOSISTEM_BASLAT.bat`.
- `Nirvana\` klasörü BioAura donanım dokümanları/panel dosyalarını içerir; kökteki `nirvana_*.py`, `NIRVANA_STARTER.py`, `NIRVANA_HEALTH_MONITOR.py`, `NIRVANA_BASLAT.bat` modülleri ise trm tarafından geldi — ikisi birlikte çalışır durumda.
- `.venv`/`venv`/`media_out`/`.git` kaynaklarda vardı; sanal ortamlar kopyalanmadı (yeniden kurulabilir), `media_out` ve `.git` dahil edildi.

## 3. Güncellenen Yollar
`_yol_duzelt.py` ile eski mutlak yollar yeni köke çevrildi (v4, kelime-sınırı korumalı):
- `C:\Users\Habitat\Desktop\trm-ekosistem-ticari-kuresel-otomasyon` → `C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem`
- `C:\Users\Habitat\Desktop\sosyal_imece` / `SOSYAL İMECE` / `SOSYAL _İMECE` / `SOSYALİMECE` varyantları → aynı hedef
- JSON-escape (`\\`) ve forward-slash (`/`) varyantları dahil
- NOT: İlk çalıştırmada `sosyal_imece_kuresel_ekosistem_kuresel_ekosistem` çift-sonek hatası oluşmuştu; v4 script regex lookahead ile bunu önlüyor. Ayrıca ara kopyalama sırasında bazı dosyalar eski sürüme dönmüştü; düzeltme yeniden uygulandı.
- Düzeltilen dosyalar: `run.bat`, `START_TRM_WORKER.ps1`, `sync_and_backup.py`, `backup_sync.py`, `DUZELT.py`, `FIX.py`, `KESIN_COZUM.py`, `SON_COZUM.py`, `temizle.py`, `fix_json.py`, `rss_duzeltici.py`, `ariz_ped_metricool_motoru.py`, `trm-gecmis-temizle\trm_rewrite_local.py`, `data\video_senaryolari\_index.json` vb.
- Çift sonek hatası (`kuresel_ekosistem_kuresel_ekosistem`) 12 dosyada giderildi.
- Kalan "SOSYAL İMECE" geçen yerler sistem **adı** (UI metinleri, config `system_name`) — yol değil, dokunulmadı.
- `backups/`, `data/nirvana_emniyet/yedek/`, `scan_report.json`, log dosyaları içindeki eski yollar tarihsel kayıt olduğu için **bilerek değiştirilmedi**.

## 4. Algoritma Takip ve Uyum Ajanı
`agents/algo_watcher_agent/` altında kuruldu:
- `config.json` — izleme sıklığı (300sn), hata türleri, davranış sınırları, yedek sayısı (5), `safe_queue` modu
- `watcher.py` — hata/engel kayıtlarını tarar, modül sağlık durumu üretir, `durum.json` yazar
- `adapter_updater.py` — kuyruktaki istekleri işler; safe_queue'da sadece öneri, auto_apply'da parametre önerisi + changelog; her değişiklik öncesi yedek
- `health_check.py` — syntax/import/doğrulama testleri; `--rollback` ile son sağlıklı yedeğe dönüş
- `changelog.jsonl`, `ALGO_WATCHER_BASLAT.bat`, `ALGO_WATCHER_DONGU.bat`
- Test edildi: 3 hedef modül (browser_spoofer_agent, organic_warmup_agent, human_engagement_simulator) sağlıklı.

## 5. Yedek/Rollback Tedbirleri
- Tüm kaynak klasörler yerinde duruyor (tam geri dönüş mümkün)
- algo_watcher_agent `backups/` altında dosya başına 5 yedek tutar
- health_check `--rollback <modul>` ile tek komutta geri yükleme
- Gizli anahtarlar (.env, token) hiçbir dosyaya gömülmedi; loglar secret basmaz
- Davranış sınırları config'de: max 12 işlem/dk, jitter 1-4sn, parametre sıçramaları `guvenli_parametre_sinirleri` ile sınırlı

## 5. Tamamlama Denetimi (2. tur)
- Kaynaklarda kalan **eksik dosya: 0** (robocopy /L ile doğrulandı, her iki kaynak için).
- sosyal_imece'de daha yeni olan ~41 dosya `/XO` ile alındı; hedefte daha yeni olanlar (data, log, whatsapp_agent_bridge.py, yedekler) korundu.
- `trm-ekosistem` `.git` (587MB, gerçek commit geçmişi) → hedef `\.git` olarak taşındı.
- `sosyal_imece` `.git` (2.5GB, ayrı repo geçmişi) → `_git_arsiv\sosyal_imece_git` altında arşivlendi.
- `.venv`, `venv`, `__pycache__`, `node_modules` kasten alınmadı (yeniden kurulabilir).
- Masaüstü: `sosyal_imece` Geri Dönüşüm Kutusu'na taşındı; `trm-ekosistem...` oturum kilidi nedeniyle masaüstünde kaldı — silme için `Desktop\ESKI_TRM_KLASORUNU_SIL.bat` hazır (oturum kapandıktan sonra çalıştırılacak).
- Panel dosyası `SOSYAL_İMECE_KURESEL_EKOSİSTEM_ KONTROL_PANELI.html` olarak yeniden adlandırıldı; `server.py`, `trm_jarvis_bridge.py` ve kılavuzlardaki referanslar güncellendi.

## 6. Bilinen Sınırlar
- `auto_apply` modu şu an parametre önerisi üretir; gerçek kod yaması bilinçli olarak manuel onay gerektirir (güvenlik).
- Eski sosyal medya bot modüllerinin bir kısmı platform değişiklikleri nedeniyle çalışmayabilir — watcher bunları tespit edip kuyruğa alır.
