# -*- coding: utf-8 -*-
"""
JARVIS-V2 // Rich CLI Terminal Arayüzü
Kurulum:  pip install rich
Çalıştırma:
    python jarvis_rich_cli.py              → interaktif terminal
    python jarvis_rich_cli.py --demo       → rich demo kartı
    python jarvis_rich_cli.py --test       → hızlı API testi

Projedeki command_processor modülünü otomatik bulur.
Bulamazsa simülasyon modu devreye girer (yine çalışır).
"""

import os
import sys
import time
import argparse
from datetime import datetime
from typing import Optional

# --- Bağımlılık kontrolü ---
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
    from rich.markdown import Markdown
    from rich.syntax import Syntax
    from rich.live import Live
    from rich.layout import Layout
    from rich.prompt import Prompt
    from rich.rule import Rule
    from rich import box
except ImportError:
    print("[HATA] 'rich' kütüphanesi gerekli. Çalıştırın: pip install rich")
    sys.exit(1)

# --- psutil opsiyonel ---
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# ============================================================
# 1) COMMAND PROCESSOR KÖPRÜSÜ (JARVIS-V2 projene bağlanır)
# ============================================================
COMMAND_PROCESSOR = None
CP_PATH = None

def _load_processor():
    global COMMAND_PROCESSOR, CP_PATH
    for mod in ("command_processor", "modules.command_processor",
                "core.command_processor", "jarvis.command_processor"):
        try:
            m = __import__(mod, fromlist=["*"])
            COMMAND_PROCESSOR = m
            CP_PATH = mod
            return
        except ImportError:
            continue

_load_processor()

def _call_processor(text: str) -> str:
    if COMMAND_PROCESSOR:
        for fn in ("process_command", "handle_command", "execute", "process",
                   "run", "handle", "respond"):
            if hasattr(COMMAND_PROCESSOR, fn):
                try:
                    r = getattr(COMMAND_PROCESSOR, fn)(text)
                    return str(r) if r is not None else "Komut işlendi (yanıt boş)."
                except Exception as e:
                    return f"İşlemci hatası: {e}"
        return "command_processor'da uygun fonksiyon yok."
    # simülasyon
    t = text.lower().strip()
    if not t:                        return "Boş komut efendim."
    if "merhaba" in t or "selam" in t: return "Merhaba efendim. JARVIS çevrimiçi."
    if "durum" in t or "status" in t:  return "Sistem stabil. Tüm modüller senkron."
    if "saat" in t or "zaman" in t:    return f"Saat: {datetime.now().strftime('%H:%M:%S')}"
    if "log" in t:                     return "Log akışı CLI'de görüntüleniyor."
    return f"'{text}' komutu alındı. (Simülasyon modu)"

# ============================================================
# 2) YARDIMCI ÇIKTI FONKSİYONLARI
# ============================================================
console = Console()

JARVIS_COLOR = "cyan"
GOLD = "yellow"

def _banner():
    """Üst başlık."""
    title = Text()
    title.append("J.A.R.V.I.S.", style="bold cyan")
    title.append("  //  ", style="dim white")
    title.append("V2 TERMINAL", style="bold yellow")
    subtitle = Text()
    subtitle.append("Iron Man Interface · Rich CLI · ", style="dim")
    subtitle.append(f"İşlemci: {CP_PATH or 'SIMÜLASYON'}", style="bold magenta")

    grid = Table.grid(expand=True, padding=(0, 2))
    grid.add_column(justify="left")
    grid.add_column(justify="right")
    grid.add_row(title, Text(datetime.now().strftime("%d.%m.%Y %H:%M:%S"), style="dim"))
    grid.add_row(subtitle, Text(""))

    console.print(Panel(grid, border_style=JARVIS_COLOR, box=box.ROUNDED))

def _log(msg: str, level: str = "INFO"):
    """Renkli log satırı."""
    ts = datetime.now().strftime("%H:%M:%S")
    style_map = {
        "INFO":    "cyan",
        "AI":      "bold cyan",
        "USER":    "bold yellow",
        "SUCCESS": "bold green",
        "WARN":    "bold yellow",
        "ERROR":   "bold red",
        "SYS":     "dim white",
    }
    style = style_map.get(level, "white")
    line = Text()
    line.append(f"[{ts}] ", style="dim")
    line.append(f"[{level}] ", style=style)
    line.append(msg, style="white")
    console.print(line)

def _response_box(cmd: str, resp: str):
    """JARVIS yanıtını panel içinde göster."""
    body = Text()
    body.append("Komut: ", style="dim")
    body.append(cmd, style="bold yellow")
    body.append("\n\n")
    body.append(resp, style="white")
    console.print(Panel(
        body,
        title="[bold cyan]JARVIS YANIT[/]",
        border_style=JARVIS_COLOR,
        box=box.ROUNDED,
        padding=(0, 1),
    ))

def _metrics_panel() -> Panel:
    """Sistem metrikleri paneli."""
    if HAS_PSUTIL:
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage("C:" if os.name == "nt" else "/").percent
        except Exception:
            cpu = ram = disk = 0
    else:
        cpu = ram = disk = 0

    def bar(pct: float, width: int = 20, color: str = "cyan") -> Text:
        filled = int(pct / 100 * width)
        t = Text()
        t.append("█" * filled, style=f"bold {color}")
        t.append("░" * (width - filled), style="dim")
        t.append(f"  {pct:5.1f}%", style=f"bold {color}")
        return t

    grid = Table.grid(expand=True, padding=(0, 2))
    grid.add_column(style="bold yellow", width=12)
    grid.add_column()

    grid.add_row("CPU",      bar(cpu,  color="cyan"))
    grid.add_row("RAM",      bar(ram,  color="yellow"))
    grid.add_row("DEPOLAMA", bar(disk, color="magenta"))

    return Panel(grid, title="[bold yellow]⚙️  SİSTEM KAYNAKLARI[/]",
                 border_style=GOLD, box=box.ROUNDED)

# ============================================================
# 3) KOMUT DÖNGÜSÜ
# ============================================================
HELP_TEXT = """
[bold cyan]JARVIS CLI Komutları:[/]

  [yellow]merhaba[/]      → JARVIS'i selamla
  [yellow]durum[/]        → Sistem durumu
  [yellow]zaman[/]        → Saat bilgisi
  [yellow]log[/]          → Log akışı
  [yellow]metrik[/]       → Canlı CPU/RAM/disk
  [yellow]demo[/]         → Rich özellik kartı
  [yellow]temizle[/]      → Ekranı temizle
  [yellow]yardım[/]       → Bu menü
  [yellow]çık / exit[/]   → Çıkış

[dim]Diğer tüm komutlar projedeki command_processor'a gönderilir.[/]
"""

def interactive_loop():
    _banner()
    console.print(Panel(Text.from_markup(HELP_TEXT), border_style="dim cyan", box=box.ROUNDED))
    _log("JARVIS interaktif terminal hazır. Komutlarınızı bekliyorum.", "SYS")

    while True:
        try:
            cmd = Prompt.ask("[bold cyan]JARVIS[/] [dim]→[/]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Görüşürüz efendim.[/]")
            break

        if not cmd:
            continue

        low = cmd.lower()

        if low in ("çık", "exit", "quit", "q"):
            _log("Kapanış: hoşça kalın efendim.", "SYS")
            break
        elif low in ("yardım", "help", "?"):
            console.print(Panel(Text.from_markup(HELP_TEXT), border_style="dim cyan", box=box.ROUNDED))
            continue
        elif low in ("temizle", "clear", "cls"):
            console.clear()
            _banner()
            continue
        elif low == "metrik":
            console.print(_metrics_panel())
            continue
        elif low == "demo":
            console.print(make_test_card())
            continue

        _log(f"Komut → {cmd}", "USER")
        resp = _call_processor(cmd)
        _log(f"JARVIS → {resp[:100]}{'...' if len(resp)>100 else ''}", "AI")
        _response_box(cmd, resp)

# ============================================================
# 4) RICH DEMO KARTI (kısa sürüm)
# ============================================================
def make_test_card() -> Table:
    """Rich özelliklerini gösteren kompakt kart."""
    table = Table(title="[bold magenta]Rich Features[/]", box=box.ROUNDED,
                  border_style="magenta", padding=(0, 1))
    table.add_column("Feature", style="bold red", no_wrap=True)
    table.add_column("Demonstration")

    table.add_row(
        "Styles",
        "[bold]bold[/], [dim]dim[/], [italic]italic[/], "
        "[underline]underline[/], [strike]strike[/], [blink]blink[/]",
    )
    table.add_row(
        "Markup",
        "[bold magenta]Rich[/] markup: [yellow]renk[/], [underline]stil[/], "
        "emoji: :+1: :rocket: :sparkles:",
    )

    example = Table(box=box.SIMPLE, show_header=True, header_style="bold cyan")
    example.add_column("Modül", style="green")
    example.add_column("Durum", style="yellow")
    example.add_column("Versiyon", style="magenta", justify="right")
    example.add_row("command_processor", "[green]✓ AKTİF[/]", "1.0")
    example.add_row("web_panel",         "[green]✓ AKTİF[/]", "1.0")
    example.add_row("rich_cli",          "[green]✓ AKTİF[/]", "1.0")
    table.add_row("JARVIS Modülleri", example)

    code = '''\
def _call_processor(text: str) -> str:
    for fn in ("process_command", "handle_command"):
        if hasattr(COMMAND_PROCESSOR, fn):
            return getattr(COMMAND_PROCESSOR, fn)(text)'''
    table.add_row(
        "Syntax",
        Syntax(code, "python", theme="monokai", line_numbers=True),
    )

    md = "# Markdown\n**Kalın**, *italik*, `kod`\n- Liste öğesi\n- Diğeri"
    table.add_row("Markdown", Markdown(md))

    return table

# ============================================================
# 5) TEST MODU
# ============================================================
def run_tests():
    _banner()
    console.print(Rule("[bold cyan]TEST MODU[/]", style="cyan"))
    tests = [
        ("command_processor yüklü mü?", COMMAND_PROCESSOR is not None),
        ("psutil yüklü mü?", HAS_PSUTIL),
    ]
    table = Table(box=box.ROUNDED, border_style="cyan")
    table.add_column("Test", style="bold")
    table.add_column("Sonuç", justify="center")
    for name, ok in tests:
        table.add_row(name, "[bold green]✓[/]" if ok else "[bold red]✗[/]")
    console.print(table)

    console.print(Rule("[bold yellow]KOMUT TESTLERİ[/]", style="yellow"))
    for c in ("merhaba", "durum", "zaman"):
        _log(f"Test → {c}", "USER")
        r = _call_processor(c)
        _log(f"Yanıt → {r}", "AI")

    console.print(Rule("[bold green]TEST TAMAMLANDI[/]", style="green"))

# ============================================================
# 6) ANA GİRİŞ NOKTASI
# ============================================================
def main():
    parser = argparse.ArgumentParser(description="JARVIS-V2 Rich CLI")
    parser.add_argument("--demo", action="store_true", help="Rich özellik kartını göster")
    parser.add_argument("--test", action="store_true", help="Hızlı test yap")
    parser.add_argument("--cmd", type=str, help="Tek komut çalıştır ve çık")
    args = parser.parse_args()

    if args.demo:
        console.print(make_test_card())
        return
    if args.test:
        run_tests()
        return
    if args.cmd:
        _banner()
        _log(f"Komut → {args.cmd}", "USER")
        resp = _call_processor(args.cmd)
        _response_box(args.cmd, resp)
        return

    try:
        interactive_loop()
    except KeyboardInterrupt:
        console.print("\n[dim]Kesildi.[/]")


if __name__ == "__main__":
    main()