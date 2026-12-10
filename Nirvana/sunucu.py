"""
Sunucu (HTTP ↔ Python Nirvana Motoru Köprüsü)
HTML paneldeki buton tetiklemelerini alır, Python motorunu çalıştırır ve JSON döner.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass
import os
import json
import threading
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PANEL_HTML = os.path.join(BASE_DIR, "Bio Rezonans Frekans Düzenleyici Cihaz Paneli.html")
PORT = 8787

_engine = None
_lock = threading.Lock()

def get_engine():
    global _engine
    if _engine is None:
        from nirvana_motoru import NirvanaEngine
        _engine = NirvanaEngine()
    return _engine

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self, path):
        try:
            with open(path, "rb") as fh:
                body = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except FileNotFoundError:
            self._json({"hata": "Panel dosyasi bulunamadi"}, 404)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            self._html(PANEL_HTML)
        elif u.path == "/api/health":
            self._json({
                "durum": "cevrimici",
                "motor": "NirvanaEngine",
                "organ_sayisi": len(get_engine().matrix.organs),
                "patojen_sayisi": len(get_engine().db.patogen_map) if get_engine().db else 0
            })
        elif u.path == "/api/reports":
            d = get_engine().report_dir
            files = sorted(f for f in os.listdir(d) if f.endswith(".txt"))
            self._json({"rapor_dizini": d, "dosyalar": files})
        elif u.path == "/api/report":
            name = unquote(parse_qs(u.query).get("name", [""])[0])
            name = os.path.basename(name)
            p = os.path.join(get_engine().report_dir, name)
            if os.path.isfile(p):
                with open(p, encoding="utf-8") as fh:
                    self._json({"dosya": name, "icerik": fh.read()})
            else:
                self._json({"hata": "dosya yok"}, 404)
        else:
            self._json({"hata": "bilinmeyen yol"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/api/scan":
            with _lock:
                r = get_engine().scan_all(layers=1)
            self._json(r)
        elif u.path == "/api/nirvana":
            with _lock:
                katmanlar = []
                engine = get_engine()
                for L in (1, 2, 3):
                    katmanlar.append(engine.scan_all(layers=L))
                birlesik = katmanlar[-1]
                birlesik["toplam_anomali"] = sum(k["toplam_anomali"] for k in katmanlar)
                birlesik["katman"] = 3
                birlesik["katman_ozet"] = [{"katman": k["katman"], "anomali": k["toplam_anomali"]} for k in katmanlar]
            self._json(birlesik)
        elif u.path == "/api/inversion":
            with _lock:
                engine = get_engine()
                import random
                frekans = round(random.uniform(4.0, 15.0), 2)
                residual = engine.trigger_phase_inversion(frekans)
            self._json({
                "durum": "TERS FAZ GONDERILDI",
                "frekans_hz": frekans,
                "artik_rms": round(residual, 4),
                "komut": f"FREQ:{frekans:.6f};PHASE:0.500000;ACTION:START"
            })
        else:
            self._json({"hata": "bilinmeyen yol"}, 404)

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"✨ BioAura 3X Nirvana Sunucusu Aktif: http://localhost:{PORT}")
    threading.Timer(1.0, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSunucu kapatıldı.")