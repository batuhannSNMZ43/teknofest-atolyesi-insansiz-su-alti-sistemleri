import math


class OluHesap:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def adim(self, hiz, yon, dt):
        aci = math.radians(yon)
        self.x += hiz * math.cos(aci) * dt
        self.y += hiz * math.sin(aci) * dt


class AkintiliHesap(OluHesap):
    akx = aky = sure = 0.0

    def adim(self, hiz, yon, dt):
        super().adim(hiz, yon, dt)
        self.x += self.akx * dt
        self.y += self.aky * dt
        self.sure += dt

    def duzelt(self, x, y):
        self.akx += (x - self.x) / self.sure
        self.aky += (y - self.y) / self.sure
        self.x, self.y, self.sure = x, y, 0.0


class GpsBekle:
    def __init__(self, adet=5):
        self.adet, self.iyi = adet, []

    def ekle(self, x, y, uydu, hdop):
        if uydu < 7 or hdop > 1.5:
            return None
        self.iyi.append((x, y))
        if len(self.iyi) < self.adet:
            return None
        n = len(self.iyi)
        return (sum(p[0] for p in self.iyi) / n,
                sum(p[1] for p in self.iyi) / n)


def metreye(enlem, boylam, enlem0, boylam0):
    x = (enlem - enlem0) * 111320
    y = (boylam - boylam0) * 111320
    return x, y * math.cos(math.radians(enlem0))


def samandira_kaymasi(kablo, derinlik):
    return math.sqrt(kablo ** 2 - derinlik ** 2)
