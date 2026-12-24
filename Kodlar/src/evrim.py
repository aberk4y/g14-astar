"""Genetik algoritma, genetik programlama ve rastgele arama kontrolleri."""
from random import Random

from arama import astar
from sezgiseller import Ozellik, agirlikli, dugum, formul

BUTCE = 1000   # Bir koşuda denenen farklı aday sayısı
POP = 40       # Popülasyon
SECKIN = 4     # Değişmeden korunan en iyi birey
TURNUVA = 3    # Ebeveyn seçerken yarışan birey
CEZA = 10      # Bir fazla adım kaç genişletmeye denk sayılır
EN_BUYUK = 25  # Bir formüldeki en fazla düğüm


def uygunluk(egitim):
    """Bir adayın eğitim labirentlerindeki cezasını hesaplayan fonksiyonu kurar."""
    veri = [(l, Ozellik(l), l.gercek_uzakliklar()[l.baslangic]) for l in egitim]

    def ceza(kur):
        toplam = 0
        for lab, oz, en_kisa in veri:
            yol, acilan = astar(lab, kur(lab, oz))
            toplam += len(acilan) + CEZA * (len(yol) - 1 - en_kisa)
        return toplam / len(veri)
    return ceza


class AgirlikTemsili:
    """GA kromozomu: toplamı 100 olan üç ağırlık."""
    kur = staticmethod(agirlikli)

    @staticmethod
    def olcekle(w):
        w = [max(0, x) for x in w]
        t = sum(w)
        if t == 0:
            return 100, 0, 0
        w1, w2 = round(100 * w[0] / t), round(100 * w[1] / t)
        w2 = min(w2, 100 - w1)
        return w1, w2, 100 - w1 - w2

    def rastgele(self, rng):
        return self.olcekle([rng.expovariate(1) for _ in range(3)])

    def cocuk(self, a, b, rng):
        u = rng.random()
        w = [u * x + (1 - u) * z for x, z in zip(a, b)]   # Çaprazlama
        if rng.random() < 0.7:
            w[rng.randrange(3)] += rng.gauss(0, 20)       # Mutasyon
        return self.olcekle(w)

    def boyut(self, aday):
        return 0


def adresler(agac, yol=()):
    """Ağaçtaki her düğümün kökten başlayan adresini verir."""
    yield yol
    if isinstance(agac, tuple):
        yield from adresler(agac[1], yol + (1,))
        yield from adresler(agac[2], yol + (2,))


def parca(agac, adres):
    for i in adres:
        agac = agac[i]
    return agac


def degistir(agac, adres, yeni):
    if not adres:
        return yeni
    yeni_agac = list(agac)
    yeni_agac[adres[0]] = degistir(agac[adres[0]], adres[1:], yeni)
    return tuple(yeni_agac)


class FormulTemsili:
    """GP kromozomu: formül ağacı."""
    kur = staticmethod(formul)
    boyut = staticmethod(dugum)

    def agac(self, rng, derinlik):
        if derinlik == 0 or rng.random() < 0.2:
            return rng.choice(["dx", "dy", "y", "d"]) if rng.random() < 0.75 else rng.choice([0.5, 1, 2, 3])
        return rng.choice(["+", "-", "*", "max", "min"]), self.agac(rng, derinlik - 1), self.agac(rng, derinlik - 1)

    def rastgele(self, rng):
        return self.agac(rng, rng.randint(2, 4))

    def cocuk(self, a, b, rng):
        verilen = parca(b, rng.choice(list(adresler(b))))
        c = degistir(a, rng.choice(list(adresler(a))), verilen)                         # Çaprazlama
        if rng.random() < 0.3:
            c = degistir(c, rng.choice(list(adresler(c))), self.agac(rng, 2))           # Mutasyon
        return c if dugum(c) <= EN_BUYUK else a


def ara(temsil, ceza, tohum, evrim=True, butce=BUTCE):
    """Bütçe kadar farklı aday dener, cezası en düşük adayı döndürür.

    evrim=False ise bütün adaylar rastgele üretilir. İlk 40 aday iki durumda da aynıdır.
    """
    rng = Random(tohum)
    puan, egri = {}, []

    def sirala(adaylar):
        return sorted(adaylar, key=lambda a: (puan[a], temsil.boyut(a)))

    def dene(aday):
        puan[aday] = ceza(temsil.kur(aday))
        if len(puan) % 20 == 0:
            egri.append((len(puan), min(puan.values())))

    def yeni_rastgele():
        aday = temsil.rastgele(rng)
        while aday in puan:
            aday = temsil.rastgele(rng)
        return aday

    def yeni_cocuk(grup):
        for _ in range(20):
            a, b = (sirala(rng.sample(grup, TURNUVA))[0] for _ in range(2))  # Turnuva
            c = temsil.cocuk(a, b, rng)
            if c not in puan:
                return c
        return yeni_rastgele()

    while len(puan) < min(POP, butce):
        dene(yeni_rastgele())
    grup = sirala(puan)
    while len(puan) < butce:
        yeni = []
        while len(yeni) < POP - SECKIN and len(puan) < butce:
            aday = yeni_cocuk(grup) if evrim else yeni_rastgele()
            dene(aday)
            yeni.append(aday)
        grup = sirala(grup[:SECKIN] + yeni)
    en_iyi = sirala(puan)[0]
    return en_iyi, puan[en_iyi], egri
