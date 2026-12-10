import re

html_file = r"C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem\SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"

with open(html_file, 'r', encoding='utf-8') as f:
    content = f.read()

# v6 motorundan sonrasını bul ve sil
marker = "<!-- ══════════ TRM · 10 KULE NEON MOTORU v6"
idx = content.find(marker)

if idx >= 0:
    # v6'dan önceki kısmı al
    clean = content[:idx]
    
    # v10 motorunu ekle
    v10 = """
<!-- ═══ TRM · 10 KULE MOTORU v10 · TEK OTORİTE ═══ -->
<style>
.trm-kule{position:relative;display:flex;flex-direction:column;gap:4px;min-height:74px;padding:10px 12px;border-radius:10px;border:1px solid rgba(0,255,136,.45);background:rgba(0,255,136,.07);transition:all .3s;overflow:hidden;}
.trm-kule-title{font-size:12px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#e8f6ee;}
.trm-kule-sub{font-size:10px;color:#8492ab;}
.trm-kule-badge{position:absolute;top:8px;right:8px;font-size:9px;font-weight:700;padding:2px 8px;border-radius:10px;text-transform:uppercase;}
.trm-kule-led{position:absolute;top:9px;left:9px;width:8px;height:8px;border-radius:50%;background:#00ff88;box-shadow:0 0 8px #00ff88;animation:trmLed 2s ease-in-out infinite;}
.trm-kule[data-state=ok] .trm-kule-badge{background:rgba(0,255,136,.18);color:#00ff88;border:1px solid rgba(0,255,136,.5);}
.trm-kule[data-state=warn]{border-color:rgba(255,180,0,.7);background:rgba(255,180,0,.1);animation:trmCardPulse 1.25s ease-in-out infinite;}
.trm-kule[data-state=warn] .trm-kule-badge{background:rgba(255,180,0,.22);color:#ffb400;border:1px solid rgba(255,180,0,.6);}
.trm-kule[data-state=warn] .trm-kule-led{background:#ffb400;box-shadow:0 0 8px #ffb400;}
.trm-kule[data-state=crit]{border-color:#ff3b3b;background:rgba(255,45,45,.14);animation:trmCardStrobe .85s steps(1) infinite;}
.trm-kule[data-state=crit] .trm-kule-badge{background:rgba(255,45,45,.35);color:#fff;border:1px solid #ff4d5e;text-shadow:0 0 6px #ff2d2d;}
.trm-kule[data-state=crit] .trm-kule-led{background:#ff4d5e;box-shadow:0 0 10px #ff4d5e;}
@keyframes trmLed{0%,100%{opacity:.3;transform:scale(.8)}50%{opacity:1;transform:scale(1.2)}}
@keyframes trmCardPulse{0%,100%{box-shadow:0 0 6px rgba(255,180,0,.4)}50%{box-shadow:0 0 22px rgba(255,180,0,.85)}}
@keyframes trmCardStrobe{0%,49%{box-shadow:0 0 20px rgba(255,45,45,.9)}50%,100%{box-shadow:0 0 3px rgba(255,45,45,.3)}}
.trm-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:10px 0;font:600 11px system-ui;}
.trm-bar button{cursor:pointer;padding:6px 10px;border-radius:8px;border:1px solid rgba(120,220,255,.35);background:rgba(10,25,45,.75);color:#cfefff;}
.trm-bar button.on{background:rgba(255,45,45,.25);border-color:#ff4d5e;color:#ff8a95;}
.trm-bar span{color:#8fd;margin-left:auto;font-size:11px;}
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
for(let i=1;i<=10;i++){const el=document.getElementById("nrv-kule-"+i);if(!el)continue;el.removeAttribute("style");el.className="trm-kule nrv-kule-kart";el.dataset.state="ok";el.dataset.idx=i-1;if(el.dataset.v10!=="1"){el.innerHTML='<i class="trm-kule-led"></i><span class="trm-kule-badge">SAĞLAM</span><div class="trm-kule-title">'+TITLES[i-1]+'</div><div class="trm-kule-sub">Sistem aktif</div>';el.dataset.v10="1";}towers.push(el);}
const bar=document.getElementById("trm-toolbar");if(bar){bar.style.display="flex";bar.querySelectorAll("button").forEach(btn=>{btn.addEventListener("click",()=>{const a=btn.dataset.a;if(!a)return;if(a==="ok"){overrides.clear();paint();}if(a==="rand"){for(let j=0;j<10;j++){const r=Math.random();overrides.set(j,r<.7?"ok":r<.88?"warn":"crit");}paint();}if(a==="wave"){for(let j=0;j<10;j++)(function(k){setTimeout(()=>{overrides.set(k,"crit");paint();},k*220);})(j);setTimeout(()=>{overrides.clear();paint();},3200);}if(a==="sim"){sim=!sim;btn.classList.toggle("on",sim);btn.textContent=sim?"🎮 Sim: AÇIK":"🎮 Simülasyon: KAPALI";if(sim)simT=setInterval(()=>{overrides.clear();overrides.set(Math.floor(Math.random()*10),Math.random()<.3?"warn":"crit");paint();},4000);else{clearInterval(simT);overrides.clear();paint();}}if(a==="voice"&&window.VolkanVoice&&VolkanVoice.isUnlocked())VolkanVoice.speakExact("Sayın CEO, kule ses testi aktif.");});});}
function paint(){let crit=0,warn=0;towers.forEach((el,idx)=>{const s=overrides.get(idx)||"ok";el.dataset.state=s;el.querySelector(".trm-kule-badge").textContent=LBL[s];el.querySelector(".trm-kule-sub").textContent=SUB[s];if(s==="crit")crit++;else if(s==="warn")warn++;});const s=document.getElementById("trm-status-text");if(s){s.textContent=(crit?"🚨 "+crit+" ARIZA":warn?"⚠️ "+warn+" UYARI":"✅ 10/10 SAĞLAM")+" · veri: "+kaynak;s.style.color=crit?"#ff4d5e":warn?"#ffb400":"#00ff88";}}
async function pull(){if(sim)return;try{const r=await fetch("nirvana_saglik_raporu.json?t="+Date.now(),{cache:"no-store"});if(r.ok){const j=await r.json();if(j&&j.kuleler){overrides.clear();j.kuleler.forEach(k=>{const x=k.id-1;if(x>=0&&x<10)overrides.set(x,k.durum==="KIRMIZI"?"crit":k.durum==="SARI"?"warn":"ok");});kaynak="nirvana_saglik_raporu.json";paint();return;}}}catch(e){}try{const r=await fetch("worker_status.json?t="+Date.now(),{cache:"no-store"});if(r.ok){const w=await r.json();overrides.clear();const alive=(w.worker_state||"").toLowerCase()==="alive";const q=w.queue_summary||{},sec=w.security_status||{},pf=w.performance_metrics||{};overrides.set(0,sec.zero_trust_enabled?"ok":"warn");overrides.set(1,alive?"ok":"crit");overrides.set(2,(q.pending_retry||0)>0?"warn":"ok");overrides.set(3,(pf.heartbeat_speed_per_sec||0)<0.5?"warn":"ok");overrides.set(6,(alive&&(sec.encrypted_snapshots||0)>0)?"ok":"warn");overrides.set(7,(sec.connected_agents||0)>0?"ok":"warn");overrides.set(9,alive?"ok":"crit");kaynak="worker_status.json";paint();return;}}catch(e){}kaynak="çevrimdışı";overrides.clear();paint();}
pull();setInterval(pull,5000);setInterval(paint,2000);
window.TRMT_V7={paint,pollBackend:pull,toggleSim:()=>{}};window.TRMT=window.TRMT_V7;window.__TRM_KULE_ENGINE__=true;
console.log("%c🏰 Kule Motoru v10 · "+towers.length+"/10 bağlandı · TEK OTORİTE","color:#0f9;font-weight:bold");
})();
</script>
<!-- ═══ SON ═══ -->
</body>
</html>
"""
    
    clean += v10
    
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(clean)
    
    print("✅ HTML temizlendi! v6 motoru ve sonrası silindi, v10 eklendi.")
else:
    print("⚠️ v6 motoru bulunamadı. Dosya zaten temiz olabilir.")