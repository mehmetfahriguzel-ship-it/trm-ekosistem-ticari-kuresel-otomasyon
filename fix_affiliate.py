# fix_affiliate.py
import json
import os

def fix_config(filepath):
    if not os.path.exists(filepath):
        print(f"⚠️ {filepath} bulunamadı, atlanıyor.")
        return
    
    with open(filepath, 'r', encoding='utf-8') as f:
        d = json.load(f)
    
    # Değeri hem köke hem de 'finans' içine ekleyelim (her iki ihtimali de kapsar)
    d['affiliate_komisyon_orani'] = 0.15
    
    if 'finans' not in d:
        d['finans'] = {}
    d['finans']['affiliate_komisyon_orani'] = 0.15
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(d, f, indent=4, ensure_ascii=False)
    print(f"✅ {filepath} başarıyla güncellendi.")

print("--- Affiliate Komisyon Oranı Düzeltme Başlatılıyor ---")
fix_config('config.json')
fix_config('config/global_config.json')
print("--- İşlem Tamamlandı! Şimdi 'python main.py' çalıştırabilirsiniz. ---")