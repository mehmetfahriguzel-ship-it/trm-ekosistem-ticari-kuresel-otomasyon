import os

# Kök dizindeki hatalı dosya isimleri ve doğrusu
duzeltmeler = {
    "actıvıty_protector_agent.py": "activity_protector_agent.py",
    "banka_komısyon_bıldırım.py": "banka_komisyon_bildirim.py",
    "drıve_flash_sync.py": "drive_flash_sync.py",
    "drıve_server_sımple.py": "drive_server_simple.py",
    "drıve_socıal_automatıon.py": "drive_social_automation.py",
    "drıve_socıal_manager.py": "drive_social_manager.py",
    "drıve_socıal_workflow.py": "drive_social_workflow.py",
    "emaıl_automatıon.py": "email_automation.py",
    "fınancıal_dıspatch_agent.py": "financial_dispatch_agent.py",
    "monıtor.py": "monitor.py",
    "nırvana_health_monıtor.py": "nirvana_health_monitor.py",
    "nırvana_starter.py": "nirvana_starter.py",
    "platform_setup_wızard.py": "platform_setup_wizard.py",
    "publıc_websıte_server.py": "public_website_server.py",
    "reportıng_master_agent.py": "reporting_master_agent.py",
    "satıs_alarm_panel.py": "satis_alarm_panel.py",
    "satıs_alarm_sıstemı.py": "satis_alarm_sistemi.py",
    "satıs_donus_zıncırı.py": "satis_donus_zinciri.py",
    "securıty_manager.py": "security_manager.py",
    "shıeld_agent.py": "shield_agent.py",
    "sımple_server.py": "simple_server.py",
    "sıstem_durumu.py": "sistem_durumu.py",
    "sync_status_ascıı.py": "sync_status_ascii.py",
    "sync_status_sımple.py": "sync_status_simple.py",
}

print("Karakter duzeltme islemi basliyor...")
print("=" * 50)
for eski, yeni in duzeltmeler.items():
    if os.path.exists(eski):
        if os.path.exists(yeni):
            print(f"[UYARI] {yeni} zaten var! {eski} siliniyor.")
            os.remove(eski)
        else:
            os.rename(eski, yeni)
            print(f"[OK] {eski} -> {yeni}")

# Çift dosyayı sil (Zaten dogru versiyonu var)
if os.path.exists("ui_masking_agent_ESKI.py"):
    os.remove("ui_masking_agent_ESKI.py")
    print("[SILINDI] ui_masking_agent_ESKI.py")

print("=" * 50)
print("Islem tamamlandi!")
input("Kapatmak icin Enter'a basin...")