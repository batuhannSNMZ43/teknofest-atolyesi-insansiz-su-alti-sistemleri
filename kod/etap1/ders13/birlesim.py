"""Parçaları birleştiren kod: dikey iticinin tek sahibi, kontrol listesi, boşluğu belli eden seyir izi."""
import yollar13  # noqa: F401
from arac_gorev import derinlik_tut


class Dikey:
    def __init__(self):
        self.mod, self.hedef = "KAPALI", 0

    def sec(self, mod, hedef):
        self.mod, self.hedef = mod, hedef

    def komut(self, d, dip):
        if self.mod == "KAPALI":
            return 0
        if self.mod == "DERİNLİK":
            return derinlik_tut(self.hedef, d)
        return derinlik_tut(dip - self.hedef, d)


def eksikler(a):
    kosul = {
        "veri geliyor": a["veri_yasi"] < 1,
        "ışık açık": a["isik"] > 0,
        "pil dolu": a["pil_v"] > 15.5,
        "seyir izi açık": a["iz"],
        "ekran kaydı açık": a["kayit"],
    }
    return [ad for ad, tamam in kosul.items() if not tamam]


class Iz:
    def __init__(self):
        self.parcalar, self.son_t = [], None

    def ekle(self, x, y, t):
        if self.parcalar and t - self.son_t < 1:
            self.parcalar[-1].append((x, y))
        else:
            self.parcalar.append([(x, y)])
        self.son_t = t
