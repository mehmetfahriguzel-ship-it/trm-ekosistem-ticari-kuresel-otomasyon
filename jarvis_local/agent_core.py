"""agent_core.py - jarvis_local core (Turkish intent engine + local pyttsx3 voice).

Deliberately light: Python standard library only, plus an optional ``pyttsx3``
import. If the voice engine is missing or has no audio device, the assistant
falls back to printing instead of crashing. No network access, no microphone,
no third-party SDK.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

from bridge import Bridge, BridgeError

TR_WEEKDAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
TR_MONTHS = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]

# Patterns run against ASCII-folded text (see normalize_tr), so every literal
# here is ASCII-only: writing "görüntüsü" in a pattern could never match.
_TR_LOWER = str.maketrans(
    "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZQWX", "abcçdefgğhıijklmnoöprsştuüvyzqwx"
)
_TR_FOLD = str.maketrans({
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "İ": "i",
    "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
    "â": "a", "î": "i", "û": "u", "’": "'",
})


def normalize_tr(text):
    """Fold Turkish letters to ASCII so regexes stay spelling-variant agnostic."""
    return str(text).translate(_TR_LOWER).translate(_TR_FOLD)


def format_time_tr(moment=None):
    moment = moment or datetime.now()
    return moment.strftime("%H:%M")


def format_date_tr(moment=None):
    moment = moment or datetime.now()
    return "{} {} {}, {}".format(
        moment.day, TR_MONTHS[moment.month - 1], moment.year, TR_WEEKDAYS[moment.weekday()]
    )


def greeting_for_hour(moment=None):
    hour = (moment or datetime.now()).hour
    if 5 <= hour < 12:
        return "Günaydın"
    if 12 <= hour < 17:
        return "İyi günler"
    if 17 <= hour < 22:
        return "İyi akşamlar"
    return "İyi geceler"


# ---------------------------------------------------------------------- voice


class LocalVoice:
    """Thin pyttsx3 wrapper that never makes the assistant unusable."""

    def __init__(self, config, enabled=None):
        voice = (config.get("voice") or {})
        self.cfg = voice
        self.enabled = voice.get("enabled", True) if enabled is None else enabled
        self.fallback = voice.get("fallback", "print")
        self.engine = None
        self.available = False
        self.turkish_voice = False
        self.reason = "ses motoru kapali"
        self.spoken = []
        self._init_engine()

    def _init_engine(self):
        if not self.enabled:
            return
        try:
            import pyttsx3
        except Exception as exc:  # missing dependency or broken binary wheel
            self.reason = "pyttsx3 bulunamadi ({})".format(exc.__class__.__name__)
            return
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", int(self.cfg.get("tts_rate", 175)))
            engine.setProperty("volume", max(0.0, min(1.0, float(self.cfg.get("tts_volume", 0.9)))))
            self.engine = engine
            self.available = True
            self.reason = ""
            wanted = str(self.cfg.get("tts_voice", "default"))
            if wanted and wanted != "default":
                self._set_voice(wanted)
            else:
                self.turkish_voice = self._select_turkish_voice()
        except Exception as exc:
            self.engine = None
            self.available = False
            self.reason = "ses motoru baslatilamadi ({})".format(exc.__class__.__name__)

    def _voices(self):
        try:
            return list(self.engine.getProperty("voices") or [])
        except Exception:
            return []

    def _set_voice(self, wanted):
        for voice in self._voices():
            identity = "{} {}".format(voice.id, voice.name).lower()
            if wanted.lower() in identity:
                self.engine.setProperty("voice", voice.id)
                return True
        return False

    def _select_turkish_voice(self):
        language = str(self.cfg.get("language", "tr-TR")).lower()
        if not language.startswith("tr"):
            return False
        for voice in self._voices():
            identity = "{} {}".format(voice.id, voice.name).lower()
            if "tr-tr" in identity or "turkish" in identity or "turk" in identity:
                self.engine.setProperty("voice", voice.id)
                return True
        return False

    def set_enabled(self, flag):
        self.enabled = bool(flag)
        if self.enabled and not self.available:
            self._init_engine()
        if not self.enabled:
            self.available = False

    def speak(self, text):
        """Speak via pyttsx3; silently fall back to stdout when unavailable."""
        text = str(text or "").strip()
        if not text:
            return False
        self.spoken.append(text)
        if self.available and self.engine:
            try:
                self.engine.say(text)
                self.engine.runAndWait()
                return True
            except Exception as exc:
                self.available = False
                self.reason = "konustirma hatasi ({})".format(exc.__class__.__name__)
        if self.fallback == "print":
            sys.stdout.write("[ses] " + text + "\n")
            sys.stdout.flush()
        return False

    def status(self):
        return {
            "enabled": self.enabled,
            "engine_available": self.available,
            "turkish_voice": self.turkish_voice,
            "fallback": self.fallback if self.enabled else "off",
            "reason": self.reason,
            "voices": [v.name for v in self._voices()] if self.available else [],
        }


# --------------------------------------------------------------------- intents

# Ties on confidence resolve in this order: precise queries beat the catch-all
# "X calistir" / "X bul" verbs.
_INTENT_PRIORITY = [
    "exit", "selftest", "help", "status", "time", "date", "thanks", "greeting",
    "project_info", "list_scripts", "list_databases", "list_data", "db_report", "db_count",
    "search_files", "run_script", "voice_on", "voice_off",
]


class IntentEngine:
    def __init__(self):
        self.patterns = self._build()

    def _build(self):
        C = re.compile
        return {
            "exit": [
                (C(r"\b(?:cikis(?:\s+yap)?|ayril|veda\s+et|kapan|kapat\s+kendini)\b", re.I), {}),
                (C(r"\b(?:exit|quit|goodbye|bye)\b", re.I), {}),
            ],
            "greeting": [
                (C(r"\b(?:merhaba|selam(?:un)?|gunaydin|iyi\s+(?:aksamlar|gunler|geceler)|hey)\b", re.I), {}),
                (C(r"\b(?:hello|hi)\b", re.I), {}),
            ],
            "thanks": [
                (C(r"\b(?:tesekkurler|tesekkur\s+ederim|sag\s+ol(?:an)?|eyvallah)\b", re.I), {}),
                (C(r"\b(?:thank\s+you|thanks)\b", re.I), {}),
            ],
            "help": [
                (C(r"\b(?:yardim(?:i|im)?|komut(?:lar|lari|listesi)?|neler\s+yapabilirsin|ne\s+yapabilirsin)\b", re.I), {}),
                (C(r"\b(?:help|commands|capabilities)\b", re.I), {}),
            ],
            "status": [
                (C(r"\b(?:durum(?:un)?|nasilsin|calisiyor\s+musun|burada\s+misin|sistem\s+durum)\b", re.I), {}),
                (C(r"\b(?:status|are\s+you\s+(?:there|online))\b", re.I), {}),
            ],
            "time": [
                (C(r"\bsaat\s*(?:kac|nedir|goster)?\b", re.I), {}),
                (C(r"\bkac\s+saat\b", re.I), {}),
                (C(r"\bwhat.?s\s+the\s+time\b|\bcurrent\s+time\b", re.I), {}),
            ],
            "date": [
                (C(r"\btarih(?:i|iniz)?\s+(?:nedir|kac|hangi|soyle|goster)\b", re.I), {}),
                (C(r"\bbugun\s+hangi\s+gun\b|\bhangi\s+guneyiz\b|\bbugunku\s+tarih\b", re.I), {}),
                (C(r"\bwhat.?s\s+the\s+date\b|\btoday.?s\s+date\b", re.I), {}),
            ],
            "selftest": [
                (C(r"\b(?:kendi\s+)?(?:test\s+et|selftest|test\s+uygula|kontrol\s+et|saglik\s+kontrol)\b", re.I), {}),
                (C(r"\brun\s+selftest\b|\bself\s*test\b", re.I), {}),
            ],
            "project_info": [
                (C(r"\b(?:proje|depoyla|calisma\s+klasoru)(?:nin|nun)?\s+(?:ozeti|bilgi|durumu|neler\s+var|buyukluk)\b", re.I), {}),
                (C(r"\b(?:projeyi\s+tanima|proje\s+tanima|koken\s+klasor)\b", re.I), {}),
                (C(r"\bproject\s+(?:info|summary|overview)\b", re.I), {}),
            ],
            "list_scripts": [
                (C(r"\b(?:script\w*|betik\w*|kod\w*)(?:\s+(?:listele\w*|goster\w*|say|neler\w*|nedir\w*))?\b", re.I), {}),
                (C(r"\b(?:listele|goster)\s+(?:tum\s+)?(?:script\w*|betik\w*)\b", re.I), {}),
                (C(r"\b(?:list|show)\s+(?:the\s+|all\s+)?scripts?\b", re.I), {}),
            ],
            "list_databases": [
                # Turkish agglutination ("veritabanlarini", "dbleri") breaks \b after a
                # fixed stem, so the noun stem takes an open \w* suffix.
                (C(r"\b(?:veritaban\w*|db\w*|sqlite\w*)"
                   r"(?:\s+(?:listele|goster|say|neler\w*|var\s+mi\w*|hangi\w*|nedir\w*))?\b", re.I), {}),
                (C(r"\b(?:list|show)\s+(?:the\s+)?databases?\b", re.I), {}),
            ],
            "list_data": [
                (C(r"\b(?:veri\w*\s+)?(?:dosya\w*|veri\w*)\s+(?:listele|goster|neler\w*|var\s+mi)\b", re.I), {}),
                (C(r"\b(?:json|csv|xlsx|xls|excel|toml|ya?ml)\w*(?:\s+(?:dosya\w*))?(?:\s+(?:listele|goster))?\b", re.I), {}),
                (C(r"\b(?:data|config)\s+(?:files?|list)\b", re.I), {}),
            ],
            "db_report": [
                (C(r"\b(?:tablo\w*|sema\w*)(?:\s+(?:goster|listele|nedir|var|rapor|incele|say))?\b", re.I), {}),
                (C(r"\b(?:veritabani|veritabanini|db)\s+(?:ozet\w*|rapor\w*|incele\w*|kontrol\w*)\b", re.I), {}),
                (C(r"\b(?:database|db)\s+(?:report|schema|summary)\b", re.I), {}),
            ],
            "db_count": [
                (C(r"\b(.+?)\s+(?:kayit\s+sayisi|satir\s+sayisi)\b", re.I), {"query_group": 1}),
                (C(r"\bkac\s+kayit\b|\bkac\s+satir\b", re.I), {}),
                (C(r"\bsay\s+records\b|\brecord\s+count\b|\brow\s+count\b", re.I), {}),
            ],
            "search_files": [
                (C(r"\b(.+?)\s+(?:dosya|klasor|belge|file|folder)\w*\s*(?:bul|ara|goster|listele)\b", re.I), {"query_group": 1}),
                (C(r"\b(?:bul|ara)\s+(.+)", re.I), {"query_group": 1}),
                (C(r"\b(?:find|search)\s+(?:for\s+)?(?:the\s+)?(.+)", re.I), {"query_group": 1}),
                (C(r"\b(.+?)\s+(?:nerede)\b", re.I), {"query_group": 1}),
            ],
            "voice_on": [
                (C(r"\b(?:sesi\s+ac|konusmaya\s+basla|sesli\s+mod)\b", re.I), {}),
                (C(r"\bvoice\s+on\b|\bspeak\b", re.I), {}),
            ],
            "voice_off": [
                (C(r"\b(?:sesi\s+(?:kapat|kis)|sessiz\s+mod|konusmayi\s+birak)\b", re.I), {}),
                (C(r"\bmute\b|\bvoice\s+off\b", re.I), {}),
            ],
            "run_script": [
                (C(r"\b(.+?)\s+(?:betigini|scriptini|dosyasini)?\s*(?:calistir|baslat|run)\b", re.I), {"target_group": 1}),
                (C(r"\b(?:calistir|baslat)\s+(.+)", re.I), {"target_group": 1}),
                (C(r"\b(?:run|execute)\s+(.+)", re.I), {"target_group": 1}),
            ],
        }

    def ordered(self):
        known = set(self.patterns)
        seq = [i for i in _INTENT_PRIORITY if i in known]
        seq += [i for i in known if i not in seq]
        return seq

    def recognize(self, command):
        raw = str(command or "").strip()
        if not raw:
            return {"intent": "unknown", "confidence": 0.0, "parameters": {}, "raw": raw}

        folded = normalize_tr(raw)
        best = {"intent": "unknown", "confidence": 0.0, "parameters": {}, "raw": raw}

        for intent in self.ordered():
            for pattern, spec in self.patterns[intent]:
                match = pattern.search(folded)
                if not match:
                    continue
                # Spans from the folded text index the original 1:1 (char-per-char fold).
                confidence = min(1.0, len(match.group(0)) / max(1, len(folded)) * (1.2 if match.start() == 0 else 1.0))
                if confidence <= best["confidence"]:
                    continue
                best = {
                    "intent": intent,
                    "confidence": round(confidence, 3),
                    "parameters": self._params(match, spec, raw),
                    "raw": raw,
                }
        return best

    @staticmethod
    def _params(match, spec, original):
        params = {}

        def slice_(group):
            start, end = match.span(group)
            if start == -1 or end == -1:
                return None
            return original[start:end].strip()

        if "target_group" in spec:
            target = slice_(spec["target_group"])
            if target:
                params["target"] = IntentEngine._clean(target)
        if "query_group" in spec:
            query = slice_(spec["query_group"])
            if query:
                params["query"] = IntentEngine._clean(query)
        return params

    @staticmethod
    def _clean(text):
        text = re.sub(r"['’](?:u|ü|ı|i|a|e|si|sı|su|sü)\b", "", text)
        text = re.sub(r"\s+(?:u|ü|ı|i|a|e|nu|nü|nı|ni|si|sı|su|sü|yi|yı|ya|ye)\s*$", "", text)
        text = re.sub(
            r"\b(?:lutfen|rica|simdi|hemen|bir|su|bu|sey|hey|jarvis|jervis|a|an|the)\b",
            " ", text, flags=re.I,
        )
        text = re.sub(
            r"\s+(?:script|betik|dosyasi|dosyasini|klasoru|klasorunu|programi|uygulamasi)\s*$",
            "", text, flags=re.I,
        )
        return " ".join(text.split()).strip()


# ------------------------------------------------------------------- assistant

HELP_TEXT = """
Kullanabilecegin komutlar:
  - durum / proje ozeti .......... bu klasorde neler var
  - scriptleri listele ........... projedeki .py betikleri
  - veritabanlarini listele ...... SQLite dosyalari
  - veri dosyalarini listele ..... json / csv / excel dosyalari
  - <db> tablolari ............... bir veritabaninin semasi
  - <tablo> kayit sayisi ......... satir sayisi
  - <kelime> dosyasini bul ....... klasor icinde dosya aram
  - <betik> calistir ............. betigi calistir (varsayilan: kuru calisma)
  - test et ...................... cekirdegi dogrula
  - saat / tarih / yardim / cikis
""".strip()


class JarvisLocal:
    """The assistant object ``run_jarvis.py`` boots."""

    def __init__(self, project_root, config=None, voice_enabled=None, execute=False):
        self.root = Path(project_root).resolve()
        self.config = config or {}
        general = self.config.get("general") or {}
        personality = self.config.get("personality") or {}
        self.project_name = general.get("project_name") or self.root.name
        if str(self.project_name).lower() in ("", "auto"):
            self.project_name = self.root.name
        self.address = personality.get("address_user_as", "efendim")
        self.execute = bool(execute)
        self.voice = LocalVoice(self.config, enabled=voice_enabled)
        self.intents = IntentEngine()
        self.bridge = Bridge(self.root, self.config)
        self.last = None

    # ------------------------------------------------------------------ replies

    def respond(self, text, speak=True):
        result = self.handle(text)
        if speak and not result.get("silent"):
            self.voice.speak(result["reply"])
        return result

    def handle(self, text):
        recognition = self.intents.recognize(text)
        intent = recognition["intent"]
        params = recognition["parameters"]
        handler = getattr(self, "_do_" + intent, None) if intent != "unknown" else None
        if handler is None:
            reply = self.config.get("personality", {}).get(
                "unknown_reply", "Anlayamadim. 'yardim' yaz."
            )
            if text and text.strip():
                reply += " ([{}] -> {})".format(intent, params or "-")
            return {"intent": intent, "reply": reply, "confidence": recognition["confidence"], "ok": False}

        try:
            reply = handler(params)
            stop = False
            if isinstance(reply, dict):
                stop = bool(reply.get("exit"))
                reply = reply.get("reply", "")
        except BridgeError as exc:
            reply = "Köprü hatası: {}".format(exc)
            return {"intent": intent, "reply": reply, "confidence": recognition["confidence"], "ok": False}
        except Exception as exc:
            reply = "Beklenmeyen hata: {}: {}".format(exc.__class__.__name__, exc)
            return {"intent": intent, "reply": reply, "confidence": recognition["confidence"], "ok": False}

        self.last = {"intent": intent, "params": params}
        return {
            "intent": intent,
            "reply": reply,
            "confidence": recognition["confidence"],
            "ok": True,
            "exit": stop,
        }

    # -------------------------------------------------------------- implementations

    def _do_greeting(self, _):
        return "{}, {}. {}".format(
            greeting_for_hour(), self.address,
            self.config.get("personality", {}).get("greeting_short", "Goreve hazirim."),
        )

    def _do_thanks(self, _):
        return "Rica ederim, {}.".format(self.address)

    def _do_time(self, _):
        return "Saat {}.".format(format_time_tr())

    def _do_date(self, _):
        return "Bugun {}.".format(format_date_tr())

    def _do_help(self, _):
        return HELP_TEXT

    def _do_exit(self, _):
        return {"reply": "Kapaniyorum. Gorustugumuz, {}.".format(self.address), "exit": True}

    def _do_status(self, _):
        summary = self.bridge.summary()
        voice = self.voice.status()
        mode = "Türkçe ses hazır" if voice["turkish_voice"] else ("ses motoru acik (varsayilan ses)"
                                                                  if voice["engine_available"] else "sessiz mod")
        return (
            "{} projesi, {}. | {} betik, {} veritabani ({} SQLite), {} veri dosyasi. | {}".format(
                summary["project"], mode, summary["scripts"], summary["databases"],
                summary["sqlite_databases"], summary["data_files"], format_date_tr(),
            )
        )

    def _do_project_info(self, _):
        summary = self.bridge.summary()
        return (
            "Kok klasor: {}\nBetik: {} adet\nSQLite veritabani: {} adet\n"
            "Diger veri dosyasi (json/csv/xlsx/...): {} adet\n"
            "Kesif siniri: derinlik {}, max {} kayit".format(
                summary["root"], summary["scripts"], summary["sqlite_databases"],
                summary["data_files"], self.bridge.cfg["max_depth"],
                self.bridge.cfg["max_results"],
            )
        )

    def _cap_note(self, items):
        cap = int(self.bridge.cfg["max_results"])
        if len(items) >= cap:
            return "\n(ilk {} gösterildi; tam sayi icin 'durum' veya 'proje ozeti' yaz)".format(cap)
        return ""

    def _do_list_scripts(self, params):
        scripts = self.bridge.list_scripts()
        if not scripts:
            return "Bu projede betik bulunamadi."
        lines = ["{} betik:".format(len(scripts))]
        lines += ["  {}. {} ({} KB)".format(i, s["path"], s["size_kb"]) for i, s in enumerate(scripts, 1)]
        return "\n".join(lines) + self._cap_note(scripts)

    def _do_list_databases(self, params):
        databases = self.bridge.list_databases()
        if not databases:
            return "Bu projede SQLite veritabani bulunamadi."
        lines = ["{} veritabani:".format(len(databases))]
        for index, d in enumerate(databases, 1):
            tables = "SQLite degil" if d["tables"] is None else "{} tablo".format(d["tables"])
            lines.append("  {}. {} ({} KB, {})".format(index, d["path"], d["size_kb"], tables))
        return "\n".join(lines) + self._cap_note(databases)

    def _do_list_data(self, params):
        files = self.bridge.list_data_files()
        if not files:
            return "Bu projede JSON/CSV/Excel gibi bir veri dosyasi bulunamadi."
        kinds = {}
        for f in files:
            kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
        lines = ["{} veri dosyasi ({}):".format(
            len(files), ", ".join("{}={}".format(k, v) for k, v in sorted(kinds.items())))]
        for index, f in enumerate(files, 1):
            lines.append("  {}. {} ({} KB)".format(index, f["path"], f["size_kb"]))
        lines.append("Not: yalnizca ad ve boyut gosterilir; dosya icerigi/anahtar degerleri okunmaz.")
        return "\n".join(lines) + self._cap_note(files)

    def _do_db_report(self, params):
        ref = params.get("query") or params.get("target") or ""
        report = self.bridge.database_report(ref)
        if not report["tables"]:
            return "{} icinde tablo yok.".format(report["path"])
        lines = ["{} -> {} tablo:".format(report["path"], report["table_count"])]
        for t in report["tables"]:
            rows = "?" if t["rows"] is None else t["rows"]
            cols = ", ".join(t["columns"][:8]) + (" ..." if len(t["columns"]) > 8 else "")
            lines.append("  - {} ({} satir) [{}]".format(t["name"], rows, cols))
        if report["truncated"]:
            lines.append("  (liste sinirlandi)")
        return "\n".join(lines)

    def _do_db_count(self, params):
        hint = params.get("query") or params.get("target") or ""
        if not hint:
            raise BridgeError(
                "Tablo adini net ver; orneğin 'kullanicilar kayit sayisi'."
            )
        db_path, table = self.bridge.locate_table(hint)
        result = self.bridge.count_rows(Path(db_path).name, table)
        return "'{}' tablosu ({}) -> {} satir.".format(
            result["table"], result["database"], result["rows"]
        )

    def _do_search_files(self, params):
        query = params.get("query") or ""
        found = self.bridge.search_files(query)
        if not found:
            return "'{}' icin dosya bulunamadi.".format(query)
        lines = ["{} eslesme:".format(len(found))]
        lines += ["  - " + f for f in found]
        return "\n".join(lines) + self._cap_note(found)

    def _do_run_script(self, params):
        target = params.get("target") or ""
        if not target:
            raise BridgeError("Hangi betigi calistirmami istedin?")
        plan = self.bridge.plan_script(target)
        if not self.execute:
            return (
                "Kuru calisma: '{}' hazir.\nKomut: {}\nOnay icin run_jarvis.py --execute ile tekrar dene.".format(
                    plan["script"], " ".join(plan["command"])
                )
            )
        if plan["destructive"]:
            return (
                "'{}' silme/deploy gibi gorunen bir betik; --execute verdim ama riskli oldugu icin "
                "run etmiyorum. Gerekirse elle calistir.".format(plan["script"])
            )
        result = self.bridge.run_script(target, execute=True)
        if result["status"] == "ok":
            out = result.get("stdout", "").strip()
            return "'{}' tamamlandi ({} sn).\n{}".format(
                result["script"], result["elapsed"], out[:1200] or "(cikti yok)")
        return "'{}' durumu: {} / kod {}\n{}".format(
            result["script"], result["status"], result.get("returncode"),
            (result.get("stderr") or result.get("message") or "")[:1200])

    def _do_voice_on(self, _):
        self.voice.set_enabled(True)
        status = self.voice.status()
        if not status["engine_available"]:
            return "Ses motoru kullanilamadi: {}".format(status["reason"] or "bilinmeyen")
        return "Ses acik. Turkce ses: {}".format(
            "var" if status["turkish_voice"] else "yok, varsayilan ses kullanilacak"
        )

    def _do_voice_off(self, _):
        self.voice.set_enabled(False)
        return "Ses kapatildi, artik yalnizca yazili yanit verecegim."

    def _do_selftest(self, _):
        checks = self.selftest()
        bad = [c for c in checks if not c["passed"]]
        lines = ["Ozet-test ({})".format(self.project_name)]
        lines += ["  [{}] {}: {}".format(
            "OK" if c["passed"] else "HATA", c["name"], c["detail"]) for c in checks]
        lines.append("Sonuc: {}".format("TUM TESTLER GECTI" if not bad else "{} test basarisiz".format(len(bad))))
        return "\n".join(lines)

    # ------------------------------------------------------------------ selftest

    def selftest(self):
        checks = []

        def add(name, passed, detail=""):
            checks.append({"name": name, "passed": bool(passed), "detail": detail})

        add("config yuklendi", bool(self.config), "{} alan".format(len(self.config)))
        add("cekirde import", True, "agent_core + bridge")

        try:
            scripts = self.bridge.list_scripts()
            add("script kesfi", len(scripts) > 0, "{} betik".format(len(scripts)))
        except Exception as exc:
            add("script kesfi", False, str(exc))

        try:
            databases = self.bridge.list_databases()
            data_files = self.bridge.list_data_files()
            sqlite = [d for d in databases if d["tables"] is not None]
            detail = "{} db, {} SQLite, {} veri dosyasi".format(
                len(databases), len(sqlite), len(data_files))
            if sqlite:
                report = self.bridge.database_report(sqlite[0]["name"])
                detail += "; ilk db {} tablo".format(report["table_count"])
            # A project with only JSON state files is valid, so absence of .db is
            # not a defect as long as discovery itself works.
            add("veri kesfi", bool(databases or data_files), detail)
        except Exception as exc:
            add("veri kesfi", False, str(exc))

        voice = self.voice.status()
        if not voice["enabled"]:
            add("ses motoru", True, "bilerek kapatildi (sessiz mod)")
        elif voice["engine_available"]:
            add("ses motoru", True, "pyttsx3 hazir, Turkce ses: {}".format(voice["turkish_voice"]))
        elif voice["fallback"] == "print":
            add("ses motoru", True, "pyttsx3 yok -> yazili ciktiya dusecek ({})".format(voice["reason"]))
        else:
            add("ses motoru", False, voice["reason"] or "ses kanali yok")

        probes = [
            ("saat kac", "time"),
            ("yardim", "help"),
            ("durum", "status"),
            ("bugun hangi gun", "date"),
            ("scriptleri listele", "list_scripts"),
            ("tum betikleri goster", "list_scripts"),
            ("veritabanlarini listele", "list_databases"),
            ("hangi veritabanlari var", "list_databases"),
            ("veri dosyalarini listele", "list_data"),
            ("json dosyalari goster", "list_data"),
            ("ornek.db tablolari", "db_report"),
            ("kullanicilar kayit sayisi", "db_count"),
            ("rapor dosyasini bul", "search_files"),
            ("gizli dosyalari bul", "search_files"),
            ("sunucu.py calistir", "run_script"),
            ("test et", "selftest"),
            ("proje ozeti", "project_info"),
            ("merhaba jarvis", "greeting"),
            ("tesekkurler", "thanks"),
            ("cikis", "exit"),
        ]
        failed = []
        for phrase, expected in probes:
            for text in (phrase, phrase.upper(), "  " + phrase + "  "):
                got = self.intents.recognize(text)["intent"]
                if got != expected:
                    failed.append("{}->{}(beklenen {})".format(text.strip(), got, expected))
                    break
        add("turkce intent dogruluk", not failed,
            "; ".join(failed) or "{} ornek dogru".format(len(probes)))

        try:
            # Probe the routing logic without emitting audio or console noise.
            engine_was_available = self.voice.available
            fallback_was = self.voice.fallback
            self.voice.available = False
            self.voice.fallback = "silent"
            before = len(self.voice.spoken)
            self.voice.speak("test")
            routed = len(self.voice.spoken) == before + 1
            self.voice.available = engine_was_available
            self.voice.fallback = fallback_was
            add("ses yönlendirme", routed, "speak() kanarya listeye yazdi")
        except Exception as exc:
            add("ses yönlendirme", False, str(exc))

        return checks


def load_config(core_dir=None):
    path = Path(core_dir or Path(__file__).resolve().parent) / "config.json"
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)
