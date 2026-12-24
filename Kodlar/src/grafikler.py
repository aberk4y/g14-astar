"""Rapordaki şekilleri kayıtlı sonuçlardan çizer. Kullanım: python src/grafikler.py"""
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

import deney
from arama import astar
from labirent import Labirent
from sezgiseller import Ozellik

EVRIM, KLASIK, RASTGELE, GRI = "#a83232", "#2f6fb5", "#d08a1d", "#6f6f6f"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e3e0"})


def kaydet(fig, klasor, ad):
    Path(klasor).mkdir(exist_ok=True)
    fig.savefig(Path(klasor) / f"{ad}.png", dpi=200, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def labirent_ciz(ax, lab, acilan=(), yol=()):
    for r in range(lab.boyut):
        for c in range(lab.boyut):
            renk = ("#2b2b2b" if lab.satirlar[r][c] == "#" else EVRIM if (r, c) in yol
                    else "#a9c8e8" if (r, c) in acilan else "#f3f1ef")
            ax.add_patch(Rectangle((c + .04, r + .04), .92, .92, color=renk, lw=0))
    for (r, c), s in ((lab.baslangic, "A"), (lab.hedef, "B")):
        ax.text(c + .5, r + .53, s, ha="center", va="center", weight="bold", fontsize=9,
                color="white" if (r, c) in yol else "black")
    ax.set(xlim=(0, lab.boyut), ylim=(lab.boyut, 0), aspect="equal")
    ax.axis("off")


def temsilci(modeller, ad):
    """Eğitim cezası en düşük koşu. Test sonucuna bakılmaz."""
    return min((m for m in modeller if m["model"] == ad), key=lambda m: (m["egitim_cezasi"], m["tohum"]))


def ornek_harita(satirlar, tohum):
    """Manhattan ve GP sonuçları kendi ortalamalarına en yakın olan labirent."""
    m = {r["harita"]: r["genisletme"] for r in satirlar if r["model"] == "Manhattan"}
    g = {r["harita"]: r["genisletme"] for r in satirlar if (r["model"], r["tohum"]) == ("GP", tohum)}
    return min(m, key=lambda h: (abs(m[h] - mean(m.values())) + abs(g[h] - mean(g.values())), h))


def sekil_ozellik(klasor):
    fig, eksenler = plt.subplots(1, 2, figsize=(8, 3.5))
    ornekler = [(["." * 5, "..#..", ".#...", "." * 5, "." * 5], (1, 1), "Yerel engel, h2", [(1, 1), (0, 1), (0, 2), (0, 3)]),
                (["." * 5, "." * 5, ".####", "." * 5, "." * 5], (1, 3), "Duvar hattı, h3",
                 [(1, 3), (1, 2), (1, 1), (1, 0), (2, 0), (3, 0)])]
    for ax, (satirlar, kare, ad, yol) in zip(eksenler, ornekler):
        lab = Labirent(satirlar)
        labirent_ciz(ax, lab)
        ax.texts[0].set_visible(False)
        r, c = kare
        ax.add_patch(Rectangle((c + .04, r + .04), .92, .92, color="#f0c48a", lw=0))
        ax.text(c + .5, r + .53, "n", ha="center", va="center", weight="bold")
        for (r1, c1), (r2, c2) in zip(yol, yol[1:]):
            ax.add_patch(FancyArrowPatch((c1 + .5 + .25 * (c2 - c1), r1 + .5 + .25 * (r2 - r1)), (c2 + .5, r2 + .5),
                                         arrowstyle="-|>", mutation_scale=11, color=EVRIM, lw=1.6))
        dx, dy, y, d = Ozellik(lab)(kare)
        ax.set_title(f"{ad}\nManhattan {dx + dy}, yeni tahmin {dx + dy + max(y, d)}", fontsize=10.5, loc="left", weight="bold")
    kaydet(fig, klasor, "sekil_ozellik")


def sekil_akis(klasor):
    fig, ax = plt.subplots(figsize=(10, 2.3))
    ax.set(xlim=(0, 10), ylim=(-.1, 2.3))
    ax.axis("off")
    kutular = [("Eğitim", "100 labirent"), ("Aday üretimi", "GA: ağırlık\nGP: formül"),
               ("Puanlama", "A* çalışır\nceza hesaplanır"), ("Test", "200 yeni labirent\n10 koşu")]
    for i, (b, t) in enumerate(kutular):
        x, ana = .1 + 2.6 * i, i in (1, 2)
        ax.add_patch(FancyBboxPatch((x, .6), 2, 1.5, boxstyle="round,pad=0,rounding_size=.1", lw=1.2,
                                    fc="#f7e9e9" if ana else "#f3f1ef", ec=EVRIM if ana else "#b5b1ad"))
        ax.text(x + 1, 1.75, b, ha="center", weight="bold", fontsize=11)
        ax.text(x + 1, 1.12, t, ha="center", va="center", linespacing=1.4)
        if i < 3:
            ax.add_patch(FancyArrowPatch((x + 2.03, 1.35), (x + 2.57, 1.35), arrowstyle="-|>", mutation_scale=13, color=GRI))
    ax.add_patch(FancyArrowPatch((6.3, .57), (3.7, .57), connectionstyle="arc3,rad=-.2", arrowstyle="-|>",
                                 mutation_scale=13, color=EVRIM, lw=1.4))
    ax.text(5, -.02, "1000 aday denenene kadar tekrar", ha="center", color=GRI)
    kaydet(fig, klasor, "sekil_akis")


def sekil_ogrenme(egri, klasor):
    fig, eksenler = plt.subplots(1, 2, figsize=(9.5, 3.3), layout="constrained")
    for ax, (ev, ra, baslik) in zip(eksenler, [("GA", "RA", "Ağırlık arama"), ("GP", "RF", "Formül arama")]):
        for ad, ls, renk, etiket in ((ev, "-", EVRIM, ev), (ra, "--", RASTGELE, "Rastgele")):
            x = sorted({r["aday_sayisi"] for r in egri})
            s = [deney.ist([r["ceza"] for r in egri if (r["model"], r["aday_sayisi"]) == (ad, n)]) for n in x]
            ax.plot(x, [v["ortalama"] for v in s], ls, color=renk, lw=2, label=etiket)
            ax.fill_between(x, [v["alt"] for v in s], [v["ust"] for v in s], color=renk, alpha=.16, lw=0)
        ax.set_title(baslik, loc="left", weight="bold")
        ax.set(xlabel="Denenen aday sayısı", xlim=(0, 1000), ylim=(34, 70))
        ax.legend(frameon=False)
    eksenler[0].set_ylabel("En iyi eğitim cezası")
    kaydet(fig, klasor, "sekil_ogrenme")


def sekil_ornek(modeller, satirlar, klasor, ad="sekil_ornek", yontemler=("UCS", "Manhattan", "GA", "GP")):
    kur = deney.kurucular(modeller)
    gp = temsilci(modeller, "GP")["tohum"]
    tohum = {"UCS": -1, "Manhattan": -1, "GA": temsilci(modeller, "GA")["tohum"], "GP": gp}
    lab = deney.veri()[1][ornek_harita(satirlar, gp) - 1]
    fig, eksenler = plt.subplots(1, len(yontemler), figsize=(2.8 * len(yontemler), 3.4), layout="constrained")
    for ax, y in zip(eksenler, yontemler):
        yol, acilan = astar(lab, kur[y, tohum[y]](lab))
        labirent_ciz(ax, lab, set(acilan), set(yol))
        ax.set_title(f"{y}\n{len(acilan)} kare, {len(yol) - 1} adım", fontsize=10.5, loc="left", weight="bold")
    kaydet(fig, klasor, ad)


def hepsi(sonuc, klasor):
    modeller = deney.model_oku(sonuc)["modeller"]
    satirlar = deney.csv_oku(Path(sonuc) / "sonuclar.csv")
    sekil_ozellik(klasor)
    sekil_akis(klasor)
    sekil_ogrenme(deney.csv_oku(Path(sonuc) / "egitim.csv"), klasor)
    sekil_ornek(modeller, satirlar, klasor)


if __name__ == "__main__":
    KOK = Path(__file__).resolve().parents[1]
    hepsi(KOK / "results", KOK / "figures")
