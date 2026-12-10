# -*- coding: utf-8 -*-
"""sosyal_imece_osint_bridge.py testleri — theHarvester/SpiderFoot KURULU
OLMADAN ve ağa çıkmadan geçer (subprocess.run patch'lenir, araci_bul sahte).

Bes güvenlik kuralinin karsiligi:
  1 shell=False + argv listesi  2 hedef normalizasyonu  3 fail-closed izin listesi
  4 dry-run varsayilan + cift anahtar  5 PII/sizinti korumasi (denetim kaydi)

Calistirma:  python tests\\test_sosyal_imece_osint.py
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sosyal_imece_osint_bridge as m  # noqa: E402

SAHTE_YOL = lambda ad: "C:/fakeli/bin/" + ad  # noqa: E731
KOPRU = m.SosyalImeceOSINTKoprusu
IZE = ["sosyalimece.org", "uteykder.org.tr", "UTEYKDER"]


class _Koosturucu:
    """subprocess.run yerine gecer: cagri sayisini ve kwargs'i tutar."""

    def __init__(self, returncode=0, stdout="found", stderr="", kucuk=None):
        self.cagri = 0
        self.son_args = None
        self.son_kwargs = None
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.kucuk = kucuk

    def __call__(self, plan, *args, **kwargs):
        self.cagri += 1
        self.son_args = args
        self.son_kwargs = kwargs
        if self.kucuk is not None:
            raise self.kucuk
        return mock.Mock(returncode=self.returncode, stdout=self.stdout,
                         stderr=self.stderr)


def _kopru(izinli=IZE, tmp=None, araci_bul=SAHTE_YOL, islem_izni=None):
    return KOPRU(calisma_klasoru=tmp or Path.cwd(),
                 izinli_liste=izinli, araci_bul=araci_bul,
                 islem_izni=islem_izni)


class HedefNormalizasyonu(unittest.TestCase):
    def test_alan_normalizasyon(self):
        self.assertEqual(m.alan_normalize("  SosyalImeCe.ORG. "), "sosyalimece.org")
        self.assertEqual(m.alan_normalize("BLOG.uteykder.org.tr"),
                         "blog.uteykder.org.tr")

    def test_kabuk_metasi_iceren_hedefler_reddedilir(self):
        for kotu in ["x.org; calc", "x.org && calc", "x.org|whoami", "x.org`id`",
                     "a$(whoami).org", "x.org\\", "x.org/", "http://x.org",
                     "uye@x.org", "-d", "--file=/etc/passwd", "x.org\nrm -rf /",
                     "x..org", ".x.org", "x-.org", "-x.org", "", "localhost"]:
            with self.assertRaises(m.OsintHatasi, msg=repr(kotu)):
                m.alan_normalize(kotu)

    def test_kurum_adi_normalizasyon(self):
        self.assertEqual(m.kurum_normalize("  UTEYKDER  "), "uteykder")
        self.assertEqual(m.kurum_normalize("Küresel  Imece Dernegi"),
                         "küresel imece dernegi")
        for kotu in ["Dernek; rm -rf /", "Dernek`x`", "Dernek$(x)", "Dernek|ls",
                     "Dernek/../x", "-Dernek", "", " "]:
            with self.assertRaises(m.OsintHatasi, msg=repr(kotu)):
                m.kurum_normalize(kotu)

    def test_hedef_normalize_tur_ayirir(self):
        self.assertEqual(m.hedef_normalize("SosyalImeCe.ORG"), ("alan", "sosyalimece.org"))
        self.assertEqual(m.hedef_normalize("UTEYKDER"), ("kurum", "uteykder"))

    def test_uzunluk_ve_etiket_siniri(self):
        with self.assertRaises(m.OsintHatasi) as ctx:
            m.alan_normalize(("a" * 70 + ".") * 5)
        self.assertEqual(ctx.exception.kod, "hedef_uzun")
        with self.assertRaises(m.OsintHatasi) as ctx:
            m.alan_normalize("b" * 64 + ".org")
        self.assertEqual(ctx.exception.kod, "hedef_format")


class IzinListesi(unittest.TestCase):
    def test_nokta_sinirinda_alt_alan(self):
        izinli = m.izinli_hedefler(lambda k: "sosyalimece.org")
        self.assertTrue(m.izinli_mi("alan", "sosyalimece.org", izinli))
        self.assertTrue(m.izinli_mi("alan", "blog.sosyalimece.org", izinli))
        self.assertFalse(m.izinli_mi("alan", "sosyalimece.org.evil.net", izinli))
        self.assertFalse(m.izinli_mi("alan", "evil-sosyalimece.org", izinli))

    def test_kurum_birebir_eslesir(self):
        izinli = {"alan": [], "kurum": ["uteykder"]}
        self.assertTrue(m.izinli_mi("kurum", "uteykder", izinli))
        self.assertFalse(m.izinli_mi("kurum", "uteykder2", izinli))

    def test_varsayilan_listede_kendi_alanlari_var(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            izinli = m.izinli_hedefler()
        self.assertIn("sosyalimece.org", izinli["alan"])
        self.assertIn("uteykder.org.tr", izinli["alan"])

    def test_ortam_listesi_varsayilani_ezer(self):
        with mock.patch.dict(os.environ, {m.ALAN_IZINLI: "A.ORG , b.org,"}):
            self.assertEqual(m.izinli_hedefler()["alan"], ["a.org", "b.org"])

    def test_bozuk_girdi_varsayilana_dusmez(self):
        with mock.patch.dict(os.environ, {m.ALAN_IZINLI: "x.org; rm -rf /"}):
            with self.assertRaises(m.OsintHatasi):
                m.izinli_hedefler()


class Planlar(unittest.TestCase):
    def test_argv_listesi_ve_shell_yok(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = _kopru(tmp=tmp).plan_theharvester("SosyalImeCe.ORG.")
            self.assertIsInstance(plan, list)
            self.assertTrue(all(isinstance(parca, str) for parca in plan))
            self.assertEqual(plan[0], "C:/fakeli/bin/theHarvester")
            self.assertEqual(plan[plan.index("-d") + 1], "sosyalimece.org")
            for bayrak in ("-f", "-s"):
                self.assertTrue(plan[plan.index(bayrak) + 1].startswith(
                    str(Path(tmp) / "data" / "osint")))

    def test_limit_kapilari(self):
        k = _kopru()
        self.assertEqual(k.plan_theharvester("sosyalimece.org", limit=1)[3:5],
                         ["-l", "1"])
        for kotu in (0, -5, 501, "abc", None):
            with self.assertRaises(m.OsintHatasi, msg=repr(kotu)):
                k.plan_theharvester("sosyalimece.org", limit=kotu)

    def test_kaynak_allowlist(self):
        k = _kopru()
        self.assertIn("crtsh", k.plan_theharvester("sosyalimece.org", kaynak="CRTSH"))
        for kotu in ("bing-sildim", "evil; rm", "-o", ""):
            with self.assertRaises(m.OsintHatasi, msg=repr(kotu)):
                k.plan_theharvester("sosyalimece.org", kaynak=kotu)

    def test_izinli_olmayan_hedef_reddedilir(self):
        with self.assertRaises(m.OsintHatasi) as ctx:
            _kopru().plan_theharvester("google.com")
        self.assertEqual(ctx.exception.kod, "izinli_degil")

    def test_bos_liste_her_seyi_kilitler(self):
        with self.assertRaises(m.OsintHatasi) as ctx:
            _kopru(izinli=[]).plan_theharvester("sosyalimece.org")
        self.assertEqual(ctx.exception.kod, "izin_listesi_bos")

    def test_kurum_adi_yalniz_basina_taranamaz(self):
        with self.assertRaises(m.OsintHatasi) as ctx:
            _kopru().plan_theharvester("UTEYKDER")
        self.assertEqual(ctx.exception.kod, "kurum_alan_gerekli")

    def test_spiderfoot_argv_ve_modul_kapisi(self):
        k = _kopru()
        plan = k.plan_spiderfoot("blog.sosyalimece.org", "sfp_dns, SFP_WHOIS")
        self.assertEqual(plan[plan.index("-s") + 1], "blog.sosyalimece.org")
        self.assertEqual(plan[plan.index("-m") + 1], "sfp_dns,sfp_whois")
        self.assertEqual(plan[-2:], ["-o", "json"])
        for kotu in ("sfp_dns;calc", "dns", "sfp_dns -o x", "", "sfp_" + "z" * 50):
            with self.assertRaises(m.OsintHatasi, msg=repr(kotu)):
                k.plan_spiderfoot("sosyalimece.org", kotu)

    def test_arac_kurulu_degilse_arac_yok(self):
        k = _kopru(araci_bul=lambda ad: None)
        with self.assertRaises(m.OsintHatasi) as ctx:
            k.plan_theharvester("sosyalimece.org")
        self.assertEqual(ctx.exception.kod, "arac_yok")


class Kosum(unittest.TestCase):
    def test_dry_run_varsayilan_subprocess_hic_cagrilmaz(self):
        with tempfile.TemporaryDirectory() as tmp:
            k, cal = _kopru(tmp=tmp), _Koosturucu()
            with mock.patch.object(subprocess, "run", cal):
                r = k.theharvester_tara("sosyalimece.org")
            self.assertEqual(r["mod"], "kuru")
            self.assertEqual(r["status"], "kuru_kosum")
            self.assertEqual(cal.cagri, 0)

    def test_cift_anahtar_izin_yazmadan_kuruya_duser(self):
        with tempfile.TemporaryDirectory() as tmp:
            k, cal = _kopru(tmp=tmp, islem_izni=""), _Koosturucu()
            with mock.patch.object(subprocess, "run", cal):
                r = k.theharvester_tara("sosyalimece.org", dry_run=False)
            self.assertEqual(r["mod"], "kuru")
            self.assertTrue(r["zorlanmis_kuru"])
            self.assertEqual(cal.cagri, 0)
            self.assertIn(m.ALAN_IZNI, r["sebep"])

    def test_cift_anahtar_acikken_shell_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp, islem_izni=m.IZIN_DEGERI)
            cal = _Koosturucu()
            with mock.patch.object(subprocess, "run", cal):
                r = k.theharvester_tara("sosyalimece.org", dry_run=False)
            self.assertEqual(cal.cagri, 1)
            self.assertIs(cal.son_kwargs["shell"], False)
            self.assertIsInstance(cal.son_kwargs["cwd"], str)
            self.assertEqual(r["mod"], "gercek")
            self.assertEqual(r["status"], "ok")

    def test_spiderfoot_canli_yol_da_shell_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp, islem_izni=m.IZIN_DEGERI)
            cal = _Koosturucu()
            with mock.patch.object(subprocess, "run", cal):
                k.spiderfoot_tara("sosyalimece.org", dry_run=False)
            self.assertIs(cal.son_kwargs["shell"], False)

    def test_sifir_disi_returncode_hata_sayilmaz(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp, islem_izni=m.IZIN_DEGERI)
            with mock.patch.object(subprocess, "run", _Koosturucu(returncode=1)):
                r = k.theharvester_tara("sosyalimece.org", dry_run=False)
            self.assertEqual(r["status"], "arac_sifir_disi")
            self.assertEqual(r["ret_kodu"], 1)

    def test_zaman_asimi_ve_oserror(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp, islem_izni=m.IZIN_DEGERI)
            kucuk = subprocess.TimeoutExpired(cmd=["theHarvester"], timeout=1)
            with mock.patch.object(subprocess, "run", _Koosturucu(kucuk=kucuk)):
                r = k.theharvester_tara("sosyalimece.org", dry_run=False)
            self.assertEqual(r["sebep"], "zaman_asimi")
            with mock.patch.object(subprocess, "run",
                                   _Koosturucu(kucuk=OSError("yok"))):
                r = k.theharvester_tara("sosyalimece.org", dry_run=False)
            self.assertEqual(r["status"], "error")
            self.assertIn("çalıştırılamadı", r["sebep"])


class PIIKorumasi(unittest.TestCase):
    def _satirlar(self, tmp):
        dosya = Path(tmp) / "data" / "osint" / m._DENETIM_DOSYASI
        if not dosya.exists():
            return []
        return [json.loads(s) for s in
                dosya.read_text(encoding="utf-8").splitlines() if s.strip()]

    def test_denetim_kaydi_alti_alan_tapir(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp, islem_izni=m.IZIN_DEGERI)
            with mock.patch.object(subprocess, "run", _Koosturucu()):
                k.theharvester_tara("sosyalimece.org", dry_run=False)
            k.spiderfoot_tara("google.com")           # izinli_degil -> red kaydi
            k.theharvester_tara("UTEYKDER")            # kurum_alan_gerekli
            satirlar = self._satirlar(tmp)
            self.assertGreaterEqual(len(satirlar), 3)
            for kayit in satirlar:
                self.assertLessEqual(set(kayit), {"zaman", "arac", "hedef", "mod",
                                                  "status", "ret_kodu", "sebep"})

    def test_kayitta_eposta_tel_sira_ve_anahtar_yok(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp, islem_izni=m.IZIN_DEGERI)
            cal = _Koosturucu(stdout="Found: a@b.org, +905551112233, ya da e-posta listesi")
            with mock.patch.object(subprocess, "run", cal):
                k.theharvester_tara("sosyalimece.org", dry_run=False)
            yum = json.dumps(self._satirlar(tmp), ensure_ascii=False)
            self.assertNotIn("a@b.org", yum)
            self.assertNotIn("5551112233", yum)
            self.assertNotIn("@", yum)
            self.assertNotIn(m.ALAN_IZNI, yum)
            self.assertNotIn("ACIK", yum)

    def test_cikti_dizini_data_osint_altinda(self):
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp)
            self.assertEqual(k.cikti_dizini,
                             (Path(tmp) / "data" / "osint").resolve())

    def test_sqlite_db_yazilmiyor(self):
        # Koprunun DB katmani yok; bu yuzden veri tabani dosyasi olusturmuyor.
        with tempfile.TemporaryDirectory() as tmp:
            k = _kopru(tmp=tmp, islem_izni=m.IZIN_DEGERI)
            with mock.patch.object(subprocess, "run", _Koosturucu()):
                k.theharvester_tara("sosyalimece.org", dry_run=False)
            kalan = sorted(p.name for p in Path(tmp).rglob("*") if p.is_file())
            self.assertTrue(all(not ad.endswith(".db") for ad in kalan), kalan)


class Arayuz(unittest.TestCase):
    def test_durum_sirma_ve_anahitar_degeri_bastirilmaz(self):
        k = _kopru()
        d = k.durum()
        self.assertIn("sosyalimece.org", d["izinli_alanlar"])
        self.assertIn("uteykder", d["izinli_kurumlar"])
        self.assertFalse(d["canli_izin"])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main(["--durum"]), 0)
        self.assertFalse(json.loads(out.getvalue())["canli_izin"])

    def test_hedef_olmadan_cikis_2(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main([]), 2)
        self.assertEqual(json.loads(out.getvalue())["ret_kodu"], "hedef_bos")

    def test_cli_kuru_kosum_donuyor(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(m, "SosyalImeceOSINTKoprusu",
                                   lambda: _kopru(tmp=tmp)):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    kod = m.main(["--hedef", "sosyalimece.org"])
            self.assertEqual(kod, 0)
            self.assertEqual(json.loads(out.getvalue())["mod"], "kuru")

    def test_cli_izinli_olmayan_hedef_cikis_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(m, "SosyalImeceOSINTKoprusu",
                                   lambda: _kopru(tmp=tmp)):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    kod = m.main(["--hedef", "ornek-diger.org"])
            self.assertEqual(kod, 1)
            self.assertEqual(json.loads(out.getvalue())["ret_kodu"], "izinli_degil")


if __name__ == "__main__":
    unittest.main(verbosity=2)
