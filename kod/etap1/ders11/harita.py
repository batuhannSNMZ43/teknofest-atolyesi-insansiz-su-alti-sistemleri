from math import cos, dist, radians

ENLEM0, BOYLAM0 = 38.4, 27.0          # iskele: haritanın sıfır noktası
DERECE = 111_320                      # bir derece enlem, metre


def metreye(enlem, boylam):
    kuzey = (enlem - ENLEM0) * DERECE
    dogu = (boylam - BOYLAM0) * DERECE * cos(radians(ENLEM0))
    return kuzey, dogu


def dereceye(kuzey, dogu):
    enlem = ENLEM0 + kuzey / DERECE
    boylam = BOYLAM0 + dogu / (DERECE * cos(radians(ENLEM0)))
    return enlem, boylam


def mesafe(a, b):
    return dist(metreye(*a), metreye(*b))


class Gorunum:
    """Harita resminin sol üst köşesi ve ölçeği (piksel/metre)."""
    def __init__(self, ust_kuzey, sol_dogu, olcek):
        self.ust, self.sol = ust_kuzey, sol_dogu
        self.olcek = olcek

    def piksele(self, kuzey, dogu):
        px = (dogu - self.sol) * self.olcek
        py = (self.ust - kuzey) * self.olcek
        return px, py

    def metreden(self, px, py):
        dogu = self.sol + px / self.olcek
        kuzey = self.ust - py / self.olcek
        return kuzey, dogu


EN_UZAK = 200        # metre


def nokta_oku(yazi):
    enlem, boylam = [float(s) for s in yazi.split(",")]
    iskele = (ENLEM0, BOYLAM0)
    if mesafe(iskele, (enlem, boylam)) > EN_UZAK:
        raise ValueError("Nokta sahanın dışında")
    return enlem, boylam
