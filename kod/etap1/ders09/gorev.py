import math


def karede(x, y, kare):
    return abs(x - kare[0]) <= 2 and abs(y - kare[1]) <= 2


def yakinda(x, y, varis):
    return math.dist((x, y), varis) <= 4


class Gorev:
    def __init__(self, duraklar):
        self.duraklar = duraklar
        self.no, self.durum = 0, "DAL"

    def adim(self, x, y, derinlik, gps_iyi):
        ad, hedef, sayilir = self.duraklar[self.no]
        uzak = math.dist((x, y), hedef)
        if self.durum == "DAL" and derinlik > 2.7:
            self.durum = "GİT"
        elif self.durum == "GİT" and uzak < 0.5:
            self.durum = "ÇIK"
        elif self.durum == "ÇIK" and derinlik < 0.1:
            self.durum = "BAK"
        elif self.durum == "BAK" and gps_iyi:
            if sayilir(x, y, hedef):
                self.no += 1
            bitti = self.no == len(self.duraklar)
            self.durum = "BİTTİ" if bitti else "DAL"


EN_COK = {"DAL": 30, "GİT": 90, "ÇIK": 30, "BAK": 30}


def takildi(durum, sure):
    return sure > EN_COK[durum]
