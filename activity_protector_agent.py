import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
class ActivityProtectorAgent:
    def __init__(self):
        print("Activity Protector: Kalkanlar aktif.")
    
    def run(self):
        # Buraya ajanin asil isini yapacak kodlari gelecek
        print("Activity Protector: Sistem trafigi izleniyor...")