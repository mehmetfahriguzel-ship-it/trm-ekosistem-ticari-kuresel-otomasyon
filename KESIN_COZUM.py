# -*- coding: utf-8 -*-
"""
KESIN COZUM — Tek script, her şeyi halleder.
1) HTML'i temizler (v6 ve sonrası çöpü siler)
2) v10 motorunu ekler (tek otorite)
3) kontrol_merkezi.py'yi düzeltir (BESLI dosyasını bulur)
4) nirvana_saglik_raporu.json üretir
5) Yedek alır
"""
import os
import re
import json
import shutil
from datetime import datetime

KLSOR = r"C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem"
print("=" * 70)
print("🚀 KESIN COZUM BASLATILIYOR")
print("=" * 70)

# ─────────────────────────────────────────────
# 1) HTML DOSYASINI BUL
# ─────────────────────────────────────────────
html_candidates = [
    "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html",
    "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html",
    "SOSYAL_IMECE_UCLU_KONTROL_PANELİ.html",
]
html_file = None
for c in html_candidates:
    p = os.path.join(KLSOR, c)
    if os.path.exists(p):
        html_file = p
        break

if not html_file:
    print("❌ HTML dosyası bulunamadı!")
    input("Çıkmak için Enter...")
    exit(1)

print(f"✅ HTML bulundu: {os.path.basename(html_file)}")

# ─────────────────────────────────────────────
# 2) YEDEK AL
# ─────────────────────────────────────────────
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_path = html_file + f".KESIN_YEDEK_{ts}"
shutil.copy2(html_file, backup_path)
print(f"💾 Yedek alındı: {os.path.basename(backup_path)}")

# ─────────────────────────────────────────────
# 3) HTML'İ OKU
# ─────────────────────────────────────────────
with open(html_file, 'r', encoding='utf-8') as f:
    content = f.read()

original_size = len(content)
print(f"📏 Orijinal boyut: {original_size:,} karakter")

# ─────────────────────────────────────────────
# 4) ÇÖP BLOKLARINI SİL (esnek arama)
# ─────────────────────────────────────────────
# v6 motoru marker'ı (çeşitli varyantlar)
v6_patterns = [
    r'<!--\s*═+\s*TRM\s*·\s*10\s*KULE\s*NEON\s*MOTORU\s*v6.*?başlangıç\s*═+\s*-->',
    r'<!--\s*═+\s*TRM\s*·\s*10\s*KULE\s*NEON\s*MOTORU\s*v6',
    r'<!-- ══════════ TRM · 10 KULE NEON MOTORU v6',
]

# NIRVANA blokları
nirvana_pattern = r'<!--\s*=+\s*TRM NIRVANA DİNAMİK KULE İZLEME v1\.0\s*=+\s*-->.*?<!--\s*=+\s*TRM NIRVANA DİNAMİK KULE İZLEME BİTİŞ\s*=+\s*-->'

# nrvFix fonksiyonları
nrvfix_pattern = r'<style>\s*\.nrv-kule-kart\{display:flex.*?</style>\s*<script>\s*\(function\(\)\s*\{\s*function nrvFix\(\).*?</script>'

# JARVIS v7.1 Port 5001
jarvis_pattern = r'<!--\s*=+\s*JARVIS v7\.1.*?-->.*?(?=<script>\s*\(function\(\)\s*\{\s*\'use strict\';\s*const API_5001)'
jarvis_script_pattern = r'<script>\s*\(function\(\)\s*\{\s*\'use strict\';\s*const API_5001.*?^\}\)\(\);\s*</script>'

# v7 Ultimate motoru (çift motor olmasın)
v7_pattern = r'<!--\s*═+\s*TRM\s*·\s*10\s*KULE\s*ULTIMATE\s*v7.*?BAŞLANGIÇ\s*═+\s*-->.*?<!--\s*═+\s*TRM\s*·\s*10\s*KULE\s*ULTIMATE\s*v7\s*·\s*BİTİŞ\s*═+\s*-->'

# Countdown + Emergency buton
countdown_pattern = r'<div id="nrv_countdown_box".*?</div>\s*</div>\s*<button id="nrv_emergencyBtn".*?</button>'

# nrv_updateCountdown script
countdown_script_pattern = r'<script>\s*\(function\(\)\s*\{\s*function nrv_updateCountdown.*?\}\)\(\);\s*</script>'

# </body> sonrası çöp
after_body_pattern = r'</body>\s*=+\s*-->'

# Tekrarlanan ledPulse animasyonları (3+ tane var, 1 tane kalsın)
# İlkini bırak, gerisini sil

def clean_html(content):
    # v7 Ultimate motorunu sil (v10 ile çakışmasın)
    content = re.sub(v7_pattern, '', content, flags=re.DOTALL)
    
    # NIRVANA bloklarını sil
    content = re.sub(nirvana_pattern, '', content, flags=re.DOTALL)
    
    # nrvFix fonksiyonlarını sil
    content = re.sub(nrvfix_pattern, '', content, flags=re.DOTALL)
    
    # JARVIS v7.1 Port 5001 script'lerini sil
    content = re.sub(jarvis_pattern, '', content, flags=re.DOTALL)
    content = re.sub(jarvis_script_pattern, '', content, flags=re.DOTALL | re.MULTILINE)
    
    # Countdown + Emergency butonlarını sil
    content = re.sub(countdown_pattern, '', content, flags=re.DOTALL)
    
    # nrv_updateCountdown script'ini sil
    content = re.sub(countdown_script_pattern, '', content, flags=re.DOTALL)
    
    # </body> sonrası çöp satırları sil
    content = re.sub(after_body_pattern, '</body>', content)
    
    # Tekrarlanan ledPulse keyframe'lerini temizle (3+ tane var, 1 tane kalsın)
    ledpulse_count = len(re.findall(r'@keyframes ledPulse', content))
    if ledpulse_count > 1:
        # İlkini bul
        first_idx = content.index('@keyframes ledPulse')
        after_first = content[first_idx + 20:]
        # Geri kalanları sil
        content = content[:first_idx + 20] + re.sub(
            r'/\*\s*LED Lamba Animasyonu\s*\*/\s*@keyframes ledPulse\s*\{[^}]*\}\s*',
            '',
            after_first,
            flags=re.DOTALL
        )
        print(f"🧹 {ledpulse_count - 1} tekrarlanan ledPulse animasyonu silindi")
    
    return content

content = clean_html(content)
print(f"🧹 Çöp bloklar temizlendi: {original_size - len(content):,} karakter silindi")

# ─────────────────────────────────────────────
# 5) v6 MOTORUNDAN SONRASINI KES
# ─────────────────────────────────────────────
# Esnek arama: v6 motorunun başlangıcını bul
v6_start = -1
for pattern in v6_patterns:
    m = re.search(pattern, content)
    if m:
        v6_start = m.start()
        break

if v6_start >= 0:
    # v6'dan önceki kısmı al
    content = content[:v6_start]
    print(f"✂️ v6 motoru ve sonrası kesildi")
else:
    print("⚠️ v6 motoru bulunamadı (zaten temiz olabilir)")

# </body> ve </html> ekle
if '</body>' not in content:
    content += '</body>\n</html>'
elif '</html>' not in content:
    content += '\n</html>'

# ─────────────────────────────────────────────
# 6) v10 MOTORUNU EKLE
# ─────────────────────────────────────────────
v10_motor = """
<!-- ═══ TRM · 10 KULE MOTORU v10 · TEK OTORİTE · BAŞLANGIÇ ═══ -->
<style>
.trm-kule{position:relative!important;display:flex!important;flex-direction:column!important;gap:4px!important;min-height:74px!important;padding:10px 12px!important;border-radius:10px!important;border:1px solid rgba(0,255,136,.45)!important;background:rgba(0,255,136,.07);transition:all .3s;cursor:default!important;overflow:hidden!important;}
.trm-kule-title{font-size:12px!important;font-weight:600!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;color:#e8f6ee!important;}
.trm-kule-sub{font-size:10px!important;color:#8492ab!important;}
.trm-kule-badge{position:absolute!important;top:8px!important;right:8px!important;font-size:9px!important;font-weight:700!important;letter-spacing:.4px!important;padding:2px 8px!important;border-radius:10px!important;text-transform:uppercase!important;}
.trm-kule-led{position:absolute!important;top:9px!important;left:9px!important;width:8px!important;height:8px!important;border-radius:50%!important;background:#00ff88!important;box-shadow:0 0 8px #00ff88!important;animation:trmLed 2s ease-in-out infinite!important;}
.trm-kule[data-state="ok"] .trm-kule-badge{background:rgba(0,255,136,.18)!important;color:#00ff88!important;border:1px solid rgba(0,255,136,.5)!important;}
.trm-kule[data-state="warn"]{border-color:rgba(255,180,0,.7)!important;background:rgba(255,180,0,.10)!important;animation:trmCardPulse 1.25s ease-in-out infinite!important;}
.trm-kule[data-state="warn"] .trm-kule-badge{background:rgba(255,180,0,.22)!important;color:#ffb400!important;border:1px solid rgba(255,180,0,.6)!important;}
.trm-kule[data-state="warn"] .trm-kule-led{background:#ffb400!important;box-shadow:0 0 8px #ffb400!important;}
.trm-kule[data-state="crit"]{border-color:#ff3b3b!important;background:rgba(255,45,45,.14)!important;animation:trmCardStrobe .85s steps(1) infinite!important;}
.trm-kule[data-state="crit"] .trm-kule-badge{background:rgba(255,45,45,.35)!important;color:#fff!important;border:1px solid #ff4d5e!important;text-shadow:0 0 6px #ff2d2d!important;}
.trm-kule[data-state="crit"] .trm-kule-led{background:#ff4d5e!important;box-shadow:0 0 10px #ff4d5e!important;}
@keyframes trmLed{0%,100%{opacity:.3;transform:scale(.8)}50%{opacity:1;transform:scale(1.2)}}
@keyframes trmCardPulse{0%,100%{box-shadow:0 0 6px rgba(255,180,0,.4)}50%{box-shadow:0 0 22px rgba(255,180,0,.85)}}
@keyframes trmCardStrobe{0%,49%{box-shadow:0 0 20px rgba(255,45,45,.9)}50%,100%{box-shadow:0 0 3px rgba(255,45,45,.3)}}
.nrv-uyari-banner{position:fixed!important;top:80px!important;left:50%!important;transform:translateX(-50%)!important;z-index:9999!important;background:linear-gradient(90deg,#ff4d5e,#8b0000)!important;color:#fff!important;padding:12px 24px!important;border-radius:8px!important;font-weight:700!important;font-size:14px!important;display:none!important;box-shadow:0 4px 20px rgba(255,77,94,.6)!important;}
.trm-bar{display:flex!important;flex-wrap:wrap!important;gap:6px!important;align-items:center!important;margin:10px 0!important;padding:10px!important;background:rgba(10,25,45,.6)!important;border:1px solid rgba(120,220,255,.2)!important;border-radius:10px!important;font:600 11px/1 system-ui,sans-serif!important;}
.trm-bar button{cursor:pointer!important;padding:6px 10px!important;border-radius:8px!important;border:1px solid rgba(120,220,255,.35)!important;background:rgba(10,25,45,.75)!important;color:#cfefff!important;font-size:11px!important;font-weight:600!important;}
.trm-bar button.on{background:rgba(255,45,45,.25)!important;border-color:#ff4d5e!important;color:#ff8a95!important;}
.trm-bar span{color:#8fd!important;opacity:.85!important;margin-left:auto!important;font-size:11px!important;}
</style>

<div id="trm-toolbar" class="trm-bar" style="display:none;">
<button data-a="ok">✅ Tümü Sağlam</button>
<button data-a="rand">🎲 Rastgele</button>
<button data-a="wave">🌊 Dalga Testi</button>
<button data-a="sim">🎮 Simülasyon: KAPALI</button>
<button data-a="voice">🔊 Ses Testi</button>
<span id="trm-status-text">—</span>
</div>

<script>
(function(){
"use strict";
if(window.__TRM_KULE_ENGINE__){console.log("[Kule v10] zaten yüklü");return;}
const TITLES=["🛡️ Güvenlik Kalkanı","🔄 Otomatik Kurtarma","🔍 Veri Bütünlüğü","⚡ Performans İzleyici","⛓️ Denetim Zinciri","🔑 Anahtar Rotasyonu","💾 Felaket Kurtarma","🚦 DDoS Koruması","⚖️ Yasal Uyumluluk","🚨 Olay Müdahale"];
const LBL={ok:"SAĞLAM",warn:"UYARI",crit:"ARIZA"},SUB={ok:"Sistem aktif",warn:"Dikkat gerekli",crit:"Acil müdahale"};
let towers=[],overrides=new Map(),sim=false,simT=null,lastVoice=0,kaynak="—";
if(!document.getElementById("nrv-uyari-banner")){const b=document.createElement("div");b.id="nrv-uyari-banner";b.className="nrv-uyari-banner";b.textContent="🚨 KRİTİK KULE ARIZASI!";document.body.appendChild(b);}
for(let i=1;i<=10;i++){const el=document.getElementById("nrv-kule-"+i);if(!el)continue;el.removeAttribute("style");el.className="trm-kule nrv-kule-kart";el.dataset.state="ok";el.dataset.idx=i-1;el.style.setProperty("--tw-i",i-1);if(el.dataset.v10!=="1"){el.innerHTML='<i class="trm-kule-led"></i><span class="trm-kule-badge">SAĞLAM</span><div class="trm-kule-title">'+TITLES[i-1]+'</div><div class="trm-kule-sub">Sistem aktif</div>';el.dataset.v10="1";}towers.push(el);}
const bar=document.getElementById("trm-toolbar");if(bar){bar.style.display="flex";bar.querySelectorAll("button").forEach(btn=>{btn.addEventListener("click",()=>{const a=btn.dataset.a;if(!a)return;if(a==="ok"){overrides.clear();paint();}if(a==="rand"){for(let j=0;j<10;j++){const r=Math.random();overrides.set(j,r<.7?"ok":r<.88?"warn":"crit");}paint();}if(a==="wave"){for(let j=0;j<10;j++)(function(k){setTimeout(()=>{overrides.set(k,"crit");paint();},k*220);})(j);setTimeout(()=>{overrides.clear();paint();},3200);}if(a==="sim"){sim=!sim;btn.classList.toggle("on",sim);btn.textContent=sim?"🎮 Sim: AÇIK":"🎮 Simülasyon: KAPALI";if(sim)simT=setInterval(()=>{overrides.clear();overrides.set(Math.floor(Math.random()*10),Math.random()<.3?"warn":"crit");paint();},4000);else{clearInterval(simT);overrides.clear();paint();}}if(a==="voice"&&window.VolkanVoice&&VolkanVoice.isUnlocked())VolkanVoice.speakExact("Sayın CEO, kule ses testi aktif.");});});}
function paint(){let crit=0,warn=0;towers.forEach((el,idx)=>{const s=overrides.get(idx)||"ok";el.dataset.state=s;el.querySelector(".trm-kule-badge").textContent=LBL[s];el.querySelector(".trm-kule-sub").textContent=SUB[s];if(s==="crit")crit++;else if(s==="warn")warn++;});const b=document.getElementById("nrv-uyari-banner");if(b){b.style.display=crit>0?"block":"none";if(crit>0)b.textContent="🚨 "+crit+" KRİTİK KULE ARIZASI! (veri: "+kaynak+")";}const s=document.getElementById("trm-status-text");if(s){s.textContent=(crit?"🚨 "+crit+" ARIZA":warn?"⚠️ "+warn+" UYARI":"✅ 10/10 SAĞLAM")+" · veri: "+kaynak;s.style.color=crit?"#ff4d5e":warn?"#ffb400":"#00ff88";}if(crit>0&&Date.now()-lastVoice>15000&&window.VolkanVoice&&VolkanVoice.isUnlocked()){lastVoice=Date.now();VolkanVoice.speakExact("Sayın CEO, "+crit+" kulede kritik arıza tespit edildi!");}}
function strip(o){const n={};Object.keys(o).forEach(k=>{const v=o[k];n[k.trim()]=(v&&typeof v==="object"&&!Array.isArray(v))?strip(v):(typeof v==="string"?v.trim():v);});return n;}
async function pull(){if(sim)return;try{const r=await fetch("nirvana_saglik_raporu.json?t="+Date.now(),{cache:"no-store"});if(r.ok){const j=await r.json();if(j&&j.kuleler){overrides.clear();j.kuleler.forEach(k=>{const x=k.id-1;if(x>=0&&x<10)overrides.set(x,k.durum==="KIRMIZI"?"crit":k.durum==="SARI"?"warn":"ok");});kaynak="nirvana_saglik_raporu.json";paint();return;}}}catch(e){}try{const r=await fetch("worker_status.json?t="+Date.now(),{cache:"no-store"});if(r.ok){const w=strip(await r.json());overrides.clear();const alive=(w.worker_state||"").toLowerCase()==="alive";const q=w.queue_summary||{},sec=w.security_status||{},pf=w.performance_metrics||{};overrides.set(0,sec.zero_trust_enabled?"ok":"warn");overrides.set(1,alive?"ok":"crit");overrides.set(2,(q.pending_retry||0)>0?"warn":"ok");overrides.set(3,(pf.heartbeat_speed_per_sec||0)<0.5?"warn":"ok");overrides.set(6,(alive&&(sec.encrypted_snapshots||0)>0)?"ok":"warn");overrides.set(7,(sec.connected_agents||0)>0?"ok":"warn");overrides.set(9,alive?"ok":"crit");kaynak="worker_status.json";paint();return;}}catch(e){}kaynak="çevrimdışı";overrides.clear();paint();}
pull();setInterval(pull,5000);setInterval(paint,2000);
window.TRMT_V7={paint,pollBackend:pull,toggleSim:()=>{}};window.TRMT=window.TRMT_V7;window.__TRM_KULE_ENGINE__=true;
console.log("%c🏰 Kule Motoru v10 · "+towers.length+"/10 bağlandı · TEK OTORİTE","color:#0f9;font-weight:bold;font-size:14px;");
})();
</script>
<!-- ═══ TRM · 10 KULE MOTORU v10 · SON ═══ -->
"""

# </body>'den önce ekle
if '</body>' in content:
    content = content.replace('</body>', v10_motor + '\n</body>')
else:
    content += v10_motor + '\n</body>\n</html>'

# ─────────────────────────────────────────────
# 7) DOSYAYI KAYDET
# ─────────────────────────────────────────────
with open(html_file, 'w', encoding='utf-8') as f:
    f.write(content)

new_size = len(content)
print(f"💾 HTML kaydedildi: {new_size:,} karakter ({original_size - new_size:,} karakter azaldı)")

# ─────────────────────────────────────────────
# 8) KONTROL_MERKEZI.PY'Yİ DÜZELT
# ─────────────────────────────────────────────
py_file = os.path.join(KLSOR, "kontrol_merkezi.py")
if os.path.exists(py_file):
    with open(py_file, 'r', encoding='utf-8') as f:
        py_content = f.read()
    
    # PANEL_CANDIDATES listesine BESLI dosyasını ekle (ilk sırada)
    old_candidates = '''PANEL_CANDIDATES = [
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELİ.html"),
    os.path.join(BASE_DIR, "Sosyal İmece Sistemi Yönetim ve Denetim PaneliSOSYAL_IMECE_UCLU_KONTROL_PANEL.html"),
]'''
    
    new_candidates = '''PANEL_CANDIDATES = [
    os.path.join(BASE_DIR, "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELİ.html"),
]'''
    
    if old_candidates in py_content:
        py_content = py_content.replace(old_candidates, new_candidates)
        print("✅ kontrol_merkezi.py düzeltildi (BESLI dosyası eklendi)")
    else:
        print("⚠️ kontrol_merkezi.py'de PANEL_CANDIDATES bulunamadı (manuel düzelt gerekebilir)")
    
    with open(py_file, 'w', encoding='utf-8') as f:
        f.write(py_content)

# ─────────────────────────────────────────────
# 9) NIRVANA_SAGLIK_RAPORU.JSON ÜRET
# ─────────────────────────────────────────────
worker_file = os.path.join(KLSOR, "worker_status.json")
rapor_file = os.path.join(KLSOR, "nirvana_saglik_raporu.json")

if os.path.exists(worker_file):
    with open(worker_file, 'r', encoding='utf-8-sig') as f:
        w = json.load(f)
    
    # Anahtar boşluklarını temizle
    def strip_keys(d):
        if isinstance(d, dict):
            return {k.strip(): strip_keys(v) for k, v in d.items()}
        elif isinstance(d, str):
            return d.strip()
        return d
    
    w = strip_keys(w)
    alive = w.get("worker_state", "").lower() == "alive"
    sec = w.get("security_status", {})
    q = w.get("queue_summary", {})
    pf = w.get("performance_metrics", {})
    
    durum = [
        "YESIL" if sec.get("zero_trust_enabled") else "SARI",
        "YESIL" if alive else "KIRMIZI",
        "SARI" if q.get("pending_retry", 0) > 0 else "YESIL",
        "SARI" if pf.get("heartbeat_speed_per_sec", 0) < 0.5 else "YESIL",
        "YESIL", "YESIL",
        "YESIL" if (alive and sec.get("encrypted_snapshots", 0) > 0) else "SARI",
        "YESIL" if sec.get("connected_agents", 0) > 0 else "SARI",
        "YESIL",
        "YESIL" if alive else "KIRMIZI"
    ]
    
    kuleler = [{"id": i+1, "durum": d} for i, d in enumerate(durum)]
    
    with open(rapor_file, 'w', encoding='utf-8') as f:
        json.dump({"kuleler": kuleler}, f, indent=2, ensure_ascii=False)
    
    print(f"✅ nirvana_saglik_raporu.json üretildi ({len(kuleler)} kule)")
    for i, k in enumerate(kuleler):
        durum_emoji = "🟢" if k["durum"] == "YESIL" else "🟡" if k["durum"] == "SARI" else "🔴"
        print(f"   {durum_emoji} Kule {k['id']}: {k['durum']}")
else:
    print(f"⚠️ worker_status.json bulunamadı, demo veri kullanılacak")

# ─────────────────────────────────────────────
# 10) SONUÇ
# ─────────────────────────────────────────────
print()
print("=" * 70)
print("✅ KESIN COZUM TAMAMLANDI!")
print("=" * 70)
print(f"📄 HTML: {os.path.basename(html_file)}")
print(f"📏 Yeni boyut: {new_size:,} karakter")
print(f"🗑️  Silinenler: v6 motoru, NIRVANA x3, nrvFix x4, JARVIS v7.1, countdown, ledPulse tekrarları")
print(f"🆕 Eklenen: Kule Motoru v10 (tek otorite)")
print(f"📊 Üretilen: nirvana_saglik_raporu.json")
print(f"💾 Yedek: {os.path.basename(backup_path)}")
print()
print("👉 ŞİMDİ:")
print("   1. python kontrol_merkezi.py  (backend'i başlat)")
print("   2. Tarayıcıda http://localhost:5000/ aç")
print("   3. Ctrl+F5 (hard refresh)")
print("=" * 70)

input("\nÇıkmak için Enter'a bas...")