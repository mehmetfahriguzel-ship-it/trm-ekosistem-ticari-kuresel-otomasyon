# -*- coding: utf-8 -*-
"""ASCII porte (5 cizgi) nota uretici — KLASIK_GITAR_PORTE_NOTALARI.txt olusturur."""
import os

# step: porte ustundeki diatonik konum. staff cizgileri: 0,2,4,6,8 (E4..F5)
# space'ler tek sayilar. Disinda ledger gerekir.
NOTALAR = {
    'G3':-5,'A3':-4,'B3':-3,'C4':-2,'D4':-1,
    'E4':0,'F4':1,'G4':2,'A4':3,'B4':4,
    'C5':5,'D5':6,'E5':7,'F5':8,'G5':9,'A5':10,'B5':11,'C6':12,
}
CIIZGI = {0,2,4,6,8}

def porte(melodi, baslik, alt_notlar=None):
    """melodi: [(nota_adi, sus_etiketi)] — sus_etiketi: 'ceyrek','ikilik','birlik'"""
    # sutun genisligi: nota basina 4 karakter (nota+sap+bosluk)
    genislik = 4
    # her nota icin adim bul
    adimlar = []
    for ad, sus in melodi:
        n = ad.lstrip('#b')
        step = NOTALAR.get(n)
        if step is None: step = 4
        adimlar.append((ad, step, sus))
    ust = max([s for _,s,_ in adimlar] + [8]) + 2
    alt = min([s for _,s,_ in adimlar] + [0]) - 2
    satir_sayisi = ust - alt + 1
    # satir indexi: step -> satir (ustten asagi)
    # her nota icin sutunlar
    toplam_sutun = len(adimlar) * genislik + 6
    grid = [[' ']*toplam_sutun for _ in range(satir_sayisi)]
    def satir(step): return ust - step
    # staff cizgileri
    for step in sorted(CIIZGI):
        if alt <= step <= ust:
            r = satir(step)
            for c in range(3, toplam_sutun-3):
                grid[r][c] = '─'
    # sol anahtari sembolu (basit)
    r0 = satir(4); grid[r0][1] = '𝄞'
    # notalar
    for i,(ad, step, sus) in enumerate(adimlar):
        cx = 4 + i*genislik + 1
        r = satir(step)
        # ledger cizgileri (staff disi)
        if step < 0 or step > 8:
            for dc in (-2,-1,1,2):
                cc = cx+dc
                if 0 <= cc < toplam_sutun: grid[r][cc] = '─'
        # nota basi
        grid[r][cx] = '●'
        # sus (sap) — porte ustunde yukari, altinda asagi
        if step >= 4:
            for rr in range(r-1, max(0, r-5), -1):
                if grid[rr][cx+1] == ' ': grid[rr][cx+1] = '│'
                else: break
        else:
            for rr in range(r+1, min(satir_sayisi, r+5)):
                if grid[rr][cx+1] == ' ': grid[rr][cx+1] = '│'
                else: break
        # diyez/isaret
        if ad.startswith('#'):
            grid[r][cx-1] = '#'
        # sus suresi isareti (alt satir)
        sus_harf = {'ceyrek':'q','ikilik':'h','birlik':'w','baglanti':'-'}.get(sus,'')
        if sus_harf:
            grid[min(satir_sayisi-1, r+6)][cx] = sus_harf
    satirlar = [''.join(row).rstrip() for row in grid]
    # nota isimleri altta
    isimler = '   ' + ' '.join(f"{ad:>4}" for ad,_,_ in adimlar)
    return "\n".join([baslik, ''] + satirlar + ['', isimler, ''])


cikti = []
cikti.append("="*66)
cikti.append("KLASIK GITAR — PORTE (5 CIZGI) NOTALARI")
cikti.append("Olcu: Treble clef (sol anahtar) | Birim: her sutun = 1 nota")
cikti.append("Sus: q=ceyrek  h=ikilik  w=birlik  -=baglanti")
cikti.append("="*66 + "\n")

# 1) G MAJOR GAM (2 oktav asagi-yukari)
cikti.append(porte([
    ('G4','ceyrek'),('A4','ceyrek'),('B4','ceyrek'),('C5','ceyrek'),
    ('D5','ceyrek'),('E5','ceyrek'),('F#5','ceyrek'),('G5','ceyrek'),
], "ORNEK 1 — G MAJOR GAM (Fa# = diyez)\n"))

# 2) ODE TO JOY (Beethoven 9. Senfoni — public domain)
cikti.append(porte([
    ('E4','ceyrek'),('E4','ceyrek'),('F4','ceyrek'),('G4','ceyrek'),
    ('G4','ceyrek'),('F4','ceyrek'),('E4','ceyrek'),('D4','ceyrek'),
    ('C4','ceyrek'),('C4','ceyrek'),('D4','ceyrek'),('E4','ceyrek'),
    ('E4','ikilik'),('D4','ikilik'),('D4','birlik'),
], "ORNEK 2 — ODE TO JOY (ilk 2 fraz)\n"))

# 3) TWINKLE TWINKLE LITTLE STAR
cikti.append(porte([
    ('C4','ceyrek'),('C4','ceyrek'),('G4','ceyrek'),('G4','ceyrek'),
    ('A4','ceyrek'),('A4','ceyrek'),('G4','ikilik'),
    ('F4','ceyrek'),('F4','ceyrek'),('E4','ceyrek'),('E4','ceyrek'),
    ('D4','ceyrek'),('D4','ceyrek'),('C4','ikilik'),
], "ORNEK 3 — TWINKLE TWINKLE LITTLE STAR\n"))

# 4) BACH BOURREE acilis (E minor, ilk 8 nota)
cikti.append(porte([
    ('B3','ceyrek'),('A3','ceyrek'),('B3','ceyrek'),('E4','ceyrek'),
    ('G4','ceyrek'),('F#4','ceyrek'),('E4','ceyrek'),('D4','ceyrek'),
    ('C4','ceyrek'),('B3','ceyrek'),('C4','ceyrek'),('D4','ceyrek'),
], "ORNEK 4 — BACH BOURREE (ilk 12 nota, E minör)\n"))

cikti.append("="*66)
cikti.append("DIKKAT: # isareti diyez (F#), b isareti bemol.")
cikti.append("Portedeki ● = nota basi, │ = sus, ─ = porte cizgisi.")
cikti.append("="*66)

p = r"C:\Users\Habitat\Desktop\KLASIK_GITAR_PORTE_NOTALARI.txt"
open(p, "w", encoding="utf-8").write("\n".join(cikti))
print("yazildi:", p)
