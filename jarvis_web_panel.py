# -*- coding: utf-8 -*-
"""
JARVIS-V2 // Iron Man Temalı Web Kontrol Paneli
Tek dosya: Flask sunucusu + gömülü HTML/CSS/JS
Çalıştırma: python jarvis_web_panel.py
Tarayıcı: http://localhost:5000
"""

import os, sys, time, json, threading, webbrowser, traceback
from datetime import datetime

try:
    from flask import Flask, jsonify, request, render_template_string
    import psutil
except ImportError:
    print("[HATA] pip install flask psutil  → çalıştırın.")
    sys.exit(1)

app = Flask(__name__)

# ============================================================
# 1) KÖPRÜ (ADAPTER) — Mevcut JARVIS-V2 command_processor'ı bul
# ============================================================
COMMAND_PROCESSOR = None
_CP_PATH = None

def _load_command_processor():
    global COMMAND_PROCESSOR, _CP_PATH
    adaylar = [
        ("command_processor", None),
        ("modules.command_processor", None),
        ("core.command_processor", None),
        ("jarvis.command_processor", None),
    ]
    for mod, _ in adaylar:
        try:
            m = __import__(mod, fromlist=["*"])
            COMMAND_PROCESSOR = m
            _CP_PATH = mod
            print(f"[JARVIS] command_processor bulundu: {mod}")
            return
        except ImportError:
            continue
    print("[JARVIS] command_processor bulunamadı → simülasyon modu.")

_load_command_processor()

def _call_processor(text):
    """Projedeki fonksiyon isimlerini dene. Bulamazsa simülasyon."""
    if COMMAND_PROCESSOR:
        for fn in ("process_command", "handle_command", "execute", "process",
                   "run", "handle", "respond"):
            if hasattr(COMMAND_PROCESSOR, fn):
                try:
                    r = getattr(COMMAND_PROCESSOR, fn)(text)
                    return str(r) if r is not None else "Komut işlendi (yanıt boş)."
                except Exception as e:
                    return f"İşlemci hatası: {e}"
        return "command_processor'da uygun fonksiyon yok (process_command/handle_command bekleniyor)."
    # simülasyon
    t = text.lower().strip()
    if not t:                                    return "Boş komut."
    if "merhaba" in t or "selam" in t:           return "Merhaba efendim. JARVIS çevrimiçi, sizi dinliyorum."
    if "durum" in t or "status" in t:            return "Sistem stabil. Tüm alt modüller senkron."
    if "saat" in t or "zaman" in t:              return f"Saat: {datetime.now().strftime('%H:%M:%S')}"
    if "log" in t:                               return "Log akışı sağ panelde görüntüleniyor."
    return f"'{text}' komutu alındı. (Simülasyon — gerçek işlemci bağlı değil)"

# ============================================================
# 2) DURUM + LOG
# ============================================================
class State:
    def __init__(self):
        self.logs = []
        self.voice = False
        self.trm = "AKTİF"
        self.dpapi = "GÜVENLİ"
        self.bag = 0
        self._lock = threading.Lock()
    def log(self, msg, lvl="INFO"):
        ts = datetime.now().strftime("%H:%M:%S")
        with self._lock:
            self.logs.append(f"[{ts}] [{lvl}] {msg}")
            if len(self.logs) > 250: self.logs.pop(0)
        print(self.logs[-1])
    def recent(self, n=20):
        with self._lock: return list(self.logs[-n:])

state = State()

# ============================================================
# 3) API
# ============================================================
@app.route("/api/status")
def api_status():
    try:
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent
        disk = psutil.disk_usage("C:" if os.name=="nt" else "/").percent
    except Exception:
        cpu = ram = disk = 0
    return jsonify({
        "cpu": round(cpu,1), "ram": round(ram,1), "disk": round(disk,1),
        "time": datetime.now().strftime("%H:%M:%S"),
        "date": datetime.now().strftime("%d.%m.%Y"),
        "voice": state.voice,
        "trm": state.trm,
        "dpapi": state.dpapi,
        "processor": _CP_PATH or "SIMÜLASYON",
        "logs": state.recent(20),
    })

@app.route("/api/command", methods=["POST"])
def api_command():
    d = request.get_json(silent=True) or {}
    cmd = (d.get("command") or "").strip()
    if not cmd:
        return jsonify({"response":"Boş komut.", "level":"ERROR"}), 400
    state.log(f"Komut → {cmd}", "USER")
    # özel komutlar
    low = cmd.lower()
    if low in ("/ses", "ses aç"): 
        state.voice = True;  state.log("Ses aktif.", "SYS")
        return jsonify({"response":"Ses modülü aktif edildi efendim.", "level":"SUCCESS"})
    if low in ("/sessiz", "ses kapat"):
        state.voice = False; state.log("Ses pasif.", "SYS")
        return jsonify({"response":"Ses modülü pasif edildi.", "level":"SUCCESS"})
    if low in ("/trm", "trm durumu"):
        return jsonify({"response":f"TRM Ekosistemi: {state.trm}. DPAPI Kasa: {state.dpapi}.", "level":"INFO"})

    resp = _call_processor(cmd)
    state.log(f"JARVIS → {resp}", "AI")
    return jsonify({"response": resp, "level":"SUCCESS"})

@app.route("/api/voice_toggle", methods=["POST"])
def api_voice():
    state.voice = not state.voice
    state.log(f"Ses: {'AÇIK' if state.voice else 'KAPALI'}", "SYS")
    return jsonify({"voice": state.voice})

# ============================================================
# 4) HTML/CSS/JS (orijinal tasarıma sadık)
# ============================================================
HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>J.A.R.V.I.S. // KONTROL PANELİ</title>
<style>
:root{
  --void:#05070c; --panel-a:#0a0f18; --panel-b:#141c2b;
  --gold:#e8b64c; --gold-dim:#8a6a26; --gold-glow:rgba(232,182,76,.35);
  --cyan:#39ffe0; --cyan-glow:rgba(57,255,224,.45);
  --text:#eef2f8; --dim:#8492ab;
  --ok:#35d488; --warn:#f0b429; --err:#ff4d5e;
}
*{box-sizing:border-box; margin:0; padding:0;}
html,body{height:100%;}
body{
  color:var(--text);
  font-family:'Segoe UI',system-ui,sans-serif;
  background:
    radial-gradient(circle at 15% 0%, rgba(232,182,76,.08), transparent 40%),
    radial-gradient(circle at 85% 100%, rgba(57,255,224,.06), transparent 40%),
    linear-gradient(160deg,var(--void) 0%, #0b0e16 55%, var(--void) 100%);
  min-height:100vh;
  overflow-x:hidden;
}

/* GRID */
.shell{
  display:grid;
  grid-template-columns: 300px 1fr 320px;
  grid-template-rows: auto auto 1fr auto;
  gap:14px;
  padding:18px;
  max-width:1600px; margin:0 auto;
  min-height:100vh;
}
@media(max-width:1100px){ .shell{grid-template-columns:1fr;} }

/* HEADER */
.hdr{
  grid-column:1/-1;
  display:flex; align-items:center; justify-content:space-between;
  gap:16px; padding:16px 22px;
  border:1px solid rgba(232,182,76,.3);
  border-radius:12px;
  background:linear-gradient(180deg, rgba(20,28,43,.9), rgba(10,15,24,.5));
  box-shadow:inset 0 0 24px rgba(232,182,76,.06), 0 0 20px rgba(0,0,0,.6);
}
.hdr-left{display:flex; align-items:center; gap:14px;}
.reactor{
  width:52px; height:52px; border-radius:50%;
  border:2px solid var(--cyan); position:relative;
  display:flex; align-items:center; justify-content:center;
  box-shadow:0 0 18px var(--cyan-glow), inset 0 0 18px rgba(57,255,224,.2);
  animation:reactorPulse 2.5s ease-in-out infinite;
}
.reactor::before{
  content:''; width:16px; height:16px; border-radius:50%;
  background:var(--cyan);
  box-shadow:0 0 20px var(--cyan), 0 0 40px var(--cyan);
  animation:corePulse 1.5s ease-in-out infinite;
}
.reactor::after{
  content:''; position:absolute; inset:-8px;
  border-radius:50%; border:1px solid rgba(57,255,224,.3);
  animation:ringExp 3s linear infinite;
}
@keyframes reactorPulse{0%,100%{box-shadow:0 0 18px var(--cyan-glow), inset 0 0 18px rgba(57,255,224,.2);} 50%{box-shadow:0 0 32px var(--cyan-glow), inset 0 0 28px rgba(57,255,224,.3);}}
@keyframes corePulse{0%,100%{transform:scale(1);opacity:1;} 50%{transform:scale(.85);opacity:.8;}}
@keyframes ringExp{0%{transform:scale(1);opacity:.6;} 100%{transform:scale(1.45);opacity:0;}}

.hdr-title{
  font-family:Georgia,serif; font-size:20px; font-weight:700;
  letter-spacing:.12em; color:var(--gold);
  text-shadow:0 0 20px var(--gold-glow);
}
.hdr-sub{font-size:11px; color:var(--dim); letter-spacing:.2em; text-transform:uppercase; margin-top:4px;}
.hdr-right{display:flex; align-items:center; gap:10px; flex-wrap:wrap;}
.chip{
  display:flex; align-items:center; gap:8px;
  font-size:11px; letter-spacing:.1em;
  padding:7px 14px; border-radius:20px;
  background:rgba(232,182,76,.06);
  border:1px solid rgba(232,182,76,.28);
  color:var(--gold); font-family:'Consolas',monospace;
}
.chip.live{color:var(--cyan); border-color:rgba(57,255,224,.4); background:rgba(57,255,224,.06);}
.pulse{width:8px;height:8px;border-radius:50%;background:var(--ok);box-shadow:0 0 10px var(--ok);animation:pulseDot 1.5s ease-in-out infinite;}
@keyframes pulseDot{0%,100%{opacity:1;transform:scale(1);}50%{opacity:.4;transform:scale(.75);}}

/* BANNER */
.banner{
  grid-column:1/-1;
  padding:8px 16px; font-size:11px; letter-spacing:.1em;
  text-align:center; text-transform:uppercase;
  font-family:'Consolas',monospace;
  border-radius:8px;
  transition:all .3s;
}
.banner.online{background:rgba(0,255,157,.08); color:var(--ok); border:1px solid rgba(0,255,157,.25);}
.banner.offline{background:rgba(255,45,85,.08); color:var(--err); border:1px solid rgba(255,45,85,.25);}

/* CARD */
.card{
  background:linear-gradient(155deg, rgba(20,28,43,.85), rgba(10,15,24,.95));
  border:1px solid rgba(232,182,76,.18);
  border-radius:14px; padding:18px;
  position:relative; overflow:hidden;
  box-shadow:0 8px 24px rgba(0,0,0,.5), inset 0 1px 0 rgba(232,182,76,.08);
  transition:border-color .3s, box-shadow .3s;
}
.card:hover{border-color:rgba(232,182,76,.5); box-shadow:0 12px 32px rgba(0,0,0,.6), 0 0 25px rgba(232,182,76,.1);}
.card::before{
  content:''; position:absolute; top:0; left:0; right:0; height:2px;
  background:linear-gradient(90deg, transparent, var(--gold), transparent);
  opacity:0; transition:opacity .3s;
}
.card:hover::before{opacity:1;}
.corner{position:absolute;width:12px;height:12px;border-color:var(--gold);opacity:.5;}
.corner.tl{top:6px;left:6px;border-top:2px solid;border-left:2px solid;}
.corner.tr{top:6px;right:6px;border-top:2px solid;border-right:2px solid;}
.corner.bl{bottom:6px;left:6px;border-bottom:2px solid;border-left:2px solid;}
.corner.br{bottom:6px;right:6px;border-bottom:2px solid;border-right:2px solid;}

.card-head{
  display:flex; align-items:center; gap:10px;
  margin-bottom:14px; padding-bottom:10px;
  border-bottom:1px solid rgba(232,182,76,.15);
}
.card-head .icon{font-size:16px; filter:drop-shadow(0 0 6px var(--gold-glow));}
.card-head h3{
  font-family:Georgia,serif; font-size:12px; font-weight:600;
  letter-spacing:.1em; text-transform:uppercase;
  color:var(--gold); text-shadow:0 0 10px var(--gold-glow);
}

/* METRICS */
.metric{margin-bottom:16px;}
.metric-top{display:flex; justify-content:space-between; align-items:baseline; margin-bottom:6px;}
.metric-label{font-size:11px; letter-spacing:.12em; text-transform:uppercase; color:var(--dim);}
.metric-val{font-family:Georgia,serif; font-size:20px; font-weight:700; color:var(--cyan); text-shadow:0 0 12px var(--cyan-glow);}
.track{height:8px; background:rgba(0,0,0,.5); border-radius:4px; overflow:hidden; border:1px solid rgba(232,182,76,.15);}
.fill{height:100%; background:linear-gradient(90deg, var(--gold), var(--cyan)); border-radius:4px; width:0%; transition:width .6s ease; box-shadow:0 0 10px var(--cyan-glow);}

/* TIME */
.time-big{font-family:Georgia,serif; font-size:32px; font-weight:700; text-align:center; color:var(--cyan); text-shadow:0 0 15px var(--cyan-glow); letter-spacing:.05em;}
.time-date{text-align:center; font-size:11px; color:var(--dim); letter-spacing:.15em; margin-top:4px;}

/* BADGES */
.badge-row{display:flex; align-items:center; justify-content:space-between; padding:10px 12px; margin-bottom:8px; border-radius:8px; background:rgba(232,182,76,.03); border:1px solid rgba(232,182,76,.15); font-size:12px;}
.badge-row .lbl{color:var(--dim); letter-spacing:.05em; font-size:11px; text-transform:uppercase;}
.badge{font-size:10px; padding:4px 10px; border-radius:12px; font-weight:700; letter-spacing:.08em; font-family:'Consolas',monospace;}
.b-ok{background:rgba(53,212,136,.15); color:var(--ok); border:1px solid rgba(53,212,136,.4);}
.b-err{background:rgba(255,77,94,.15); color:var(--err); border:1px solid rgba(255,77,94,.4);}
.b-warn{background:rgba(240,180,41,.15); color:var(--warn); border:1px solid rgba(240,180,41,.4);}
.b-neon{background:rgba(57,255,224,.15); color:var(--cyan); border:1px solid rgba(57,255,224,.4);}

/* TERMINAL */
.terminal{
  height:100%;
  min-height:300px;
  max-height:calc(100vh - 380px);
  overflow-y:auto;
  padding:14px;
  font-family:'Consolas','Courier New',monospace;
  font-size:12px; line-height:1.55;
  background:#02060a;
  border:1px solid rgba(232,182,76,.2);
  border-radius:10px;
  box-shadow:inset 0 0 30px rgba(57,255,224,.04);
  color:#b8e8ea;
}
.tl{margin-bottom:4px; padding-left:8px; border-left:2px solid transparent; word-break:break-word;}
.tl.USER{border-color:var(--gold); color:#ffd88a;}
.tl.AI{border-color:var(--cyan); color:var(--cyan); font-weight:600;}
.tl.SYS{border-color:var(--dim); color:#9aa8bd; font-style:italic;}
.tl.ERROR{border-color:var(--err); color:#ff8a95;}

/* INPUT */
.cmd-bar{
  grid-column:1/-1;
  display:flex; gap:10px; align-items:center;
  padding:12px;
  background:linear-gradient(180deg, rgba(10,15,24,.9), rgba(2,6,10,.95));
  border:1px solid rgba(232,182,76,.35);
  border-radius:12px;
  box-shadow:0 0 20px rgba(232,182,76,.12);
}
.cmd-input{
  flex:1;
  background:rgba(232,182,76,.04);
  border:1px solid rgba(232,182,76,.3);
  color:var(--text);
  padding:12px 16px;
  border-radius:24px;
  font-family:'Consolas',monospace;
  font-size:13px;
  outline:none;
  transition:all .2s;
  letter-spacing:.02em;
}
.cmd-input::placeholder{color:rgba(132,146,171,.7);}
.cmd-input:focus{border-color:var(--cyan); box-shadow:0 0 16px var(--cyan-glow), inset 0 0 8px rgba(57,255,224,.08);}
.btn{
  background:linear-gradient(90deg, var(--gold), #b8933a);
  color:#1a1206; border:none;
  padding:12px 22px; border-radius:24px;
  font-weight:800; font-size:12px;
  cursor:pointer; letter-spacing:.08em;
  box-shadow:0 0 12px var(--gold-glow);
  transition:all .2s;
  font-family:'Consolas',monospace;
}
.btn:hover{box-shadow:0 0 22px var(--gold-glow);}
.btn:active{transform:scale(.97);}
.btn-mic{
  background:rgba(255,45,85,.12);
  border:1px solid rgba(255,45,85,.4);
  color:#ff8a95;
  padding:12px 16px;
  border-radius:24px;
  font-size:15px;
  cursor:pointer;
  transition:all .2s;
  min-width:48px;
}
.btn-mic:hover{background:rgba(255,45,85,.25);}
.btn-mic.listening{
  background:rgba(255,45,85,.35);
  border-color:var(--err);
  color:#fff;
  animation:micPulse 1s ease-in-out infinite;
  box-shadow:0 0 24px rgba(255,45,85,.7);
}
@keyframes micPulse{0%,100%{box-shadow:0 0 12px rgba(255,45,85,.5);}50%{box-shadow:0 0 32px rgba(255,45,85,.9);}}

/* LEFT PANEL */
.left-panel{display:flex; flex-direction:column; gap:14px;}
/* CENTER */
.center-panel{display:flex; flex-direction:column; gap:14px; min-height:0;}
/* RIGHT */
.right-panel{display:flex; flex-direction:column; gap:14px;}

/* VOICE BUTTONS in badges */
.voice-btn{
  width:100%;
  margin-top:8px;
  background:transparent;
  border:1px solid rgba(232,182,76,.4);
  color:var(--gold);
  padding:9px 12px;
  border-radius:8px;
  font-family:'Consolas',monospace;
  font-size:11px;
  font-weight:700;
  letter-spacing:.1em;
  cursor:pointer;
  transition:all .2s;
}
.voice-btn:hover{background:rgba(232,182,76,.15); box-shadow:0 0 12px var(--gold-glow);}
.voice-btn.on{background:rgba(57,255,224,.15); color:var(--cyan); border-color:rgba(57,255,224,.5);}

/* LEGEND */
.legend{
  grid-column:1/-1;
  padding:14px 18px;
  background:rgba(232,182,76,.03);
  border:1px solid rgba(232,182,76,.15);
  border-radius:12px;
  font-size:12px;
  line-height:1.6;
}
.legend h4{margin-bottom:8px; font-size:13px; color:var(--gold); letter-spacing:.08em;}
.legend dl{display:grid; grid-template-columns:auto 1fr; gap:6px 16px;}
.legend dt{color:var(--cyan); font-weight:600; font-family:'Consolas',monospace; font-size:11px;}
.legend dd{color:var(--dim);}

/* TOAST */
.toast-wrap{position:fixed; bottom:20px; right:20px; display:flex; flex-direction:column; gap:8px; z-index:9999; max-width:360px;}
.toast{background:#0f1724; border-left:3px solid var(--cyan); padding:10px 14px; border-radius:8px; font-size:12px; box-shadow:0 8px 20px rgba(0,0,0,.7); animation:slide .3s ease; color:var(--text);}
.toast.err{border-left-color:var(--err);}
.toast.ok{border-left-color:var(--ok);}
@keyframes slide{from{transform:translateX(30px);opacity:0;}to{transform:translateX(0);opacity:1;}}

/* scrollbar */
::-webkit-scrollbar{width:8px; height:8px;}
::-webkit-scrollbar-track{background:rgba(0,0,0,.4);}
::-webkit-scrollbar-thumb{background:rgba(232,182,76,.4); border-radius:4px;}
::-webkit-scrollbar-thumb:hover{background:var(--gold);}
</style>
</head>
<body>

<div class="shell">

  <!-- HEADER -->
  <div class="hdr">
    <div class="hdr-left">
      <div class="reactor"></div>
      <div>
        <div class="hdr-title">J.A.R.V.I.S. // V2 KONTROL PANELİ</div>
        <div class="hdr-sub">Iron Man Interface · localhost:5000 · <span id="processorName">—</span></div>
      </div>
    </div>
    <div class="hdr-right">
      <div class="chip live"><span class="pulse"></span><span id="liveLabel">CANLI</span></div>
      <div class="chip"><span>⚡</span><span id="clock">--:--:--</span></div>
    </div>
  </div>

  <!-- BANNER -->
  <div class="banner online" id="banner">SİSTEM BAĞLANTISI KURULUYOR...</div>

  <!-- LEFT: METRİKLER + BADGE -->
  <div class="left-panel">
    <div class="card">
      <div class="corner tl"></div><div class="corner br"></div>
      <div class="card-head"><span class="icon">⚙️</span><h3>Sistem Kaynakları</h3></div>

      <div class="metric">
        <div class="metric-top"><span class="metric-label">CPU</span><span class="metric-val" id="cpu-v">0%</span></div>
        <div class="track"><div class="fill" id="cpu-b"></div></div>
      </div>
      <div class="metric">
        <div class="metric-top"><span class="metric-label">RAM</span><span class="metric-val" id="ram-v">0%</span></div>
        <div class="track"><div class="fill" id="ram-b"></div></div>
      </div>
      <div class="metric" style="margin-bottom:0;">
        <div class="metric-top"><span class="metric-label">DEPOLAMA</span><span class="metric-val" id="disk-v">0%</span></div>
        <div class="track"><div class="fill" id="disk-b"></div></div>
      </div>
    </div>

    <div class="card">
      <div class="corner tl"></div><div class="corner br"></div>
      <div class="card-head"><span class="icon">🕐</span><h3>Sistem Zamanı</h3></div>
      <div class="time-big" id="bigClock">00:00:00</div>
      <div class="time-date" id="bigDate">—</div>
    </div>

    <div class="card">
      <div class="corner tl"></div><div class="corner br"></div>
      <div class="card-head"><span class="icon">🛡️</span><h3>Durum Rozetleri</h3></div>
      <div class="badge-row">
        <span class="lbl">Ses Durumu</span>
        <span class="badge b-err" id="badge-voice">KAPALI</span>
      </div>
      <div class="badge-row">
        <span class="lbl">TRM Ekosistemi</span>
        <span class="badge b-ok" id="badge-trm">AKTİF</span>
      </div>
      <div class="badge-row" style="margin-bottom:12px;">
        <span class="lbl">DPAPI Kasa</span>
        <span class="badge b-neon" id="badge-dpapi">GÜVENLİ</span>
      </div>
      <button class="voice-btn" id="voiceBtn" onclick="toggleVoice()">🔊 SES MODÜLÜNÜ AÇ</button>
    </div>
  </div>

  <!-- CENTER: TERMİNAL -->
  <div class="center-panel">
    <div class="card" style="flex:1; display:flex; flex-direction:column; min-height:0;">
      <div class="corner tl"></div><div class="corner tr"></div>
      <div class="corner bl"></div><div class="corner br"></div>
      <div class="card-head">
        <span class="icon">💻</span>
        <h3>JARVIS Canlı Yanıt &amp; Log Akışı</h3>
      </div>
      <div class="terminal" id="terminal">
        <div class="tl SYS">[SYS] JARVIS arayüzü başlatıldı. Komutlarınız bekleniyor efendim...</div>
      </div>
    </div>
  </div>

  <!-- RIGHT: MENÜ (bilgi) -->
  <div class="right-panel">
    <div class="card">
      <div class="corner tl"></div><div class="corner br"></div>
      <div class="card-head"><span class="icon">📋</span><h3>Hızlı Komutlar</h3></div>
      <div style="display:flex; flex-direction:column; gap:8px;">
        <button class="voice-btn" onclick="quickCmd('merhaba')">👋 Merhaba JARVIS</button>
        <button class="voice-btn" onclick="quickCmd('durum')">📊 Sistem Durumu</button>
        <button class="voice-btn" onclick="quickCmd('zaman')">🕐 Saat Bilgisi</button>
        <button class="voice-btn" onclick="quickCmd('log')">📜 Log Akışı</button>
        <button class="voice-btn" onclick="quickCmd('/trm')">🌐 TRM Durumu</button>
      </div>
    </div>

    <div class="card" style="flex:1;">
      <div class="corner tl"></div><div class="corner br"></div>
      <div class="card-head"><span class="icon">🧬</span><h3>Sistem Bilgisi</h3></div>
      <div style="font-size:11px; line-height:1.9; font-family:'Consolas',monospace; color:var(--dim);">
        <div><span style="color:var(--gold);">PORT</span> : 5000</div>
        <div><span style="color:var(--gold);">API</span> &nbsp;: /api/status</div>
        <div><span style="color:var(--gold);">CMD</span> &nbsp;: /api/command</div>
        <div><span style="color:var(--gold);">VOICE</span>: /api/voice_toggle</div>
        <div style="margin-top:10px; padding-top:10px; border-top:1px dashed rgba(232,182,76,.2);">
          <span style="color:var(--cyan);">İşlemci:</span> <span id="procInfo">—</span>
        </div>
      </div>
    </div>
  </div>

  <!-- CMD BAR -->
  <div class="cmd-bar">
    <input type="text" id="cmdInput" class="cmd-input" placeholder="JARVIS'e komut yazın... (örn: merhaba, durum, zaman, /ses)" autocomplete="off">
    <button class="btn-mic" id="micBtn" title="Sesli Komut">🎤</button>
    <button class="btn" onclick="sendCmd()">📨 GÖNDER</button>
  </div>

  <!-- LEGEND -->
  <div class="legend">
    <h4>📋 Panel Kullanım Kılavuzu</h4>
    <dl>
      <dt>⚙️ Sistem Kaynakları</dt><dd>CPU, RAM ve depolama kullanımını canlı gösterir.</dd>
      <dt>🕐 Sistem Zamanı</dt><dd>Anlık saat ve tarih bilgisi (her saniye güncellenir).</dd>
      <dt>💻 Canlı Log</dt><dd>JARVIS'in yanıtları ve sistem logları akar.</dd>
      <dt>🎤 Sesli Komut</dt><dd>Mikrofonla konuşarak komut gönderin (Chrome önerilir).</dd>
      <dt>/ses · /sessiz</dt><dd>Ses modülünü aç/kapat.</dd>
      <dt>/trm</dt><dd>TRM Ekosistemi ve DPAPI kasa durumunu gösterir.</dd>
    </dl>
  </div>

</div>

<div class="toast-wrap" id="toastWrap"></div>

<script>
// ---------- JARVIS FRONTEND ----------
let voiceOn = false;

function toast(msg, type='ok'){
  const w = document.getElementById('toastWrap');
  const el = document.createElement('div');
  el.className = 'toast ' + (type==='err'?'err':'ok');
  el.textContent = msg;
  w.appendChild(el);
  setTimeout(()=>el.remove(), 4000);
}

function addLog(msg, type='SYS'){
  const term = document.getElementById('terminal');
  const div = document.createElement('div');
  div.className = 'tl ' + type;
  div.textContent = msg;
  term.appendChild(div);
  term.scrollTop = term.scrollHeight;
  while(term.children.length > 100) term.removeChild(term.firstChild);
}

async function sendCmd(){
  const inp = document.getElementById('cmdInput');
  const cmd = inp.value.trim();
  if(!cmd) return;
  inp.value = '';
  addLog(`[KULLANICI] ${cmd}`, 'USER');
  try{
    const res = await fetch('/api/command', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({command: cmd})
    });
    const data = await res.json();
    addLog(`[JARVIS] ${data.response}`, data.level==='ERROR'?'ERROR':(data.level==='USER'?'USER':'AI'));
    if(voiceOn && 'speechSynthesis' in window){
      const u = new SpeechSynthesisUtterance(data.response);
      u.lang = 'tr-TR'; u.rate = 0.95;
      window.speechSynthesis.speak(u);
    }
  } catch(e){
    addLog(`[HATA] Bağlantı: ${e.message}`, 'ERROR');
    toast('Bağlantı hatası','err');
  }
}

function quickCmd(t){
  document.getElementById('cmdInput').value = t;
  sendCmd();
}

document.getElementById('cmdInput').addEventListener('keydown', e => {
  if(e.key === 'Enter'){ e.preventDefault(); sendCmd(); }
});

async function toggleVoice(){
  try{
    const res = await fetch('/api/voice_toggle', {method:'POST'});
    const data = await res.json();
    voiceOn = data.voice;
    updateVoiceBadge();
    toast(voiceOn ? 'Ses aktif' : 'Ses kapalı');
    addLog(`[SYS] Ses modülü: ${voiceOn ? 'AÇIK' : 'KAPALI'}`, 'SYS');
    if(voiceOn && 'speechSynthesis' in window){
      const u = new SpeechSynthesisUtterance('Ses modülü aktif edildi efendim.');
      u.lang = 'tr-TR'; window.speechSynthesis.speak(u);
    }
  } catch(e){ toast('Ses değiştirilemedi','err'); }
}

function updateVoiceBadge(){
  const b = document.getElementById('badge-voice');
  const btn = document.getElementById('voiceBtn');
  if(voiceOn){
    b.textContent = 'AÇIK'; b.className = 'badge b-ok';
    btn.textContent = '🔇 SES MODÜLÜNÜ KAPAT';
    btn.classList.add('on');
  } else {
    b.textContent = 'KAPALI'; b.className = 'badge b-err';
    btn.textContent = '🔊 SES MODÜLÜNÜ AÇ';
    btn.classList.remove('on');
  }
}

// ---------- DURUM POLLING ----------
async function pollStatus(){
  try{
    const res = await fetch('/api/status');
    const d = await res.json();
    // metrikler
    document.getElementById('cpu-v').textContent = d.cpu + '%';
    document.getElementById('cpu-b').style.width = d.cpu + '%';
    document.getElementById('ram-v').textContent = d.ram + '%';
    document.getElementById('ram-b').style.width = d.ram + '%';
    document.getElementById('disk-v').textContent = d.disk + '%';
    document.getElementById('disk-b').style.width = d.disk + '%';
    // saat
    document.getElementById('clock').textContent = d.time;
    document.getElementById('bigClock').textContent = d.time;
    document.getElementById('bigDate').textContent = d.date;
    // rozetler
    voiceOn = d.voice; updateVoiceBadge();
    document.getElementById('badge-trm').textContent = d.trm;
    document.getElementById('badge-dpapi').textContent = d.dpapi;
    document.getElementById('processorName').textContent = 'İşlemci: ' + d.processor;
    document.getElementById('procInfo').textContent = d.processor;
    // banner
    const b = document.getElementById('banner');
    b.className = 'banner online';
    b.textContent = 'SİSTEM BAĞLANTISI AKTİF · ' + d.date + ' ' + d.time;
  } catch(e){
    const b = document.getElementById('banner');
    b.className = 'banner offline';
    b.textContent = 'BACKEND BAĞLANTISI KESİLDİ · YENİDEN DENENİYOR...';
  }
}

// ---------- SPEECH RECOGNITION ----------
let recog = null, listening = false;
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if(SR){
  recog = new SR();
  recog.lang = 'tr-TR';
  recog.continuous = false;
  recog.interimResults = false;
  recog.onstart = () => { listening = true; document.getElementById('micBtn').classList.add('listening'); };
  recog.onend   = () => { listening = false; document.getElementById('micBtn').classList.remove('listening'); };
  recog.onerror = (e) => { toast('Ses hatası: ' + e.error, 'err'); listening = false; document.getElementById('micBtn').classList.remove('listening'); };
  recog.onresult = (ev) => {
    const txt = ev.results[0][0].transcript;
    document.getElementById('cmdInput').value = txt;
    sendCmd();
  };
}
document.getElementById('micBtn').addEventListener('click', () => {
  if(!recog){ toast('Tarayıcı ses tanımayı desteklemiyor','err'); return; }
  if(listening){ try{recog.stop();}catch(e){} }
  else{ try{recog.start();}catch(e){} }
});

// ---------- BAŞLAT ----------
addLog('[SYS] Arayüz hazır. Komutlarınızı bekliyorum efendim.', 'AI');
pollStatus();
setInterval(pollStatus, 1500);
toast('JARVIS kontrol paneli çevrimiçi');
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

# ============================================================
# 5) BAŞLATMA
# ============================================================
def _open():
    time.sleep(1.5)
    url = "http://localhost:5000"
    print(f"\n{'='*60}\n JARVIS-V2 Web Kontrol Paneli\n Adres: {url}\n İşlemci: {_CP_PATH or 'SIMÜLASYON'}\n{'='*60}\n")
    try: webbrowser.open(url)
    except Exception: pass

if __name__ == "__main__":
    state.log("JARVIS-V2 Web Paneli başlatılıyor...", "SYS")
    threading.Thread(target=_open, daemon=True).start()
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)