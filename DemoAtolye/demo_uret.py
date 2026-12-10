# -*- coding: utf-8 -*-
"""
DemoAtolye — Supademo tarzi interaktif urun demolari uretici
Kullanim: python demo_uret.py <girdi_klasoru> <cikti.html>
Girdi klasoru:
  adimlar.json  -> adim tanimlari (asagidaki semaya bak)
  ekranlar/     -> her adim icin PNG/JPG ekran goruntusu
Cikti: tek dosyalik, tasinabilir HTML demo (gorseller gomulu)
"""
import sys, os, json, base64, html

SEMA_ORNEK = {
    "baslik": "Sistemin Adi",
    "altbaslik": "Kisa aciklama",
    "adimlar": [
        {
            "dosya": "ekranlar/01.png",
            "baslik": "Adim 1 basligi",
            "metin": "Bu ekranda ne oldugu aciklanir.",
            "hotspotlar": [
                {"x": 50, "y": 30, "etiket": "Tikla", "metin": "Buraya basin"}
            ]
        }
    ]
}

def b64img(yol):
    ext = os.path.splitext(yol)[1].lower().lstrip('.')
    mime = {'png':'image/png','jpg':'image/jpeg','jpeg':'image/jpeg','webp':'image/webp','gif':'image/gif'}.get(ext,'image/png')
    with open(yol,'rb') as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()

def uret(girdi, cikti):
    with open(os.path.join(girdi,'adimlar.json'), encoding='utf-8') as f:
        cfg = json.load(f)

    adimlar_html = []
    for i, a in enumerate(cfg['adimlar']):
        img = b64img(os.path.join(girdi, a['dosya']))
        hs = []
        for h in a.get('hotspotlar', []):
            hs.append({
                'x': h['x'], 'y': h['y'],
                'etiket': html.escape(h.get('etiket','')),
                'metin': html.escape(h.get('metin',''))
            })
        adimlar_html.append({
            'img': img,
            'baslik': html.escape(a.get('baslik','')),
            'metin': html.escape(a.get('metin','')),
            'hotspotlar': hs
        })

    sayfa = f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(cfg.get('baslik','Demo'))}</title>
<style>
*{{margin:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',system-ui,sans-serif;background:#0f172a;color:#e2e8f0;min-height:100vh;display:flex;flex-direction:column;align-items:center;padding:24px}}
h1{{font-size:26px;margin-bottom:4px}}
.alt{{color:#94a3b8;margin-bottom:20px}}
.sahne{{position:relative;width:min(1100px,94vw);border-radius:14px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.5);background:#000}}
.sahne img{{width:100%;display:block}}
.hotspot{{position:absolute;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;background:#3b82f6;border:3px solid #fff;cursor:pointer;animation:pulse 1.6s infinite;z-index:5}}
.hotspot:hover{{background:#60a5fa;transform:scale(1.15)}}
@keyframes pulse{{0%{{box-shadow:0 0 0 0 rgba(59,130,246,.6)}}70%{{box-shadow:0 0 0 18px rgba(59,130,246,0)}}100%{{box-shadow:0 0 0 0 rgba(59,130,246,0)}}}}
.hotspot .nokta{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;font-size:13px}}
.balon{{position:absolute;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px 14px;max-width:280px;font-size:13px;z-index:9;box-shadow:0 8px 24px rgba(0,0,0,.4)}}
.balon b{{color:#93c5fd;display:block;margin-bottom:4px}}
.balon .kapat{{position:absolute;top:4px;right:8px;cursor:pointer;color:#64748b}}
.balon .kapat:hover{{color:#fff}}
.ara{{display:flex;align-items:center;gap:14px;margin-top:18px}}
.btn{{background:#3b82f6;color:#fff;border:none;padding:10px 22px;border-radius:8px;font-size:15px;cursor:pointer}}
.btn:hover{{background:#60a5fa}}
.btn:disabled{{background:#334155;cursor:default}}
.btn.ikincil{{background:#1e293b;border:1px solid #334155}}
.btn.ikincil:hover{{background:#334155}}
.il{{color:#94a3b8;font-size:14px}}
.progress{{width:min(1100px,94vw);height:6px;background:#1e293b;border-radius:3px;margin-top:14px;overflow:hidden}}
.progress div{{height:100%;background:#3b82f6;width:0%;transition:width .3s}}
.aciklama{{margin-top:14px;max-width:760px;text-align:center;color:#cbd5e1;line-height:1.55;font-size:15px}}
.baslik{{margin-top:10px;font-size:18px;color:#fff;font-weight:600}}
.son{{display:none;text-align:center;padding:60px 20px}}
.son h2{{font-size:28px;margin-bottom:10px;color:#34d399}}
.son p{{color:#94a3b8}}
</style></head><body>
<h1>{html.escape(cfg.get('baslik','Etkilesimli Demo'))}</h1>
<div class="alt">{html.escape(cfg.get('altbaslik',''))}</div>
<div class="sahne" id="sahne">
  <img id="ekran" src="" alt="demo">
</div>
<div class="aciklama">
  <div class="baslik" id="adimBaslik"></div>
  <div id="adimMetin"></div>
</div>
<div class="ara">
  <button class="btn ikincil" id="geri" onclick="git(-1)">&#8592; Onceki</button>
  <span class="il" id="sayac"></span>
  <button class="btn" id="ileri" onclick="git(1)">Sonraki &#8594;</button>
  <button class="btn ikincil" id="tekrar" onclick="git(0)" style="display:none">Bastan</button>
</div>
<div class="progress"><div id="cubuk"></div></div>
<div class="son" id="sonEkran">
  <h2>Demo tamamlandi</h2>
  <p>Istediginiz adimda durabilir veya bastan baslayabilirsiniz.</p>
</div>
<script>
const ADIMLAR = {json.dumps(adimlar_html, ensure_ascii=False)};
let aktif = 0;

function goster(i){{
  if(i < 0 || i >= ADIMLAR.length){{
    document.getElementById('sahne').style.display='none';
    document.getElementById('aciklama').style.display='none';
    document.getElementById('ara').style.display='none';
    document.getElementById('progress').style.display='none';
    document.getElementById('sonEkran').style.display='block';
    document.getElementById('tekrar').style.display='inline-block';
    return;
  }}
  aktif = i;
  const a = ADIMLAR[i];
  document.getElementById('ekran').src = a.img;
  document.getElementById('adimBaslik').textContent = (i+1)+'. '+a.baslik;
  document.getElementById('adimMetin').textContent = a.metin;
  document.getElementById('sayac').textContent = (i+1)+' / '+ADIMLAR.length;
  document.getElementById('cubuk').style.width = ((i+1)/ADIMLAR.length*100)+'%';
  document.getElementById('geri').disabled = (i===0);
  document.getElementById('ileri').disabled = (i===ADIMLAR.length-1);
  document.getElementById('sonEkran').style.display='none';
  document.getElementById('sahne').style.display='block';
  document.getElementById('aciklama').style.display='block';
  document.getElementById('ara').style.display='flex';
  document.getElementById('progress').style.display='block';
  cizHotspotlar(a);
}}

function cizHotspotlar(a){{
  document.querySelectorAll('.hotspot,.balon').forEach(e=>e.remove());
  const sahne = document.getElementById('sahne');
  a.hotspotlar.forEach((h,idx)=>{{
    const el = document.createElement('div');
    el.className='hotspot';
    el.style.left = h.x+'%';
    el.style.top = h.y+'%';
    el.innerHTML = '<div class="nokta">'+(idx+1)+'</div>';
    el.onclick = (ev)=>{{ ev.stopPropagation(); balonAc(sahne,h,el); }};
    sahne.appendChild(el);
  }});
}}

function balonAc(sahne,h,el){{
  document.querySelectorAll('.balon').forEach(e=>e.remove());
  const b = document.createElement('div');
  b.className='balon';
  b.style.left = Math.min(h.x,70)+'%';
  b.style.top = Math.min(h.y+4,80)+'%';
  b.innerHTML = '<span class="kapat" onclick="this.parentElement.remove()">✕</span><b>'+h.etiket+'</b>'+h.metin;
  sahne.appendChild(b);
}}

function git(d){{
  if(aktif===ADIMLAR.length) goster(0);
  else goster(aktif+d);
}}

document.addEventListener('keydown',e=>{{
  if(e.key==='ArrowRight') git(1);
  if(e.key==='ArrowLeft') git(-1);
}});
goster(0);
</script></body></html>"""

    with open(cikti,'w',encoding='utf-8') as f:
        f.write(sayfa)
    print(f"OK -> {cikti} ({len(cfg['adimlar'])} adim, {os.path.getsize(cikti)//1024} KB)")

if __name__=='__main__':
    if len(sys.argv)!=3:
        print("Kullanim: python demo_uret.py <girdi_klasoru> <cikti.html>")
        sys.exit(1)
    uret(sys.argv[1], sys.argv[2])
