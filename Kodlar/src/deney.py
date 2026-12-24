"""Deneyin tamamı. Kullanım: python src/deney.py  ya da  python src/deney.py --hizli"""
import csv
import json
import platform
import sys
from math import sqrt
from pathlib import Path
from random import Random
from statistics import mean, median, stdev
from time import perf_counter

from scipy.stats import t as student

from arama import astar
from evrim import BUTCE, CEZA, AgirlikTemsili, FormulTemsili, ara, uygunluk
from labirent import labirent_uret
from sezgiseller import agirlikli, formul, manhattan, ucs, yaz

YONTEMLER = ["UCS", "Manhattan", "GA", "RA", "GP", "RF"]
OGRENEN = {"GA": (AgirlikTemsili(), True), "RA": (AgirlikTemsili(), False),
           "GP": (FormulTemsili(), True), "RF": (FormulTemsili(), False)}
OLCUTLER = ["genisletme", "adim", "fazla", "optimal", "ceza", "sure_ms", "h_ms"]
EGITIM_TOHUMU, TEST_TOHUMU = 11, 22


def veri():
    egitim = labirent_uret(EGITIM_TOHUMU, 100)
    return egitim, labirent_uret(TEST_TOHUMU, 200, haric=egitim)


def egit(egitim, tohum_sayisi, butce):
    ceza = uygunluk(egitim)
    modeller, egri = [], []
    for tohum in range(tohum_sayisi):
        for ad, (temsil, evrim) in OGRENEN.items():
            t = perf_counter()
            aday, puan, seyir = ara(temsil, ceza, tohum, evrim, butce)
            modeller.append(dict(model=ad, tohum=tohum, aday=aday, egitim_cezasi=puan,
                                 egitim_s=perf_counter() - t))
            egri += [dict(model=ad, tohum=tohum, aday_sayisi=n, ceza=p) for n, p in seyir]
        print("tohum", tohum, "tamam", flush=True)
    return modeller, egri


def kurucular(modeller):
    """(yöntem, tohum) -> sezgisel. Sabit yöntemlerde tohum -1 yazılır."""
    kur = {("UCS", -1): ucs, ("Manhattan", -1): manhattan}
    for m in modeller:
        kur[m["model"], m["tohum"]] = (agirlikli if m["model"] in ("GA", "RA") else formul)(m["aday"])
    return kur


def h_suresi(lab, kur):
    """Aramada istenen bütün h değerlerini ayrıca hesaplayıp süresini ölçer (ms)."""
    istenen = []
    h = kur(lab)
    astar(lab, lambda kare: istenen.append(kare) or h(kare))
    t = perf_counter()
    h = kur(lab)
    for kare in istenen:
        h(kare)
    return (perf_counter() - t) * 1000


def olc(test, kur):
    """Her yöntemi her test labirentinde çalıştırır. Süreler üç ölçümün ortancasıdır."""
    rng = Random(0)
    satirlar = []
    for no, lab in enumerate(test, 1):
        en_kisa = lab.gercek_uzakliklar()[lab.baslangic]
        sonuc, sure, h_sure = {}, {a: [] for a in kur}, {a: [] for a in kur}
        for _ in range(3):
            for a in rng.sample(list(kur), len(kur)):
                t = perf_counter()
                sonuc[a] = astar(lab, kur[a](lab))
                sure[a].append((perf_counter() - t) * 1000)
                h_sure[a].append(h_suresi(lab, kur[a]))
        for a, (yol, acilan) in sonuc.items():
            fazla = len(yol) - 1 - en_kisa
            satirlar.append(dict(model=a[0], tohum=a[1], harita=no, genisletme=len(acilan),
                                 adim=len(yol) - 1, fazla=fazla, optimal=100 * (fazla == 0),
                                 ceza=len(acilan) + CEZA * fazla, sure_ms=median(sure[a]),
                                 h_ms=median(h_sure[a])))
    return satirlar


def ist(x):
    """Ortalama, standart sapma ve Student t ile %95 güven aralığı."""
    ort, ss = mean(x), stdev(x)
    pay = float(student.ppf(0.975, len(x) - 1)) * ss / sqrt(len(x))
    return dict(n=len(x), ortalama=ort, ss=ss, alt=ort - pay, ust=ort + pay)


def grupla(satirlar, model, olcut, birim):
    """birim 'tohum' ise her koşunun, 'harita' ise her labirentin ortalamasını verir."""
    grup = {}
    for r in satirlar:
        if r["model"] == model:
            grup.setdefault(r[birim], []).append(r[olcut])
    return [mean(grup[k]) for k in sorted(grup)]


def analiz(satirlar, modeller):
    ozet, farklar = [], []
    for ad in YONTEMLER:
        birim = "tohum" if ad in OGRENEN else "harita"
        for o in OLCUTLER:
            ozet.append(dict(model=ad, olcut=o, birim=birim, **ist(grupla(satirlar, ad, o, birim))))
        if ad in OGRENEN:
            ozet.append(dict(model=ad, olcut="egitim_s", birim=birim,
                             **ist([m["egitim_s"] for m in modeller if m["model"] == ad])))
    for a, b, birim in [("GA", "Manhattan", "harita"), ("GP", "Manhattan", "harita"),
                        ("GA", "RA", "tohum"), ("GP", "RF", "tohum")]:
        for o in OLCUTLER:
            x, y = grupla(satirlar, a, o, birim), grupla(satirlar, b, o, birim)
            farklar.append(dict(fark=f"{a} - {b}", olcut=o, birim=birim,
                                **ist([p - q for p, q in zip(x, y)])))
    return ozet, farklar


def csv_yaz(yol, satirlar):
    """Türkçe Excel için ; ayracı ve virgüllü ondalık kullanır."""
    with open(yol, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(satirlar[0])
        for r in satirlar:
            w.writerow([f"{v:.6f}".replace(".", ",") if isinstance(v, float) else v for v in r.values()])


def csv_oku(yol):
    def cevir(v):
        try:
            return float(v.replace(",", ".")) if "," in v else int(v)
        except ValueError:
            return v
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return [{k: cevir(v) for k, v in r.items()} for r in csv.DictReader(f, delimiter=";")]


def model_oku(klasor):
    def demet(x):
        return tuple(map(demet, x)) if isinstance(x, list) else x
    ayar = json.loads((Path(klasor) / "ayarlar.json").read_text(encoding="utf-8"))
    for m in ayar["modeller"]:
        m["aday"] = demet(m["aday"])
    return ayar


def deney_calistir(klasor, tohum_sayisi=10, butce=BUTCE):
    klasor = Path(klasor)
    klasor.mkdir(parents=True, exist_ok=True)
    egitim, test = veri()
    modeller, egri = egit(egitim, tohum_sayisi, butce)
    satirlar = olc(test, kurucular(modeller))
    ozet, farklar = analiz(satirlar, modeller)
    for ad, tablo in [("sonuclar", satirlar), ("ozet", ozet), ("farklar", farklar), ("egitim", egri)]:
        csv_yaz(klasor / f"{ad}.csv", tablo)
    csv_yaz(klasor / "modeller.csv", [
        {**m, "aday": " / ".join(map(str, m["aday"])) if m["model"] in ("GA", "RA") else yaz(m["aday"])}
        for m in modeller])
    (klasor / "ayarlar.json").write_text(json.dumps(dict(
        python=platform.python_version(), egitim_tohumu=EGITIM_TOHUMU, test_tohumu=TEST_TOHUMU,
        kosu_tohumlari=list(range(tohum_sayisi)), butce=butce, modeller=modeller),
        ensure_ascii=False, indent=1), encoding="utf-8")
    return ozet, farklar


def tablo_yaz(ozet):
    v = {(o["model"], o["olcut"]): o["ortalama"] for o in ozet}
    print(f"{'Yöntem':<11}{'Genişletme':>11}{'Adım':>8}{'En kısa %':>11}{'Süre ms':>9}{'h ms':>8}")
    for m in YONTEMLER:
        print(f"{m:<11}{v[m, 'genisletme']:>11.2f}{v[m, 'adim']:>8.2f}{v[m, 'optimal']:>11.1f}"
              f"{v[m, 'sure_ms']:>9.3f}{v[m, 'h_ms']:>8.3f}")


if __name__ == "__main__":
    hizli = "--hizli" in sys.argv
    hedef = Path(__file__).resolve().parents[1] / "yeni_sonuclar"
    tablo_yaz(deney_calistir(hedef, 2 if hizli else 10, 100 if hizli else BUTCE)[0])
