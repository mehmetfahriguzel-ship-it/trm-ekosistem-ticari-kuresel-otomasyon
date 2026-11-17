import sys
import os
import time
import sqlite3
import json
import random
from datetime import datetime

# pywhatkit internet kontrolü bypass
try:
    import pywhatkit.core.core as pwk_core
    pwk_core.check_connection = lambda: True
except Exception:
    pass

import pywhatkit as pwk

# Varsayılan veritabanı yolu
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "trm_ticari_analiz.db")
LOG_FILE = "whatsapp_logs.json"
# Kalıcı kill-switch: gonderim_whatsapp.py ile aynı kilit dosyası.
KILIT_YOLU = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "config", "whatsapp_devre_disi.kilit")

def load_whatsapp_client():
    """
    WhatsApp istemcisini yükler.
    pywhatkit kütüphanesi kullanılır.
    """
    try:
        return pwk
    except ImportError:
        print("⚠️ Uyarı: pywhatkit kütüphanesi bulunamadı. Simülasyon modunda devam ediliyor.")
        return None

def get_esnaf_data(db_path=DB_PATH):
    """
    Aydın bölgesi ve genel esnaf verilerini çeker.
    Sorgu: rowid as id, isletme, sahip_adi, ilce, telefon, kod
    """
    conn = None
    cursor = None
    try:
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"Veritabanı bulunamadı: {db_path}")
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # İstenen sorgu formatı - Henüz gönderilmemiş esnaflar
        query = """
            SELECT rowid as id, isletme, sahip_adi, ilce, telefon, kod 
            FROM esnaflar 
            WHERE (durum IS NULL OR durum = '' OR durum = 'YENİ')
            AND ilce IS NOT NULL 
            AND telefon IS NOT NULL 
            AND kod IS NOT NULL
        """
        
        cursor.execute(query)
        rows = cursor.fetchall()
        
        columns = ['id', 'isletme', 'sahip_adi', 'ilce', 'telefon', 'kod']
        results = [dict(zip(columns, row)) for row in rows]
        
        print(f"✅ Toplam {len(results)} esnaf kaydı bulundu.")
        return results
        
    except Exception as e:
        print(f"❌ Veritabanı okuma hatası: {e}")
        return []
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

def save_log(entry):
    """Log dosyasına ekler."""
    logs = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        except:
            logs = []
            
    logs.append(entry)
    
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(logs, f, indent=4, ensure_ascii=False)

def send_personalized_message(client, phone_number, message_text, esnaf_id, conn, cursor):
    """
    Kişiselleştirilmiş mesajı gönderir.
    """
    if os.path.exists(KILIT_YOLU):
        print("KILIT: WhatsApp gönderimi devre dışı (whatsapp_devre_disi.kilit); mesaj gönderilmedi.")
        return False
    try:
        if client:
            # WhatsApp Web üzerinden anlık mesaj gönderimi
            client.sendwhatmsg_instantly(
                phone_no=phone_number, 
                message=message_text, 
                wait_time=15, 
                tab_close=True
            )
            print(f"✅ Başarılı: Mesaj iletildi.")
            
            # Veritabanında durumu GÖNDERİLDİ olarak işaretle
            if conn and cursor:
                cursor.execute("UPDATE esnaflar SET durum = 'GÖNDERİLDİ' WHERE rowid = ?", (esnaf_id,))
                conn.commit()
            
            # Loglama
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "recipient_phone": phone_number,
                "message_preview": message_text[:50] + "...",
                "status": "SENT_REAL"
            }
            save_log(log_entry)
            return True
        else:
            # Simülasyon modu
            print(f"📤 Mesaj gönderildi (simülasyon): {phone_number}")
            
            # Loglama
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "recipient_phone": phone_number,
                "message_preview": message_text[:50] + "...",
                "status": "SENT_SIMULATION"
            }
            save_log(log_entry)
            
            # Veritabanında durumu GÖNDERİLDİ olarak işaretle
            if conn and cursor:
                cursor.execute("UPDATE esnaflar SET durum = 'GÖNDERİLDİ' WHERE rowid = ?", (esnaf_id,))
                conn.commit()
            
            return True
            
    except Exception as e:
        print(f"⚠️ Hata oluştu: {e}")
        
        # Veritabanında durumu GEÇERSİZ_NUMARA olarak işaretle
        if conn and cursor:
            cursor.execute("UPDATE esnaflar SET durum = 'GEÇERSİZ_NUMARA' WHERE rowid = ?", (esnaf_id,))
            conn.commit()
        
        return False

def toplu_mesaj_gonder_ve_kisisellestir():
    """
    Ana fonksiyon - Aydın bölgesi esnaflarına kişiselleştirilmiş mesaj gönderir.
    """
    print("🚀 TRM Akıllı Refah - Aydın Bölgesi Esnaf Tanıtım Botu Başlatılıyor...")
    
    # 1. Veritabanı kontrolü
    if not os.path.exists(DB_PATH):
        print(f"❌ Veritabanı bulunamadı: {DB_PATH}")
        return

    # 2. Verileri Çek
    esnaflar = get_esnaf_data()
    
    if not esnaflar:
        print("❌ Gönderim yapılacak bekleyen işletme kalmadı.")
        return

    # 3. WhatsApp İstemcisini Hazırla
    wa_client = load_whatsapp_client()
    
    # 4. Veritabanı bağlantısı (durum güncellemeleri için)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    success_count = 0
    fail_count = 0
    
    print(f"\n Toplam {len(esnaflar)} işletme için doğru ülke kodu (+90) ile gönderim başlatılıyor...\n")
    
    # 5. Döngü ile Gönderim
    for index, esnaf in enumerate(esnaflar, start=1):
        try:
            # Değişkenleri ata
            sahip_adi = esnaf.get('sahip_adi', 'Sayın Yetkili')
            ilce = esnaf.get('ilce', 'Bölgenizdeki')
            isletme = esnaf.get('isletme', 'işletmeniz')
            telefon_ham = str(esnaf.get('telefon', '')).strip()
            kod = esnaf.get('kod', 'TRM-2026')
            esnaf_id = esnaf.get('id')
            
            # Telefon numarası validasyonu ve ülke kodu ekleme
            if not telefon_ham or len(telefon_ham) < 10:
                print(f"️ Atlandı: Geçersiz telefon numarası (Kayıt ID: {esnaf_id})")
                fail_count += 1
                continue
                
            # Türkiye ülke kodu (+90) entegrasyonu
            if telefon_ham.startswith("5"):
                telefon = f"+90{telefon_ham}"
            elif telefon_ham.startswith("90"):
                telefon = f"+{telefon_ham}"
            else:
                telefon = f"+{telefon_ham}"
            
            # Formatlanmış Mesaj Metni (Tam olarak istenen formatta)
            message_template = (
                f"Sayın {sahip_adi} Bey, {ilce} ilçesindeki {isletme} mağazanızın müşteri potansiyelini artırmak "
                f"ve bölgedeki yerel gücünüzü dijitale taşımak için TRM Akıllı Refah sisteminden ulaşıyorum size.\n\n"
                f"Sistemimizde sizin için özel hazırladığımız Onay Kodunuz: *{kod}*\n"
                f"İlk 5 yönlendireceğimiz müşteride sizden *%0 komisyon* alıyoruz, sistemi tamamen ücretsiz test edebilirsiniz.\n\n"
                f"Aklınıza takılan her şeyi doğrudan buradan bana sorabilirsiniz. İyi çalışmalar dilerim! ☕"
            )
            
            print(f"[{index}/{len(esnaflar)}] 👨‍💼 Hazırlanıyor -> {isletme} ({telefon})")
            
            # Mesajı Gönder
            if send_personalized_message(wa_client, telefon, message_template, esnaf_id, conn, cursor):
                success_count += 1
            else:
                fail_count += 1
            
            # Spam koruması / Rate Limiting (Her mesaj arasında bekleme)
            if index < len(esnaflar):
                print(f"⏳ Güvenli aralık: Sonraki mesaj için 30 saniye bekleniyor...\n")
                time.sleep(30)
            
        except KeyError as ke:
            print(f"❌ Eksik veri hatası (Kayıt {index}): {ke}")
            fail_count += 1
        except Exception as e:
            print(f"❌ Beklenmedik hata (Kayıt {index}): {e}")
            fail_count += 1
    
    # Veritabanını kapat
    conn.close()
    
    # Özet Rapor
    print("\n" + "="*60)
    print("📊 OPERASYON TAMAMLANDI")
    print("="*60)
    print(f"✅ Başarılı: {success_count}")
    print(f"❌ Hatalı/Atlanan: {fail_count}")
    print(f"📋 Toplam Denenen: {len(esnaflar)}")
    print("="*60)
    print("\n✨ Gönderim süreci tamamlandı!")

if __name__ == "__main__":
    toplu_mesaj_gonder_ve_kisisellestir()