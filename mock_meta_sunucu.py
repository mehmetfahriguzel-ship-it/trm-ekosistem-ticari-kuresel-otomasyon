#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yerel Meta Cloud API mock sunucusu (yalnızca test; dış ağ yok).

POST /{surum}/{phone_number_id}/messages -> 200 + temsili wamid yanıtı.
GET  /{surum}/{waba_id}/message_templates -> 200 + boş liste.
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
MESAJ_YOLU = re.compile(r"^/v\d+\.\d+/[^/]+/messages$")
SABLON_YOLU = re.compile(r"^/v\d+\.\d+/[^/]+/message_templates$")
SOSYAL_YOLU = re.compile(r"^/v\d+\.\d+/[^/]+/(media|media_publish|photos|feed)$")


class MockMetaHandler(BaseHTTPRequestHandler):
    def _json_yanit(self, kod, govde):
        paket = json.dumps(govde, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(paket)))
        self.end_headers()
        self.wfile.write(paket)

    def do_POST(self):
        uzunluk = int(self.headers.get("Content-Length") or 0)
        ham = self.rfile.read(uzunluk) if uzunluk else b"{}"
        try:
            govde = json.loads(ham.decode("utf-8"))
        except ValueError:
            govde = {}
        if SOSYAL_YOLU.match(self.path):
            uc = self.path.rsplit("/", 1)[-1]
            print(f"[MOCK] POST {self.path} (sosyal pilot, uc={uc})", flush=True)
            self._json_yanit(200, {"id": f"mock_{uc}_gonderi_001"})
            return
        if not MESAJ_YOLU.match(self.path):
            self._json_yanit(404, {"error": {"code": 100, "message": "bilinmeyen uc"}})
            return
        alici = str(govde.get("to", ""))
        print(f"[MOCK] POST {self.path} alici_uzunluk={len(alici)} "
              f"sablon={govde.get('template', {}).get('name', '')}", flush=True)
        self._json_yanit(200, {
            "messaging_product": "whatsapp",
            "contacts": [{"input": alici, "wa_id": alici}],
            "messages": [{"id": "wamid.HBgLMU9DS1RFU1QxMjM0NRgSQUJDREVG",
                          "message_status": "accepted"}]})

    def do_GET(self):
        if SABLON_YOLU.match(self.path):
            self._json_yanit(200, {"data": []})
        else:
            self._json_yanit(404, {"error": {"code": 100, "message": "bilinmeyen uc"}})

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    sunucu = HTTPServer(("127.0.0.1", PORT), MockMetaHandler)
    print(f"[MOCK] Meta Cloud API mock http://127.0.0.1:{PORT} hazir", flush=True)
    sunucu.serve_forever()