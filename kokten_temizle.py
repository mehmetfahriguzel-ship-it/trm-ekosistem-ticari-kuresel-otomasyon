# -*- coding: utf-8 -*-
"""TRM · Kökten Temizleyici v1 — HTML'i onarır, tek motor bırakır, kule raporu üretir."""
import os, re, json, shutil, datetime

KLSOR = os.path.dirname(os.path.abspath(__file__))
ADLAR = ["SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html",
         "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html"]   # backend'in aradığı ad da üretilir

# ---------- 1) HTML'i bul, yedekle, KES ----------
src = next((os.path.join(KLSOR, a) for a in ADLAR if os.path.exists(os.path.join(KLSOR, a))), None)
if not src:
    raise SystemExit("❌ Panel HTML bulunamadı. Bu scripti sosyal_imece klasöründe çalıştır.")

shutil.copy2(src, src + ".yedek_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
html = open(src, encoding="utf-8").read()

# Bozulma noktası: "JARVIS v7.1 — PORT 5001" yorumunun açıldığı yer.
# Buradan sonrası çöp (countdown, nrvFix×5, NIRVANA×6, v5-v9 motorları, çift </body>).
m = re.search(r'<!--\s*=+\s*\n?JARVIS v7\.1', html)
if not m:
    m = re.search(r'</body>', html)  # yedek: ilk </body>'den kes
temiz = html[:m.start()].rstrip()

KUYRUK = """
<!-- ═══ TRM · TEK KULE MOTORU v10 (KÖKTEN) ═══ -->
<div id="nrv_countdown_box" style="position:fixed;bottom:80px;right:25px;z-index:9998;background:#0f1420;border:1px solid #e8b64c;padding:10px 16px;border-radius:10px;text-align:center;">
  <div style="font-size:10px;color:#8492ab;">⏰ Sıradaki Sıfırlama</div>
  <div id="nrv_countdown" style="font-size:15px;font-weight:bold;color:#e8b64c;font-family:Georgia,serif;">--:--:--</div>
</div>
<button id="nrv_emergencyBtn" onclick="if(confirm('Tüm otonom süreçler durdurulacak. Emin misiniz?')){window.globalEmergencyLock&&globalEmergencyLock(true);window.kom_emergencyStop&&kom_emergencyStop();}"
  style="position:fixed;bottom:25px;right:25px;z-index:9999;background:#ff4d5e;color:#fff;border:none;padding:12px 20px;border-radius:50px;font-weight:bold;cursor:pointer;">🚨 ACİL DURUM</button>

<script>
(function(){
"use strict";
if(window.__TRM_KULE__) return; window.__TRM_KULE__=true;
var st=document.createElement("style");
st.textContent=
".trm-kule{position:relative;display:flex;flex-direction:column;gap:4px;min-height:74px;padding:10px 12px;border-radius:10px;border:1px solid rgba(0,255,136,.45);background:rgba(0,255,136,.07);transition:all .3s;overflow:hidden;}"+
".trm-kule-title{font-size:12px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#e8f6ee;}"+
".trm-kule-sub{font-size:10px;color:#8492ab;}"+
".trm-kule-badge{position:absolute;top:8px;right:8px;font-size:9px;font-weight:700;padding:2px 8px;border-radius:10px;text-transform:uppercase;}"+
".trm-kule-led{position:absolute;top:9px;left:9px;width:8px;height:8px;border-radius:50%;background:#00ff88;box-shadow:0 0 8px #00ff88;animation:trmLed 2s ease-in-out infinite;}"+
".trm-kule[data-state=ok] .trm-kule-badge{background:rgba(0,255,136,.18);color:#00ff88;border:1px solid rgba(0,255,136,.5);}"+
".trm-kule[data-state=warn]{border-color:rgba(255,180,0,.7);background:rgba(255,180,0,.1);animation:trmCardPulse 1.25s ease-in-out infinite;}"+
".trm-kule[data-state=warn] .trm-kule-badge{background:rgba(255,180,0,.22);color:#ffb400;border:1px solid rgba(255,180,0,.6);}"+
".trm-kule[data-state=warn] .trm-kule-led{background:#ffb400;box-shadow:0 0 8px #ffb400;}"+
".trm-kule[data-state=crit]{border-color:#ff3b3b;background:rgba(255,45,45,.14);animation:trmCardStrobe .85s steps(1) infinite;}"+
".trm-kule[data-state=crit] .trm-kule-badge{background:rgba(255,45,45,.35);color:#fff;border:1px solid #ff4d5e;text-shadow:0 0 6px #ff2d2d;}"+
".trm-kule[data-state=crit] .trm-kule-led{background:#ff4d5e;box-shadow:0 0 10px #ff4d5e;}"+
"@keyframes trmLed{0%,100%{opacity:.3;transform:scale(.8)}50%{opacity:1;transform:scale(1.2)}}"+
"@keyframes trmCardPulse{0%,100%{box-shadow:0 0 6px rgba(255,180,0,.4)}50%{box-shadow:0 0 22px rgba(255,180,0,.85)}}"+
"@keyframes trmCardStrobe{0%,49%{box-shadow:0 0 20px rgba(255,45,45,.9)}50%,100%{box-shadow:0 0 3px rgba(255,45,45,.3)}}"+
".nrv-uyari-banner{position:fixed;top:80px;left:50%;transform:translateX(-50%);z-index:9999;background:linear-gradient(90deg,#ff4d5e,#8b0000);color:#fff;padding:12px 24px;border-radius:8px;font-weight:700;font-size:14px;display:none;box-shadow:0 4px 20px rgba(255,77,94,.6);}"+
".trm-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:10px 0;font:600 11px system-ui;}"+
".trm-bar button{cursor:pointer;padding:6px 10px;border-radius:8px;border:1px solid rgba(120,220,255,.35);background:rgba(10,25,45,.75);color:#cfefff;}"+
".trm-bar button.on{background:rgba(255,45,45,.25);border-color:#ff4d5e;color:#ff8a95;}"+
".trm-bar span{color:#8fd;margin-left:auto;font-size:11px;}";
document.head.appendChild(st);

var TITLES=["🛡️ Güvenlik Kalkanı","🔄 Otomatik Kurtarma","🔍 Veri Bütünlüğü","⚡ Performans İzleyici","⛓️ Denetim Zinciri","🔑 Anahtar Rotasyonu","💾 Felaket Kurtarma","🚦 DDoS Koruması","⚖️ Yasal Uyumluluk","🚨 Olay Müdahale"];
var LBL={ok:"SAĞLAM",warn:"UYARI",crit:"ARIZA"},SUB={ok:"Sistem aktif",warn:"Dikkat gerekli",crit:"Acil müdahale"};
var towers=[],ov=new Map(),sim=false,simT=null,lastVoice=0,kaynak="—";

if(!document.getElementById("nrv-uyari-banner")){
  var b=document.createElement("div");b.id="nrv-uyari-banner";b.className="nrv-uyari-banner";
  b.textContent="🚨 KRİTİK KULE ARIZASI!";document.body.appendChild(b);}

for(var i=1;i<=10;i++){
  var el=document.getElementById("nrv-kule-"+i); if(!el) continue;
  el.removeAttribute("style");
  el.className="trm-kule nrv-kule-kart"; el.dataset.state="ok";
  el.innerHTML='<i class="trm-kule-led"></i><span class="trm-kule-badge">SAĞLAM</span><div class="trm-kule-title">'+TITLES[i-1]+'</div><div class="trm-kule-sub">Sistem aktif</div>';
  towers.push(el);
}
var bar=document.createElement("div");bar.className="trm-bar";
bar.innerHTML='<button data-a="ok">✅ Sağlam</button><button data-a="rand">🎲 Rastgele</button><button data-a="wave">🌊 Dalga</button><button data-a="sim">🎮 Simülasyon</button><button data-a="voice">🔊 Ses Testi</button><span id="trm-bar-status">—</span>';
if(towers[0]) towers[0].parentElement.after(bar);
bar.addEventListener("click",function(e){
  var a=e.target.dataset.a; if(!a)return;
  if(a==="ok"){ov.clear();paint();}
  if(a==="rand"){for(var j=0;j<10;j++){var r=Math.random();ov.set(j,r<.7?"ok":r<.88?"warn":"crit");}paint();}
  if(a==="wave"){for(var j=0;j<10;j++)(function(k){setTimeout(function(){ov.set(k,"crit");paint();},k*220);})(j);setTimeout(function(){ov.clear();paint();},3200);}
  if(a==="sim"){sim=!sim;e.target.classList.toggle("on",sim);e.target.textContent=sim?"🎮 Sim: AÇIK":"🎮 Simülasyon";
    if(sim)simT=setInterval(function(){ov.clear();ov.set(Math.floor(Math.random()*10),Math.random()<.3?"warn":"crit");paint();},4000);
    else{clearInterval(simT);ov.clear();paint();}}
  if(a==="voice"&&window.VolkanVoice&&VolkanVoice.isUnlocked())VolkanVoice.speakExact("Sayın CEO, kule ses testi aktif.");
});

function paint(){
  var crit=0,warn=0;
  towers.forEach(function(el,idx){
    var s=ov.get(idx)||"ok"; el.dataset.state=s;
    el.querySelector(".trm-kule-badge").textContent=LBL[s];
    el.querySelector(".trm-kule-sub").textContent=SUB[s];
    if(s==="crit")crit++; else if(s==="warn")warn++;
  });
  var b=document.getElementById("nrv-uyari-banner");
  if(b){b.style.display=crit>0?"block":"none";if(crit>0)b.textContent="🚨 "+crit+" KRİTİK KULE ARIZASI! (veri: "+kaynak+") Otomatik savunma aktif!";}
  var s=document.getElementById("trm-bar-status");
  if(s){s.textContent=(crit?"🚨 "+crit+" ARIZA":warn?"⚠️ "+warn+" UYARI":"✅ 10/10 SAĞLAM")+" · veri: "+kaynak;s.style.color=crit?"#ff4d5e":warn?"#ffb400":"#00ff88";}
  if(crit>0&&Date.now()-lastVoice>15000&&window.VolkanVoice&&VolkanVoice.isUnlocked()){
    lastVoice=Date.now();VolkanVoice.speakExact("Sayın CEO, "+crit+" kulede kritik arıza tespit edildi! Acil müdahale gerekiyor.");}
}

function stripKeys(o){var n={};Object.keys(o).forEach(function(k){var v=o[k];
  n[k.trim()]=(v&&typeof v==="object"&&!Array.isArray(v))?stripKeys(v):(typeof v==="string"?v.trim():v);});return n;}
function fromWorker(w){
  w=stripKeys(w);ov.clear();
  var alive=(w.worker_state||"").toLowerCase()==="alive";
  var q=w.queue_summary||{},sec=w.security_status||{},pf=w.performance_metrics||{};
  ov.set(0,sec.zero_trust_enabled?"ok":"warn");
  ov.set(1,alive?"ok":"crit");
  ov.set(2,(q.pending_retry||0)>0?"warn":"ok");
  ov.set(3,(pf.heartbeat_speed_per_sec||0)<0.5?"warn":"ok");
  ov.set(6,(alive&&(sec.encrypted_snapshots||0)>0)?"ok":"warn");
  ov.set(7,(sec.connected_agents||0)>0?"ok":"warn");
  ov.set(9,alive?"ok":"crit");
}
function tryFetch(urls,i){
  if(i>=urls.length){kaynak="çevrimdışı";paint();return;}
  fetch(urls[i]+"?t="+Date.now(),{cache:"no-store"}).then(function(r){
    if(!r.ok)throw 0;return r.json();
  }).then(function(j){
    if(j&&j.kuleler){ov.clear();j.kuleler.forEach(function(k){var x=k.id-1;
      if(x>=0&&x<10)ov.set(x,k.durum==="KIRMIZI"?"crit":k.durum==="SARI"?"warn":"ok");});
      kaynak="nirvana_saglik_raporu";paint();}
    else if(j&&j.worker_state){fromWorker(j);kaynak="worker_status";paint();}
    else throw 0;
  }).catch(function(){tryFetch(urls,i+1);});
}
function pull(){ if(sim)return;
  tryFetch(["nirvana_saglik_raporu.json","/nirvana_saglik_raporu.json","/static/nirvana_saglik_raporu.json","worker_status.json","/worker_status.json","/static/worker_status.json"],0);}
pull(); setInterval(pull,5000);

// countdown
setInterval(function(){var n=new Date(),h=new Date(n.getFullYear(),n.getMonth()+1,1,0,10,0),f=h-n;
  if(f<0)return;var el=document.getElementById("nrv_countdown");
  if(el)el.textContent=Math.floor(f/864e5)+"G : "+Math.floor(f%864e5/36e5)+"S : "+Math.floor(f%36e5/6e4)+"D";},1000);
console.log("%c🏰 Kule Motoru v10 · "+towers.length+"/10 · TEK OTORİTE","color:#0f9;font-weight:bold");
})();
</script>
</body>
</html>
"""

sonuc = temiz + "\n" + KUYRUK
for ad in ADLAR:  # backend hangi adı ararsa arasın, ikisi de temiz
    open(os.path.join(KLSOR, ad), "w", encoding="utf-8").write(sonuc)
print("✅ HTML temizlendi ve TEK motor eklendi → her iki dosya adı da yazıldı.")

# ---------- 2) worker_status.json'dan kule raporu üret ----------
ws = os.path.join(KLSOR, "worker_status.json")
if os.path.exists(ws):
    def g(d):
        return {k.strip(): (g(v) if isinstance(v, dict) else (v.strip() if isinstance(v, str) else v))
                for k, v in d.items()}
    w = g(json.load(open(ws, encoding="utf-8-sig")))
    alive = w.get("worker_state", "").lower() == "alive"
    sec, q, pf = w.get("security_status", {}), w.get("queue_summary", {}), w.get("performance_metrics", {})
    durum = ["YESIL" if sec.get("zero_trust_enabled") else "SARI",
             "YESIL" if alive else "KIRMIZI",
             "SARI" if q.get("pending_retry", 0) > 0 else "YESIL",
             "SARI" if pf.get("heartbeat_speed_per_sec", 0) < 0.5 else "YESIL",
             "YESIL", "YESIL",
             "YESIL" if (alive and sec.get("encrypted_snapshots", 0) > 0) else "SARI",
             "YESIL" if sec.get("connected_agents", 0) > 0 else "SARI",
             "YESIL", "YESIL" if alive else "KIRMIZI"]
    json.dump({"kuleler": [{"id": i + 1, "durum": d} for i, d in enumerate(durum)]},
              open(os.path.join(KLSOR, "nirvana_saglik_raporu.json"), "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    print("✅ nirvana_saglik_raporu.json üretildi (gerçek verilerle).")
else:
    print("⚠️ worker_status.json bulunamadı — motor yine de fallback ile çalışır.")

print("\n👉 Şimdi: python app.py  →  tarayıcıda http://localhost:5000/  aç.")
print("👉 Raporu taze tutmak için bu scripti 5 dk'da bir çalıştır (Görev Zamanlayıcı'ya ekleyebilirsin).")