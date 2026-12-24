"""Labirentleri üretir ve gerçek uzaklıkları hesaplar."""
from collections import deque
from random import Random


class Labirent:
    """'#' duvar, '.' boş karedir. Başlangıç sol üst, hedef sağ alt köşedir."""

    def __init__(self, satirlar):
        self.satirlar = tuple(satirlar)
        self.sutunlar = tuple("".join(s) for s in zip(*self.satirlar))
        self.boyut = len(self.satirlar)
        self.baslangic = (0, 0)
        self.hedef = (self.boyut - 1, self.boyut - 1)
        self.komsu = {}  # Her boş karenin dört yöndeki boş komşuları
        for r in range(self.boyut):
            for c in range(self.boyut):
                if self.satirlar[r][c] == ".":
                    self.komsu[r, c] = [
                        (y, x) for y, x in ((r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c))
                        if 0 <= y < self.boyut and 0 <= x < self.boyut
                        and self.satirlar[y][x] == "."]

    def gercek_uzakliklar(self):
        """Hedeften genişlik öncelikli arama yapar. A* kodundan bağımsızdır."""
        uzaklik = {self.hedef: 0}
        kuyruk = deque([self.hedef])
        while kuyruk:
            kare = kuyruk.popleft()
            for k in self.komsu[kare]:
                if k not in uzaklik:
                    uzaklik[k] = uzaklik[kare] + 1
                    kuyruk.append(k)
        return uzaklik


def labirent_uret(tohum, adet, haric=(), boyut=15, duvar=0.28):
    """Çözülebilen ve birbirinden farklı labirentler üretir."""
    rng = Random(tohum)
    gorulen = {l.satirlar for l in haric}
    sonuc = []
    while len(sonuc) < adet:
        s = [["#" if rng.random() < duvar else "." for _ in range(boyut)] for _ in range(boyut)]
        s[0][0] = s[-1][-1] = "."
        lab = Labirent("".join(satir) for satir in s)
        if lab.satirlar not in gorulen and lab.baslangic in lab.gercek_uzakliklar():
            gorulen.add(lab.satirlar)
            sonuc.append(lab)
    return sonuc
