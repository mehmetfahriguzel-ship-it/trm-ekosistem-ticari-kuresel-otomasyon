# -*- coding: utf-8 -*-
import os, asyncio, json, urllib.request, edge_tts
from moviepy.editor import VideoFileClip, ImageClip, AudioFileClip, TextClip, CompositeVideoClip
from PIL import Image

class AvatarFabrikasi:
    def __init__(self):
        self.data = "data"
        self.avatars = "data/avatars"
        self.out = "data/avatar_videolari"
        os.makedirs(self.out, exist_ok=True)

    def senaryo_yaz(self, prompt, kelime=60):
        # Basit senaryo (OpenRouter entegrasyonu isterseniz ekleriz)
        return f"{prompt}. Doğal koruma ve gün boyu ferahlık sunar. Cilt dostu yumuşaklığı ile ailenizin güvenliği için özel olarak tasarlandı."

    async def ses_ve_zaman(self, metin):
        ses_yol = os.path.join(self.data, "avatar_ses.mp3")
        com = edge_tts.Communicate(metin, "tr-TR-AhmetNeural")
        kelimeler = []
        with open(ses_yol, "wb") as f:
            async for chunk in com.stream():
                if chunk["type"] == "audio": f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    kelimeler.append({"start": chunk["offset"]/1e7, "dur": chunk["duration"]/1e7, "text": chunk["text"]})
        return ses_yol, kelimeler

    def altyazi_satirlari(self, kelimeler, kelime_basina=3):
        satirlar, grup = [], []
        for k in kelimeler:
            grup.append(k)
            if len(grup) >= kelime_basina:
                satirlar.append({"start": grup[0]["start"], "end": grup[-1]["start"]+grup[-1]["dur"], "text": " ".join(w["text"] for w in grup)})
                grup = []
        if grup: satirlar.append({"start": grup[0]["start"], "end": grup[-1]["start"]+grup[-1]["dur"], "text": " ".join(w["text"] for w in grup)})
        return satirlar

    def avatar_konustur(self, foto, ses):
        # SadTalker'ı dene, hata verirse sessizce None döndür (Plan B devreye girer)
        try:
            if os.path.exists("SadTalker/inference.py"):
                yol = os.path.join(self.out, "avatar_konusan.mp4")
                os.system(f'cd SadTalker && python inference.py --driven_audio "{os.path.abspath(ses)}" --source_image "{os.path.abspath(foto)}" --result_dir "{os.path.abspath(self.out)}" --still >nul 2>&1')
                for f in os.listdir(self.out):
                    if f.endswith(".mp4") and "konusan" in f:
                        return os.path.join(self.out, f)
        except Exception:
            pass
        return None

    def video_uret(self, prompt):
        print(f"\n🎬 FABRİKA: {prompt}")
        metin = self.senaryo_yaz(prompt)
        print(f"📝 Senaryo hazır.")
        
        ses, kelimeler = asyncio.get_event_loop().run_until_complete(self.ses_ve_zaman(metin))
        satirlar = self.altyazi_satirlari(kelimeler)

        foto = next((os.path.join(self.avatars,f) for f in sorted(os.listdir(self.avatars)) if f.lower().endswith((".jpg",".png",".jpeg"))), None)
        if not foto: 
            print("❌ data/avatars içine en az 1 adet .jpg fotoğrafı koyun!")
            return None

        ses_klip = AudioFileClip(ses)
        konusan = self.avatar_konustur(foto, ses)
        
        if konusan:
            print("🗣️ Avatar: GERÇEK DUDAK SENKRONU (SadTalker)")
            taban = VideoFileClip(konusan)
        else:
            print("ℹ️ Avatar: SİNEMATİK ZOOM + ALTYAZI (SadTalker atlandı, kararlı mod)")
            taban = ImageClip(foto, duration=ses_klip.duration).resize(lambda t: 1.0 + (0.04 * (t / ses_klip.duration)))

        FONT = "C:/Windows/Fonts/arialbd.ttf"
        altyazilar = []
        for s in satirlar:
            tc = TextClip(s["text"], fontsize=44, font=FONT, color="white", stroke_color="black", stroke_width=2, method="caption", size=(min(1080, taban.w-80), None), align="center")
            altyazilar.append(tc.set_position(("center", "center")).set_start(s["start"]).set_end(s["end"]))

        final = CompositeVideoClip([taban.set_audio(ses_klip)] + altyazilar, size=(taban.w, taban.h))
        guvenli_ad = "".join(x for x in prompt if x.isalnum() or x in (" ", "_")).rstrip()
        yol = os.path.join(self.out, f"TRM_{guvenli_ad[:25]}.mp4")
        
        print("⚙️ Render alınıyor...")
        final.write_videofile(yol, fps=24, codec="libx264", audio_codec="aac", preset="medium", verbose=False, logger=None)
        print(f"✅ ÇIKTI: {yol}")
        return yol

if __name__ == "__main__":
    import sys
    AvatarFabrikasi().video_uret(" ".join(sys.argv[1:]) or "Arız Ped tanıtım")