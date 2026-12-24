"""Sezgisel fonksiyonlar.

h1  Manhattan uzaklığı: dx + dy
h2  Yerel engel: hedefe yaklaştıran bütün komşular kapalıysa h1 + 2, değilse h1
h3  Duvar hattı: geçilmesi zorunlu bir satır ya da sütun aradaki karelerde kapalıysa
    en yakın geçide sapıp dönmenin bedeli h1'e eklenir
Üçü de gerçek uzaklığı hiçbir zaman aşmaz.
"""


class Ozellik:
    """Bir kare için (dx, dy, y, d) verir. y = h2 - h1, d = h3 - h1."""

    def __init__(self, lab):
        self.lab = lab
        self.bellek = {}

    def __call__(self, kare):
        if kare not in self.bellek:
            self.bellek[kare] = self.hesapla(kare)
        return self.bellek[kare]

    def hesapla(self, kare):
        (r, c), (hr, hc) = kare, self.lab.hedef
        dx, dy = hc - c, hr - r
        if dx + dy == 0:
            return 0, 0, 0, 0
        yaklasan = any(kr + kc > r + c for kr, kc in self.lab.komsu[kare])
        y = 0 if yaklasan else 2
        d = max(self.sapma(self.lab.satirlar[r:], c, hc), self.sapma(self.lab.sutunlar[c:], r, hr))
        return dx, dy, y, d

    @staticmethod
    def sapma(hatlar, a, b):
        """Geçilecek hatlardan en pahalısının ek bedeli. a..b hedefe giden aralıktır."""
        en_buyuk = 0
        for hat in hatlar:
            if hat.find(".", a, b + 1) < 0:     # Aralıkta geçit yok
                en_buyuk = max(en_buyuk, a - hat.rfind(".", 0, a))
        return 2 * en_buyuk


# Her yöntem, labirenti alıp h(kare) fonksiyonunu döndürür.

def ucs(lab, oz=None):
    return lambda kare: 0


def manhattan(lab, oz=None):
    hr, hc = lab.hedef
    return lambda kare: hr - kare[0] + hc - kare[1]


def agirlikli(w):
    """h = w1*h1 + w2*h2 + w3*h3. Ağırlıklar yüzde olarak verilir ve toplamı 100'dür."""
    w1, w2, w3 = w

    def kur(lab, oz=None):
        oz = oz or Ozellik(lab)

        def h(kare):
            dx, dy, y, d = oz(kare)
            h1 = dx + dy
            return (w1 * h1 + w2 * (h1 + y) + w3 * (h1 + d)) / 100
        return h
    return kur


# Formül ağacı: yaprak "dx", "dy", "y", "d" ya da sayıdır, düğüm (işlem, sol, sağ) olur.

def yaz(agac):
    if not isinstance(agac, tuple):
        return str(agac)
    islem, a, b = agac
    return f"{islem}({yaz(a)}, {yaz(b)})" if islem in ("min", "max") else f"({yaz(a)} {islem} {yaz(b)})"


def dugum(agac):
    return 1 + dugum(agac[1]) + dugum(agac[2]) if isinstance(agac, tuple) else 1


def formul(agac):
    """Formül ağacını sezgisele çevirir. Negatif tahminler 0 yapılır."""
    f = eval("lambda dx, dy, y, d: " + yaz(agac))

    def kur(lab, oz=None):
        oz = oz or Ozellik(lab)
        return lambda kare: max(0, f(*oz(kare)))
    return kur
