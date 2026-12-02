# -*- coding: utf-8 -*-
# n8n_webhook_alici.py - Gerçek satış verilerini Ödeme Motoruna aktarır.
# Port 8080'de dinleme yapar.

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
from pathlib import Path

# Ödeme motorunu içeri aktar
try:
    from payout_engine import OdemeMotoru
    MOTOR_HAZIR = True
except ImportError:
    MOTOR_HAZIR = False
    print("[KRİTİK HATA] payout_engine.py bulunamadı!")

class WebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            veri = json.loads(post_data.decode('utf-8'))
            print(f"\n[WEBHOOK] Yeni satış sinyali alındı: {datetime.now().strftime('%H:%M:%S')}")
            print(f"  -> Gelen Veri: {veri}")
            
            if not MOTOR_HAZIR:
                raise Exception("Ödeme motoru hazır değil.")
            
            # Gelen veriden gerekli alanları çek (n8n'den gelen formata göre esnektir)
            ad = veri.get("ad_soyad", veri.get("name", "Bilinmeyen Katılımcı"))
            telefon = veri.get("telefon", veri.get("phone", None))
            iban = veri.get("iban", None)
            tutar = float(veri.get("tutar", veri.get("amount", 0)))
            
            if tutar <= 0:
                raise ValueError("Geçersiz tutar.")
                
            # Motoru başlat ve işlemi yap
            motor = OdemeMotoru()
            
            # Katılımcıyı bul veya ekle (Basitlik için her seferinde yeni ekliyoruz, gerçekte sorgulanır)
            katilimci_id = motor.katilimci_ekle(ad, telefon, iban)
            
            # Ödemeyi hesapla, kaydet ve SMS'i tetikle
            motor.odeme_kaydet(katilimci_id, tutar)
            
            # Başarılı yanıt dön
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            yanit = json.dumps({"durum": "basarili", "mesaj": f"{tutar} TL işlendi."})
            self.wfile.write(yanit.encode('utf-8'))
            
        except Exception as e:
            print(f"[HATA] Webhook işlenirken hata: {e}")
            self.send_response(400)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            yanit = json.dumps({"durum": "hata", "mesaj": str(e)})
            self.wfile.write(yanit.encode('utf-8'))

    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b"TRM Sosyal Imece Webhook Alici Hazir. Port: 8080")

def calistir():
    port = 8080
    server = HTTPServer(('localhost', port), WebhookHandler)
    print(f"=" * 60)
    print(f"  🌐 n8n WEBHOOK ALICI BAŞLATILDI")
    print(f"  Dinlenen Port: {port}")
    print(f"  Hedef URL: http://localhost:{port}/")
    print(f"=" * 60)
    print("Kapatmak için Ctrl+C yapın.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[INFO] Sunucu kapatıldı.")
        server.server_close()

if __name__ == "__main__":
    # Test modu: Eğer --test argümanı ile çalıştırılırsa sunucu açmaz, simüle eder.
    import sys
    if "--test" in sys.argv:
        print("[TEST MODU] Gerçek sunucu açılmadan simülasyon yapılıyor...")
        motor = OdemeMotoru()
        kid = motor.katilimci_ekle("Test Kullanıcısı", "05551112233", "TR123456789")
        motor.odeme_kaydet(kid, 500.00)
        print("[TEST] Simülasyon başarılı!")
    else:
        calistir()
