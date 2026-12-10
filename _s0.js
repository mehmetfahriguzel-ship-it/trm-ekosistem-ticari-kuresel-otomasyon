
/* ===== TicaretAI entegrasyonu (backend :5002) ===== */
const API_BASE = "/ticaret"; // TicaretAI backend
let sonLogSayisi=0;
let DIL_ADLARI={};
let sesTani=null;

function mikrofon(){
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
if(!SR){log("Tarayıcın sesli yazmayı desteklemiyor (Chrome/Edge kullan)","hata");return}
if(sesTani){sesTani.stop();sesTani=null;document.getElementById("micBtn").textContent="🎤 Konuş";return}
const rec=new SR();
const kl=document.getElementById("cevKaynak").value;
if(kl!=="auto")rec.lang=kl;  // auto ise tarayici varsayilanini kullan
rec.interimResults=true;rec.continuous=false;
rec.onresult=e=>{let txt="";for(let i=0;i<e.results.length;i++)txt+=e.results[i][0].transcript+" ";
document.getElementById("cevGirdi").value=txt.trim();};
rec.onend=()=>{sesTani=null;document.getElementById("micBtn").textContent="🎤 Konuş";log("Ses alındı — çevriliyor","bilgi");cevir();};
rec.onerror=e=>{sesTani=null;document.getElementById("micBtn").textContent="🎤 Konuş";log("Mikrofon hatası: "+e.error,"hata")};
sesTani=rec;
document.getElementById("micBtn").textContent="⏹ Durdur";
try{rec.start();log("Mikrofon açık — konuş...","bilgi")}catch(e){log("Mikrofon başlatılamadı","hata")}}

function log(m,t){const k=document.getElementById("logKutu");if(!k)return;const d=document.createElement("div");
d.className="log-"+(t||"bilgi");d.textContent="["+new Date().toLocaleTimeString("tr-TR")+"] "+m;k.appendChild(d);k.scrollTop=k.scrollHeight;}

async function j(url,opt){const r=await fetch(API_BASE+url,opt?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(opt)}:{});return r.json()}

async function istatistikCek(){
try{const d=await(await fetch(API_BASE+"/api/istatistik")).json();
document.getElementById("istatistik").innerHTML=
`<div class="kart"><b>${d.firma}</b><span>Firma</span></div>
<div class="kart"><b>${d.kontak}</b><span>Kontak</span></div>
<div class="kart"><b>${d.kampanya}</b><span>Kampanya</span></div>
<div class="kart"><b>${d.taslak}</b><span>Taslak</span></div>
<div class="kart"><b>${d.gonderilen}</b><span>Gönderilen</span></div>
<div class="kart"><b>${d.yanit}</b><span>Yanıt</span></div>
<div class="kart"><b>${d.yuksek_skor}</b><span>Skor≥70</span></div>
<div class="kart"><b>${d.ulke_sayisi}</b><span>Ülke</span></div>`;}catch(e){}}

async function durumCek(){
try{const d=await(await fetch(API_BASE+"/api/durum")).json();
document.getElementById("saat").textContent=d.saat;
const a=d.avci||{};
document.getElementById("avciDurum").textContent=a.aktif?("⚙ "+(a.mesaj||"")):"";
const logs=a.log||[];logs.slice(sonLogSayisi).forEach(s=>log(s,s.includes("HATA")?"hata":(s.includes("Gönderildi")||s.includes("bitti")?"ok":"bilgi")));
sonLogSayisi=logs.length;}catch(e){}}

async function avciDurdur(){await j("/api/kampanya/durdur",{});log("Durdurma isteği","bilgi")}
async function takipPlanla(kid){const d=await j("/api/kampanya/takip",{id:kid||null});log("Takip taslakları: "+d.uretilen_takip,"ok");taslaklariCek();}

async function firmalariCek(){
const ara=document.getElementById("ara").value,ulke=document.getElementById("filtreUlke").value,
dur=document.getElementById("filtreDurum").value,rol=document.getElementById("filtreRol").value;
const fs=await(await fetch(API_BASE+`/api/firma/listele?ara=${encodeURIComponent(ara)}&ulke=${encodeURIComponent(ulke)}&durum=${encodeURIComponent(dur)}&rol=${encodeURIComponent(rol)}`)).json();
document.getElementById("firmaSay").textContent=fs.length+" firma";
document.getElementById("firmaTablo").innerHTML=fs.map(f=>
`<tr><td>${f.id}</td><td><b>${f.ad}</b>${f.rol?` <span style="background:#1e3a5a;color:#8fb8ff;padding:1px 6px;border-radius:4px;font-size:10px">${f.rol=='tedarikci'?'🏭tedarikci':'🏪perakende'}</span>`:''}<br><span style="color:#889;font-size:11px">${f.sehir||''} ${f.urunler?('· '+f.urunler.substring(0,40)):''}</span></td>
<td>${f.ulke||'-'}</td><td>${f.sektor||'-'}</td>
<td>${f.web?'<a href="http://'+f.web+'" target="_blank" style="color:#4fc3ff">'+f.web+'</a>':'-'}</td>
<td style="color:${f.skor>=70?'#8f8':f.skor>=50?'#fa0':'#889'}"><b>${f.skor||0}</b></td>
<td class="durum-${f.durum}">${f.durum}</td>
<td style="color:#889;font-size:11px;white-space:nowrap">${f.ekleme||'-'}</td>
<td><button class="kucuk" onclick="mailOnizle(${f.id})">✉</button>
<button class="kucuk" onclick="kontakTahmin(${f.id})">👤</button>
<button class="kucuk kirmizi" onclick="firmaSil(${f.id})">🗑</button></td></tr>`).join("");
// ulke filtresi doldur
const ulkeler=[...new Set(fs.map(f=>f.ulke).filter(Boolean))];
const sel=document.getElementById("filtreUlke");
if(sel.options.length<3){ulkeler.forEach(u=>{const o=document.createElement("option");o.value=u;o.textContent=u;sel.appendChild(o)})}}

async function mailOnizle(fid){
const d=await j("/api/taslak/uret",{firma_id:fid,gonderen:document.getElementById("kGonderen").value});
if(d.hata){log("Hata: "+d.hata,"hata");return}
document.getElementById("mKonu").value=d.konu;
document.getElementById("mIcerik").value=d.icerik;
document.getElementById("mId").value=fid;
document.getElementById("mailModal").style.display="flex";
log("Taslak önizleme: "+fid+" dil="+d.dil,"bilgi");}
function mailKapat(){document.getElementById("mailModal").style.display="none"}
async function mailGonder(){
log("Bu pencerede gönderim kapalı — taslak listesinden (✉️ Gönder) kullanın veya SMTP .env ayarlayın","bilgi");mailKapat();}

async function kontakTahmin(fid){
const d=await j("/api/kontak/tahmin",{firma_id:fid});
log("Tahmini emailler: "+(d.tahminler||[]).join(", "),"bilgi");}

async function firmaSil(id){if(confirm("Firma silinsin mi?")){await j("/api/firma/sil",{id:id});firmalariCek();istatistikCek()}}

async function firmaEkleForm(){
const ad=prompt("Firma adı:");if(!ad)return;
const ulke=prompt("Ülke:","")||"",sektor=prompt("Sektör:","")||"",
web=prompt("Web sitesi:","")||"",urunler=prompt("Ürünler:","")||"";
await j("/api/firma/ekle",{ad:ad,ulke:ulke,sektor:sektor,web:web,urunler:urunler,rol:document.getElementById("ekleRol").value});
firmalariCek();istatistikCek();}

function csvYukle(){document.getElementById("csvDosya").click()}
async function csvGonder(){
const f=document.getElementById("csvDosya").files[0];if(!f)return;
const fd=new FormData();fd.append("dosya",f);
const r=await fetch(API_BASE+"/api/firma/toplu_ekle",{method:"POST",body:fd});
const d=await r.json();log("İçe aktarılan: "+d.eklenen,"ok");firmalariCek();istatistikCek();}

async function ornekVeri(){const d=await j("/api/ornek_veri",{});log("Örnek veri: "+d.eklenen+" firma","ok");firmalariCek();istatistikCek()}

async function webAra(){
const urun=prompt("Ürün/hizmet (örn: pamuklu kumaş):");if(!urun)return;
const ulke=prompt("Hedef ülke (örn: Almanya, boş=tüm dünya):","")||"";
const sektor=prompt("Sektör (örn: tekstil, boş=otomatik):","")||"";
const limit=parseInt(prompt("Kaç firma? (5-25):","10"))||10;
log("Web araması başladı: "+urun+" / "+(ulke||"dünya")+" ...","bilgi");
try{
const rol=prompt("Rol: tedarikci / perakende / genel (boş=genel):","")||"";
const d=await j("/api/kaynak/ara",{urun:urun,ulke:ulke,sektor:sektor,rol:rol,otomatik:true,limit:Math.min(limit,25)});
log(`Web arama bitti: ${d.bulunan||0} bulundu, ${d.eklenen||0} eklendi, ${d.atlanan||0} atlandı`,"ok");
(d.firmalar||[]).slice(0,10).forEach(f=>log("  + "+f.ad+" ("+f.web+")","bilgi"));
firmalariCek();istatistikCek();
}catch(e){log("Web arama hatası: "+e,"hata")}}

async function taslaklariCek(){
const d=await(await fetch(API_BASE+"/api/taslak/listele?durum="+document.getElementById("taslakFiltre").value)).json();
document.getElementById("taslakSay").textContent=d.length+" taslak";
var _tk=d.filter(function(x){return x.asama&&x.asama.indexOf("takip")===0}).length;var _tke=document.getElementById("takipSay");if(_tke)_tke.textContent=_tk?(" · "+_tk+" takip planlı"):"";
document.getElementById("taslakTablo").innerHTML=d.map(t=>
`<tr><td>${t.id}</td><td>${t.firma_ad||'-'}</td><td>${t.kontak_email||'-'}</td><td>${t.dil||'-'}</td>
<td style="max-width:200px;overflow:hidden;text-overflow:ellipsis" title="${(t.konu||'').replace(/"/g,'')}">${t.konu||'-'}</td>
<td>${t.asama||'-'}</td><td>${t.durum}</td>
<td style="color:#889;font-size:11px;white-space:nowrap">${t.olusturma||'-'}</td>
<td><button class="kucuk" onclick="taslakGoster(${t.id})">👁</button>
<button class="kucuk" onclick="taslakCevir(${t.id})" title="Seçili dile çevir">🌐</button>
${t.durum=='taslak'?`<button class="kucuk yesil" onclick="taslakGonder(${t.id})">📤</button>`:''}
${t.durum=='gonderildi'?`<button class="kucuk turuncu" onclick="taslakYanit(${t.id})">👍 Yanıt</button>`:''}</td></tr>`).join("");}

async function taslakGoster(id){
const d=await(await fetch(API_BASE+"/api/taslak/listele")).json();
const t=d.find(x=>x.id==id);if(!t)return;
document.getElementById("mKonu").value=t.konu||"";
document.getElementById("mIcerik").value=t.icerik||"";
document.getElementById("mId").value=id;
document.getElementById("mailModal").style.display="flex";}

async function taslakGonder(id){
const d=await(await fetch(API_BASE+"/api/taslak/listele")).json();
const t=d.find(x=>x.id==id);if(!t)return;
const alici=prompt("Alıcı e-posta:",t.kontak_email||"");if(!alici)return;
const r=await j("/api/taslak/gonder",{id:id,alici:alici});
log(r.gonderildi?"E-posta gönderildi":"Hata: "+r.mesaj,r.gonderildi?"ok":"hata");taslaklariCek();istatistikCek();}

async function taslakYanit(id){await j("/api/taslak/yanit",{id:id});log("Yanıt olarak işaretlendi","ok");taslaklariCek();istatistikCek()}

async function dilleriDoldur(){
try{const d=await(await fetch(API_BASE+"/api/ceviri/diller")).json();
DIL_ADLARI={};d.forEach(x=>DIL_ADLARI[x[0]]=x[1]);
const opts=d.map(x=>`<option value="${x[0]}">${x[1]}</option>`).join("");
const hedef=document.getElementById("cevHedef");if(hedef)hedef.innerHTML=opts;
const td=document.getElementById("taslakCeviriDil");if(td){td.innerHTML=`<option value="en">🌐 Çeviri: İngilizce</option>`+opts;}
const kaynak=document.getElementById("cevKaynak");if(kaynak)kaynak.innerHTML=`<option value="auto">Otomatik algıla</option>`+opts;
}catch(e){log("Dil listesi alınamadı: "+e,"hata")}}

async function cevir(){
const metin=document.getElementById("cevGirdi").value.trim();
if(!metin){log("Çevrilecek metin gir","hata");return}
const hedef=document.getElementById("cevHedef").value;
const kaynak=document.getElementById("cevKaynak").value;
document.getElementById("cevCikti").textContent="Çevriliyor...";
document.getElementById("cevAlg").textContent="";
try{const d=await j("/api/ceviri/cevir",{metin:metin,hedef:hedef,kaynak:kaynak});
document.getElementById("cevCikti").textContent=d.sonuc||"(boş sonuç)";
const alg=d.kaynak_dil&&d.kaynak_dil!=="auto"?(DIL_ADLARI[d.kaynak_dil]||d.kaynak_dil):"";
if(alg)document.getElementById("cevAlg").textContent="Algılanan dil: "+alg+" → "+(DIL_ADLARI[hedef]||hedef);
log(`Çeviri tamam: ${alg||kaynak}→${hedef} [${d.motor}]`,"ok");
}catch(e){document.getElementById("cevCikti").textContent="Hata: "+e;log("Çeviri hatası","hata")}}

async function taslakCevir(id){
const dil=document.getElementById("taslakCeviriDil").value;
log(`Taslak #${id} → ${dil} çevriliyor...`,"bilgi");
const d=await j("/api/taslak/cevir",{id:id,dil:dil});
if(d.hata){log("Hata: "+d.hata,"hata");return}
log(`Yeni taslak #${d.yeni_id} oluşturuldu (${dil})`,"ok");
taslaklariCek();}

async function ayarlariYukle(){
try{const d=await(await fetch(API_BASE+"/api/ayar")).json();
document.getElementById("ayHost").value=d.smtp_host||"";
document.getElementById("ayPort").value=d.smtp_port||"587";
document.getElementById("ayUser").value=d.smtp_user||"";
document.getElementById("ayPass").value=d.smtp_pass||"";
document.getElementById("ayAd").value=d.smtp_ad||"TicaretAI";
document.getElementById("ayAralik").value=d.gonderim_araligi_sn||"3";
document.getElementById("ayLimit").value=d.gunluk_limit||"200";
document.getElementById("ayDurum").textContent=d.smtp_kurulu?"✅ SMTP kurulu":"⚠ SMTP yok (taslak modu)";
}catch(e){}}

async function ayarlariKaydet(){
const g={smtp_host:document.getElementById("ayHost").value,
smtp_port:document.getElementById("ayPort").value,
smtp_user:document.getElementById("ayUser").value,
smtp_pass:document.getElementById("ayPass").value,
smtp_ad:document.getElementById("ayAd").value,
gonderim_araligi_sn:document.getElementById("ayAralik").value,
gunluk_limit:document.getElementById("ayLimit").value};
await j("/api/ayar",g);ayarlariYukle();log("Ayarlar kaydedildi","ok");}

async function smtpTest(){
const alici=prompt("Test maili hangi adrese?",document.getElementById("ayUser").value||"");
if(!alici)return;
const d=await j("/api/smtp/test",{alici:alici});
log(d.gonderildi?"Test maili gönderildi ✓":"Test başarısız: "+d.mesaj,d.gonderildi?"ok":"hata");
document.getElementById("ayDurum").textContent=d.gonderildi?"✅ Test başarılı":"⚠ "+d.mesaj;}

async function eslestir(){
const urun=document.getElementById("eslUrun").value.trim();if(!urun){log("Önce ürün gir","hata");return}
log("Eşleştirme çalışıyor: "+urun,"bilgi");
const d=await(await fetch(API_BASE+"/api/eslestir?urun="+encodeURIComponent(urun))).json();
if(d.hata){log("Hata: "+d.hata,"hata");return}
document.getElementById("eslOzet").textContent=`→ ${d.ozet.tedarikci} tedarikçi | ${d.ozet.perakende} perakende | ${d.ozet.belirsiz} belirsiz`;
const liste=(arr,renk)=>`<div style="background:#0d1420;border:1px solid #223;border-radius:8px;padding:10px;max-height:300px;overflow:auto"><h3 style="color:${renk};font-size:13px;margin-bottom:8px">${arr.length} firma</h3>`+
arr.map(f=>`<div style="padding:5px 0;border-bottom:1px solid #16203a;font-size:12px"><b>${f.ad}</b> <span style="color:#889">${f.ulke||''} ${f.web?'· '+f.web:''}</span></div>`).join("")+"</div>";
document.getElementById("eslSonuc").innerHTML=
liste(d.tedarikciler,"#4fc3ff")+liste(d.perakendeciler,"#8f8");
log(`Eşleştirme: ${d.ozet.tedarikci} tedarikçi ↔ ${d.ozet.perakende} perakende ("+urun+")`,"ok");}

async function sozlesmeListeCek(){
try{
const d=await(await fetch(API_BASE+"/api/sozlesme/listele?durum="+document.getElementById("sozDurumFiltre").value)).json();
document.getElementById("sozSay").textContent=d.length+" sözleşme";
document.getElementById("sozTablo").innerHTML=d.map(s=>
`<tr><td>${s.id}</td><td><b>${s.firma_ad||'-'}</b><br><span style="color:#889;font-size:11px">${s.ulke||''} ${s.rol?'· '+s.rol:''}</span></td>
<td>${s.urun||'-'}</td><td>%${s.komisyon}</td><td>${s.dil||'-'}</td><td>${s.yon||'-'}</td>
<td><select class="kucuk" onchange="sozlesmeDurum(${s.id},this.value)">${['taslak','gonderildi','onaylandi','reddedildi','aktif','tamamlandi'].map(x=>`<option ${x==s.durum?'selected':''}>${x}</option>`).join('')}</select></td>
<td style="color:#889;font-size:10px;white-space:nowrap" title="Oluşturma / Son güncelleme">${s.olusturma||'-'}<br>${s.guncelleme?('→ '+s.guncelleme):''}</td>
<td><button class="kucuk" onclick="sozlesmeGoster(${s.id})">👁</button>
<a class="kucuk" style="color:#4fc3ff;text-decoration:none" href="${API_BASE}/api/sozlesme/indir?id=${s.id}">⬇</a></td></tr>`).join("");
}catch(e){}}

async function sozlesmeGoster(id){
const d=await(await fetch(API_BASE+"/api/sozlesme/listele")).json();
const s=d.find(x=>x.id==id);if(!s)return;
document.getElementById("mKonu").value=s.konu||"";
document.getElementById("mIcerik").value=s.icerik||"";
document.getElementById("mId").value=id;
document.getElementById("mailModal").style.display="flex";}

async function sozlesmeDurum(id,durum){
await j("/api/sozlesme/durum",{id:id,durum:durum});
log("Sözleşme #"+id+" → "+durum,"ok");sozlesmeListeCek();pipelineCek();}

async function pipelineCek(){
try{
const d=await(await fetch(API_BASE+"/api/pipeline/ozet")).json();
const sira=["bekliyor","kesif","ulasilan","gorusme","sozlesme","satis","komisyon"];
const renk={bekliyor:"#667",kesif:"#4fc3ff",ulasilan:"#8fb8ff",gorusme:"#fa0",sozlesme:"#c07020",satis:"#8f8",komisyon:"#4f8"};
document.getElementById("pipelineOzet").innerHTML="Huni: "+
sira.filter(a=>d[a]).map(a=>`<span style="background:#1a2338;padding:2px 8px;border-radius:10px;margin-right:3px;color:${renk[a]||'#889'}">${a}:${d[a]}</span>`).join("");
}catch(e){}}

async function ticaretTemizle(ekran, sayac, arsiv){
  if(arsiv){
    try{
      var d = await j("/api/panel_arsivle", {hedef: arsiv});
      if(d && d.basarili){ log("Arşivlendi: "+d.dosya+" ("+d.kayit+" kayıt)","ok"); }
      else { log("Arşiv hatası: "+((d&&d.hata)||"?"),"hata"); return; }
    }catch(e){ log("Arşiv hatası","hata"); return; }
  }
  var el = document.getElementById(ekran); if(!el) return;
  if(el.tagName === "TBODY"){ el.innerHTML = ""; }
  else { el.innerHTML = '<div style="color:#889;font-size:12px;padding:10px">Temizlendi — yeni kayıtlar burada görünecek.</div>'; }
  if(sayac){ var s = document.getElementById(sayac); if(s) s.textContent = ""; }
  log("Panel temizlendi","ok");
}
function ticaretDbSil(hedef, ad, yenile){
  if(!confirm(ad+": DB'deki TÜM kayıtlar KALICI olarak silinecek. Devam?")) return;
  j("/api/panel_sifirla",{hedef:hedef}).then(function(d){
    if(d && d.basarili){ log(ad+" silindi ("+d.silinen+" kayıt)","ok"); if(yenile) yenile(); }
    else log("Silme hatası","hata");
  }).catch(function(){ log("Silme hatası","hata"); });
}
function ceviriTemizle(){
  ["cevGirdi","cevCikti","cevAlg"].forEach(function(id){var e=document.getElementById(id);if(e)e.value="";});
  var c=document.getElementById("cevCikti");if(c)c.textContent="";
}
async function aktiviteCek(){
const a=await(await fetch(API_BASE+"/api/aktivite/listele")).json();
document.getElementById("aktiviteTablo").innerHTML=a.slice(0,50).map(x=>
`<tr><td style="color:#889">${x.tarih||''}</td><td>${x.tip}</td><td>${x.icerik||''}</td></tr>`).join("");}

setInterval(()=>{istatistikCek();durumCek();aktiviteCek()},5000);
firmalariCek();taslaklariCek();istatistikCek();durumCek();aktiviteCek();dilleriDoldur();ayarlariYukle();sozlesmeListeCek();pipelineCek();
setInterval(()=>{document.getElementById("saat")&&(document.getElementById("saat").textContent=new Date().toLocaleTimeString("tr-TR"))},1000);

