# -*- coding: utf-8 -*-
"""guvenlik_kapisi testleri — ağa çıkmadan, geçici klasörde kanıt üretir.

Calistirma:  python test_guvenlik_kapisi.py
"""
import contextlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

MOD_YOL = Path(__file__).resolve().parent / "guvenlik_kapisi.py"
SAHTE_PEM = ("-----BEGIN PRIVATE KEY-----\n"
             "REdVTVlL19BUVRSQU5TVEVGSVpMSVZFT1VUWVpMTVZFT1VUWVpL\n"
             "-----END PRIVATE KEY-----\n")
SAHTE_ANAHTAR = "sk-or-v1-fakevalue-9f3c1a77b5d24e8a0c6b"


def _mod_yukle():
    spec = importlib.util.spec_from_file_location("sosyal_imece_guvenlik_kapisi", MOD_YOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Kapitest(unittest.TestCase):
    def setUp(self):
        self.kok = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.kok, ignore_errors=True)
        self.kapici = _mod_yukle()

    def _kur(self, goreli, icerik):
        yol = self.kok / goreli
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(icerik, encoding="utf-8")
        return yol

    def _sahte_index(self, *adlar):
        """calistir()'in git yerine kullanacagi liste (goreli -> Path)."""
        yollar = [(a, self.kok / a) for a in adlar]
        self.kapici.izlenen_yollar = lambda kok=None: yollar
        return yollar

    def _calistir(self, argv=None):
        akis = io.StringIO()
        with contextlib.redirect_stdout(akis):
            cikis = self.kapici.calistir(argv or [], kok=self.kok)
        return cikis, akis.getvalue()

    # ---- temel davranislar -------------------------------------------------
    def test_temiz_depo_sifir_doner(self):
        self._kur("app.py", "print('merhaba')\n")
        self._sahte_index("app.py")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 0, metin)

    def test_bos_liste_bes_doner(self):
        self.kapici.izlenen_yollar = lambda kok=None: []
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 5, metin)

    # ---- mahrem yollar -----------------------------------------------------
    def test_hizmet_hesabi_jsonu_kritik_sayilir(self):
        self._kur("service_account.json", json.dumps(
            {"type": "service_account", "private_key": SAHTE_PEM}, indent=1))
        self._sahte_index("service_account.json")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 4, metin)          # mahrem yol + sır literali
        self.assertIn("hizmet-hesabi", metin)

    def test_sanal_ortam_yalnizca_gurultudur(self):
        self._kur(".venv/lib/x.py", "print(1)\n")
        self._sahte_index(".venv/lib/x.py")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 0, metin)
        self.assertIn("sanal-ortam", metin)
        self.assertIn("GURULTU", metin)

    def test_uye_arsivinde_kisi_adi_yayinlanmaz(self):
        self._kur("UTEYKDER_FAHRI_UYE_ARSIVI/AYSE_YILMAZ.csv", "ad,soyad\nAyşe,Yılmaz\n")
        self._sahte_index("UTEYKDER_FAHRI_UYE_ARSIVI/AYSE_YILMAZ.csv")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 2, metin)
        self.assertNotIn("Ayşe", metin)
        self.assertNotIn("AYSE_YILMAZ", metin)
        self.assertIn("uye_arsivi/…", metin.lower())

    # ---- sır literalleri ---------------------------------------------------
    def test_gomulu_anahtar_degeri_hicbir_satirda_gorunmez(self):
        self._kur("config.py", f'OPENROUTER_API_KEY = "{SAHTE_ANAHTAR}"\n')
        self._sahte_index("config.py")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 3, metin)
        self.assertIn("OPENROUTER_API_KEY", metin)
        self.assertNotIn(SAHTE_ANAHTAR, metin)
        self.assertIn(f"uzunluk={len(SAHTE_ANAHTAR)}", metin)

    def test_sablon_deger_gercek_sir_sayilmaz(self):
        self._kur("settings.py", 'API_KEY = "your_api_key_here_placeholder"\n')
        self._sahte_index("settings.py")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 0, metin)

    def test_pem_basligi_uzunlukla_raporlanir(self):
        self._kur("deploy/keylar.txt", SAHTE_PEM)
        self._sahte_index("deploy/keylar.txt")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 3, metin)
        self.assertIn("kural=pem-anahtar", metin)
        self.assertNotIn("PRIVATE KEY-----", metin)   # literalin kendisi yazılmaz

    def test_tests_altindaki_sablon_turu_dusurmez(self):
        self._kur("tests/fixtures/ornek.py", f'ANALYZER_TOKEN = "{SAHTE_ANAHTAR}"\n')
        self._sahte_index("tests/fixtures/ornek.py")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 0, metin)

    # ---- bayraklar ---------------------------------------------------------
    def test_mahrem_okuma_yok_icerigi_okumez(self):
        self._kur(".env/kod.txt", f'OPENROUTER_API_KEY = "{SAHTE_ANAHTAR}"\n')
        self._sahte_index(".env/kod.txt")
        cikis, metin = self._calistir(["--mahrem-okuma-yok"])
        self.assertEqual(cikis, 2, metin)             # yalnız yol ihlali
        self.assertNotIn("OPENROUTER_API_KEY", metin)  # içerik okunmadı için alan adı yok

    def test_kati_modda_kimlik_izi_turu_dusurur(self):
        self._kur("site.html", "<a href='mailto:iletisim@ornek-kurum.com'>bize yazın</a>\n")
        self._sahte_index("site.html")
        self.assertEqual(self._calistir()[0], 0)
        self.assertEqual(self._calistir(["--kati"])[0], 2)

    def test_ci_modu_bulgu_satirini_onla_sinirlar(self):
        for i in range(15):
            self._kur(f"mod{i}.py", f'ANAHTAR_{i} = "{SAHTE_ANAHTAR}{i}"\n')
        self._sahte_index(*[f"mod{i}.py" for i in range(15)])
        _, metin = self._calistir(["--ci"])
        self.assertEqual(len([s for s in metin.splitlines() if "[SIR]" in s]), 10)

    # ---- listeleme dususu --------------------------------------------------
    def test_git_yoksa_disk_taramasina_duser(self):
        self._kur("derin/alt/service_account.json", json.dumps({"private_key": SAHTE_PEM}))
        self.kapici.izlenen_yollar = lambda kok=None: None
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 4, metin)


if __name__ == "__main__":
    unittest.main(verbosity=2)
