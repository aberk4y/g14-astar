"""Çalıştırma: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path
from random import Random

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
import deney
from arama import astar
from evrim import POP, AgirlikTemsili, FormulTemsili, ara, uygunluk
from labirent import Labirent, labirent_uret
from sezgiseller import Ozellik, agirlikli, dugum, manhattan, ucs


class Testler(unittest.TestCase):
    def test_egitim_ve_test_ayri(self):
        egitim, test = deney.veri()
        self.assertEqual(len({l.satirlar for l in egitim + test}), 300)

    def test_uc_sezgisel_gercek_uzakligi_asmaz_ve_yol_en_kisadir(self):
        kur = [ucs, manhattan, agirlikli((0, 100, 0)), agirlikli((0, 0, 100)), agirlikli((20, 30, 50))]
        for lab in deney.veri()[1] + labirent_uret(5, 20, boyut=25, duvar=0.35):
            gercek = lab.gercek_uzakliklar()
            for k in kur:
                h = k(lab)
                self.assertTrue(all(0 <= h(n) <= v for n, v in gercek.items()))
                self.assertEqual(len(astar(lab, h)[0]) - 1, gercek[lab.baslangic])

    def test_ozellik_ornekleri(self):
        self.assertEqual(Ozellik(Labirent([".....", "..#..", ".#...", ".....", "....."]))((1, 1)), (3, 3, 2, 0))
        self.assertEqual(Ozellik(Labirent([".....", ".....", ".####", ".....", "....."]))((1, 3)), (1, 3, 0, 6))

    def test_yol_yoksa_bos_doner(self):
        self.assertEqual(astar(Labirent([".#", "#."]), lambda k: 0)[0], [])

    def test_kromozomlar_gecerli(self):
        rng = Random(0)
        g, f = AgirlikTemsili(), FormulTemsili()
        a, b = g.rastgele(rng), f.rastgele(rng)
        for _ in range(500):
            a, b = g.cocuk(a, g.rastgele(rng), rng), f.cocuk(b, f.rastgele(rng), rng)
            self.assertTrue(sum(a) == 100 and min(a) >= 0)
            self.assertLessEqual(dugum(b), 31)

    def test_ayni_butce_ayni_baslangic(self):
        for temsil in (AgirlikTemsili(), FormulTemsili()):
            izler = []
            for evrim in (True, False):
                ceza, iz = uygunluk(labirent_uret(5, 3)), []
                ara(temsil, lambda k: iz.append(ceza(k)) or iz[-1], 0, evrim, 80)
                izler.append(iz)
            self.assertEqual([len(i) for i in izler], [80, 80])
            self.assertEqual(izler[0][:POP], izler[1][:POP])

    def test_kayitli_sonuclar_tekrarlanir(self):
        ayar = deney.model_oku(KOK / "results")
        kur = deney.kurucular(ayar["modeller"])
        kayit = {(r["harita"], r["model"], r["tohum"]): r for r in deney.csv_oku(KOK / "results" / "sonuclar.csv")}
        self.assertEqual(len(kayit), 200 * 42)
        for no, lab in enumerate(deney.veri()[1], 1):
            for a, k in kur.items():
                yol, acilan = astar(lab, k(lab))
                r = kayit[(no, *a)]
                self.assertEqual((len(acilan), len(yol) - 1), (r["genisletme"], r["adim"]))


if __name__ == "__main__":
    unittest.main()
