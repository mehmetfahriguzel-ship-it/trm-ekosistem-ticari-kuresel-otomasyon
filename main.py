# -*- coding: utf-8 -*-
"""
TRM NIRVANA v3.0 — Ana Başlatıcı
Modlar:
python main.py                 → 161 ajan döngüsü
python main.py --mode web      → JARVIS web paneli (port 5000)
python main.py --mode rich     → Rich renkli terminal
python main.py --mode test     → Hızlı API testi
"""
import sys
import io
import time
import argparse

# Windows konsol UTF-8 düzeltmesi
if sys.platform == 'win32':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass


def run_agents():
    """161 ajanı sonsuz döngüde çalıştır."""
    from trm_agents.icerik_agent import IcerikAgent
    from trm_agents.seo_agent import SeoAgent
    from trm_agents.finans_agent import FinansAgent
    from trm_agents.dnp_agent import DNPAgent
    from trm_agents.sosyal_medya_muhafiz_ajan import SosyalMedyaMuhafizAjan

    # Tüm ajanları başlat
    icerik_ajanlari = [IcerikAgent(i) for i in range(1, 51)]      # 50 içerik ajanı
    seo_ajanlari    = [SeoAgent(i)    for i in range(51, 101)]     # 50 SEO ajanı
    finans_ajanlari = [FinansAgent(i) for i in range(101, 160)]    # 59 finans ajanı
    dnp             = DNPAgent(160)                                # 161. ajan DNP
    muhafiz         = SosyalMedyaMuhafizAjan()                     # 162. ajan Muhafız

    tum_ajanlar = icerik_ajanlari + seo_ajanlari + finans_ajanlari + [dnp]
    print("🚀 TRM NIRVANA v3.0 Başlatılıyor – 161 ajan aktif + 1 Muhafız Ajan.")

    cycle = 0
    while True:
        cycle += 1
        print(f"\n🔄 Çalışma Döngüsü #{cycle}")

        for ajan in tum_ajanlar:
            try:
                ajan.run()
            except Exception as e:
                print(f"❌ {ajan.name} hatası: {e}")

        # DNP denetimi
        try:
            dnp.denetle(tum_ajanlar)
        except Exception as e:
            print(f"❌ DNP denetim hatası: {e}")

        # Muhafız Ajan içerik güvenliği testi
        try:
            muhafiz.icerik_guvenlik_taramasi("Arız Ped - Doğal Koruma", "instagram")
        except Exception as e:
            print(f"❌ Muhafız hatası: {e}")

        # 30 saniye bekle
        time.sleep(30)


def run_web():
    """JARVIS web panelini başlat (port 5000)."""
    import threading, webbrowser
    try:
        from jarvis_web_panel import app
    except ImportError:
        print("[HATA] jarvis_web_panel.py bulunamadı. Aynı klasörde olmalı.")
        sys.exit(1)
    threading.Timer(1.5, lambda: webbrowser.open("http://localhost:5000")).start()
    print("[JARVIS] Web panel: http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)


def run_rich():
    """Rich renkli CLI terminali başlat."""
    try:
        from jarvis_rich_cli import interactive_loop
    except ImportError:
        print("[HATA] jarvis_rich_cli.py bulunamadı. Aynı klasörde olmalı.")
        sys.exit(1)
    interactive_loop()


def run_test():
    """Hızlı API testi."""
    try:
        from jarvis_rich_cli import run_tests
    except ImportError:
        print("[HATA] jarvis_rich_cli.py bulunamadı.")
        sys.exit(1)
    run_tests()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TRM NIRVANA / JARVIS-V2")
    parser.add_argument(
        "--mode",
        default="cli",
        choices=["cli", "web", "rich", "test"],
        help="cli=ajan döngüsü (varsayılan), web=web panel, rich=rich CLI, test=hızlı test"
    )
    args = parser.parse_args()

    if args.mode == "web":
        run_web()
    elif args.mode == "rich":
        run_rich()
    elif args.mode == "test":
        run_test()
    else:
        run_agents()