# -*- coding: utf-8 -*-
"""iz_temizleme_ajani testleri — gecici klasorde, gercek depoya dokanmadan.

Calistirma:  python test_iz_temizleme_ajani.py
"""
import contextlib
import importlib.util
import io
import shutil
import tempfile
import unittest
from pathlib import Path

MOD_YOL = Path(__file__).resolve().parent / "iz_temizleme_ajani.py"


def _mod_yukle():
    spec = importlib.util.spec_from_file_location("sosyal_imece_iz_ajani", MOD_YOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TemizlikTest(unittest.TestCase):
    def setUp(self):
        self.kok = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.kok, ignore_errors=True)
        self.ajan = _mod_yukle()
        self.ajan.izlenen_seti = lambda kok=None: set()

    def _kur(self, goreli, icerik="veri"):
        yol = self.kok / goreli
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(icerik, encoding="utf-8")
        return yol

    def _calistir(self, argv=None):
        akis = io.StringIO()
        with contextlib.redirect_stdout(akis):
            cikis = self.ajan.calistir(argv or [], kok=self.kok)
        return cikis, akis.getvalue()

    def _adaylar(self):
        bulgu, reddedilen = self.ajan.siniflandir(self.kok, set())
        return {b["goreli"] for b in bulgu}, set(reddedilen)

    # ---- kuru kosum --------------------------------------------------------
    def test_kuru_kosum_hicbir_seyi_silmez(self):
        self._kur("moduller/__pycache__/mod.cpython-311.pyc", "ik")
        self._kur("gecici/a.tmp", "xyz")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 0, metin)
        self.assertTrue((self.kok / "gecici/a.tmp").exists())
        self.assertIn("2 dosya", metin)
        self.assertFalse((self.kok / "_imha_kuyrugu").exists())

    def test_bos_depo_sifir_doner(self):
        self._kur("app.py", "print(1)")
        cikis, metin = self._calistir()
        self.assertEqual(cikis, 0, metin)
        self.assertIn("Temizlenecek", metin)

    # ---- koruma kurallari --------------------------------------------------
    def test_izlenen_dosyaya_dokunulmaz(self):
        self._kur("cache/a.tmp", "veri")
        self.ajan.izlenen_seti = lambda kok=None: {"cache/a.tmp"}
        cikis, metin = self._calistir(["--uygula"])
        self.assertEqual(cikis, 0, metin)
        self.assertTrue((self.kok / "cache/a.tmp").exists())
        self.assertIn("Aday artifact: 0", metin)

    def test_yasakli_yollar_aday_olamaz(self):
        self._kur(".venv/lib/mod.pyc", "ik")
        self._kur("logs/calisma.log.tmp", "gizli log kopyasi")
        self._kur("UTEYKDER_UYE_BELGELER/liste.csv.tmp", "uye verisi")
        self._kur("service_account.json.tmp", "{\"private_key\": ...}")
        self._kur("anahtar.pem", "----")
        aday, reddedilen = self._adaylar()
        self.assertNotIn(".venv/lib/mod.pyc", aday)          # yuruyuse bile girmez
        self.assertIn("uteykder_uye_belgeler/liste.csv.tmp", reddedilen)
        self.assertIn("service_account.json.tmp", reddedilen)
        self.assertIn("logs/calisma.log.tmp", reddedilen)
        for goreli in (".venv/lib/mod.pyc", "logs/calisma.log.tmp",
                       "UTEYKDER_UYE_BELGELER/liste.csv.tmp", "service_account.json.tmp"):
            self.assertTrue((self.kok / Path(*Path(goreli).parts)).exists(), goreli)

    def test_git_listesi_yoksa_hicbir_sey_uygulanmaz(self):
        self._kur("gecici/a.tmp", "veri")
        self.ajan.izlenen_seti = lambda kok=None: None
        cikis, metin = self._calistir(["--uygula"])
        self.assertEqual(cikis, 5, metin)
        self.assertTrue((self.kok / "gecici/a.tmp").exists())

    def test_ci_kuru_kosumdur_silmez(self):
        self._kur("gecici/a.tmp", "veri")
        cikis, metin = self._calistir(["--ci"])
        self.assertEqual(cikis, 0, metin)
        self.assertTrue((self.kok / "gecici/a.tmp").exists())

    # ---- karantina / kaynakli silme ----------------------------------------
    def test_uygula_karantinaya_tasir_ve_kayit_birakir(self):
        self._kur("gecici/Arşiv.tmp", "gizli-icerik")
        cikis, metin = self._calistir(["--uygula"])
        self.assertEqual(cikis, 0, metin)
        self.assertFalse((self.kok / "gecici/Arşiv.tmp").exists())
        kuyruk = list((self.kok / "_imha_kuyrugu").rglob("Arşiv.tmp"))
        self.assertEqual(len(kuyruk), 1)                        # silinmedi, tasindi
        self.assertEqual(kuyruk[0].read_text(encoding="utf-8"), "gizli-icerik")
        manifesto = list((self.kok / "_guvenlik_izleri").glob("temizlik_*.md"))
        self.assertEqual(len(manifesto), 1)
        govde = manifesto[0].read_text(encoding="utf-8")
        self.assertIn("gecici/arşiv.tmp", govde)
        self.assertNotIn("gizli-icerik", govde)                 # içerik yazılmaz
        self.assertIn("| sha256 ön eki |", govde)

    def test_kaynakli_silme_serbest_kategorileri_siler_kaydi_korur(self):
        self._kur("moduller/__pycache__/mod.pyc", "ik")
        self._kur("PyWhatKit_DB.txt", "telefon gecmisi")
        cikis, metin = self._calistir(["--uygula", "--kaynakli-sil"])
        self.assertEqual(cikis, 0, metin)
        self.assertFalse((self.kok / "moduller/__pycache__/mod.pyc").exists())
        self.assertFalse((self.kok / "PyWhatKit_DB.txt").exists())
        self.assertEqual(len(list((self.kok / "_imha_kuyrugu").rglob("PyWhatKit_DB.txt"))), 1)
        self.assertEqual(len(list((self.kok / "_imha_kuyrugu").rglob("mod.pyc"))), 0)

    def test_manifesto_kok_ici_yazilir_modul_yoluna_degil(self):
        self._kur("gecici/a.tmp", "veri")
        with contextlib.redirect_stdout(io.StringIO()):
            self.ajan.calistir(["--uygula"], kok=self.kok)
        self.assertFalse(Path(MOD_YOL).parent.joinpath("_guvenlik_izleri").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
