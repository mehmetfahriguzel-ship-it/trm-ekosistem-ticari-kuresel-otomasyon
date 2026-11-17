#!/usr/bin/env python3
"""run_jarvis.py - standalone launcher for the local jarvis_local core.

Drop this file in a project root next to a ``jarvis_local/`` folder and run it
from anywhere; it resolves paths from its own location, so nothing has to be
installed or activated.

    python run_jarvis.py                    # interactive Turkish REPL
    python run_jarvis.py --selftest         # verify this copy stands alone
    python run_jarvis.py -t "durum"         # one-shot command
    python run_jarvis.py --no-voice         # never touch the TTS engine
    python run_jarvis.py --execute -t "sunucu.py calistir"

Only Python stdlib is required; pyttsx3 is used when importable.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE_DIR = HERE / "jarvis_local"

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass


def bootstrap(core_dir=CORE_DIR):
    """Put the core on sys.path and import it."""
    if not core_dir.is_dir():
        sys.exit("HATA: '{}' bulunamadi. Bu betik proje kokunda, jarvis_local ile ayni seviyede olmali.".format(core_dir))
    if str(core_dir) not in sys.path:
        sys.path.insert(0, str(core_dir))
    import agent_core
    return agent_core


def load_config(agent_core, path=None):
    config_path = Path(path) if path else CORE_DIR / "config.json"
    try:
        return agent_core.load_config(config_path.parent)
    except FileNotFoundError:
        sys.exit("HATA: config.json eksik -> {}".format(config_path))
    except json.JSONDecodeError as exc:
        sys.exit("HATA: config.json bozuk -> {} ({})".format(config_path, exc))


def build_assistant(agent_core, args):
    project_root = Path(args.project).resolve() if args.project else HERE
    config = load_config(agent_core, args.config)
    return agent_core.JarvisLocal(
        project_root,
        config,
        voice_enabled=not args.no_voice,
        execute=args.execute,
    )


def record_history(assistant, text, result):
    path_rel = (assistant.config.get("general") or {}).get("history_file")
    if not path_rel:
        return
    try:
        path = assistant.root / path_rel
        path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "project": assistant.project_name,
            "input": text,
            "intent": result.get("intent"),
            "ok": result.get("ok"),
        }
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass  # history is best-effort; a session must not die for it


def print_result(result, as_json):
    if as_json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(result["reply"])


def run_one_shot(assistant, args):
    result = assistant.handle(args.text)
    print_result(result, args.json)
    record_history(assistant, args.text, result)
    if args.speak and result.get("ok"):
        assistant.voice.speak(result["reply"])
    return 0 if result.get("ok") or args.json else 1


def run_selftest(assistant, args):
    checks = assistant.selftest()
    failures = [c for c in checks if not c["passed"]]
    if args.json:
        print(json.dumps({
            "project": assistant.project_name,
            "root": str(assistant.root),
            "passed": not failures,
            "checks": checks,
        }, ensure_ascii=False, indent=2))
    else:
        print(assistant._do_selftest({}))
    return 0 if not failures else 1


def repl(assistant, args):
    voice = assistant.voice
    if voice.available:
        mode = "pyttsx3 ses motoru hazir (Turkce ses: {})".format(
            "var" if voice.turkish_voice else "yok")
    elif args.no_voice:
        mode = "sessiz mod (--no-voice)"
    else:
        mode = "yazili cikti ({})".format(voice.reason or "ses motoru devre disi")
    print("jarvis_local | proje: {} | {}".format(assistant.project_name, mode))
    print("'yardim' yaz, cikmak icin 'cikis'.\n")

    while True:
        try:
            text = input("sen > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nKapaniyor.")
            break
        if not text:
            continue
        result = assistant.handle(text)
        print("jarvis > {}".format(result["reply"]))
        record_history(assistant, text, result)
        if result.get("exit"):
            print("Kapaniyor.")
            break
        if result.get("ok") and not args.no_voice and not args.quiet:
            voice.speak(result["reply"])


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="run_jarvis.py",
        description="Yerel jarvis_local cekirdeginizi ayaga kaldirir.",
    )
    parser.add_argument("-t", "--text", help="Tek seferlik komut (Türkçe kabul eder)")
    parser.add_argument("--selftest", action="store_true",
                        help="Bu kopyanın bağımsız çalıştığını doğrula")
    parser.add_argument("--no-voice", action="store_true", help="pyttsx3'ü tamamen atla")
    parser.add_argument("--speak", action="store_true", help="Yanıtı sesli oku (tek seferlik mod)")
    parser.add_argument("--execute", action="store_true",
                        help="Betik çalıştırmaya izin ver (varsayılan: kuru çalışma)")
    parser.add_argument("--project", help="Proje kökü (varsayılan: bu betiğin klasörü)")
    parser.add_argument("--config", help="Alternatif config.json yolu")
    parser.add_argument("--quiet", action="store_true", help="Sesli okumayı atla")
    parser.add_argument("--json", action="store_true", help="Kompakt JSON çıktı")
    args = parser.parse_args(argv)

    agent_core = bootstrap()
    assistant = build_assistant(agent_core, args)

    if args.selftest:
        return run_selftest(assistant, args)
    if args.text:
        return run_one_shot(assistant, args)
    if sys.stdin and not sys.stdin.isatty():
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            result = assistant.handle(line)
            print_result(result, args.json)
            record_history(assistant, line, result)
            if result.get("exit"):
                break
        return 0
    repl(assistant, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
