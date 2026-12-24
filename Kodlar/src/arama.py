"""A* araması. h her kare için 0 verirse arama UCS'ye dönüşür."""
from heapq import heappop, heappush


def astar(lab, h):
    """Bulunan yolu ve genişletilen kareleri döndürür. Hedef genişletilmiş sayılmaz."""
    g = {lab.baslangic: 0}          # Her kareye bilinen en ucuz maliyet
    onceki = {lab.baslangic: None}  # Yolu geri izlemek için
    h0 = h(lab.baslangic)
    kuyruk = [(h0, h0, 0, 0, lab.baslangic)]  # (f, h, sıra, g, kare)
    sira = 1
    genisletilen = []
    while kuyruk:
        _, _, _, maliyet, kare = heappop(kuyruk)  # f değeri en küçük kare
        if maliyet != g[kare]:
            continue  # Bu kareye sonradan daha ucuz bir yol bulundu
        if kare == lab.hedef:
            yol = []
            while kare is not None:
                yol.append(kare)
                kare = onceki[kare]
            return yol[::-1], genisletilen
        genisletilen.append(kare)
        for k in lab.komsu[kare]:
            if maliyet + 1 < g.get(k, float("inf")):  # Daha ucuzsa kare yeniden açılır
                g[k] = maliyet + 1
                onceki[k] = kare
                hk = h(k)
                heappush(kuyruk, (g[k] + hk, hk, sira, g[k], k))
                sira += 1
    return [], genisletilen
