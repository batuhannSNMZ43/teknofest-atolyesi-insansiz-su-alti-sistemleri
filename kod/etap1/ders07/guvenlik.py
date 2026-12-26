class Bekci:
    def __init__(self, sinir=0.5):
        self.sinir = sinir
        self.son = None

    def komut_geldi(self, t):
        self.son = t

    def izin(self, t):
        if self.son is None:
            return False
        return t - self.son <= self.sinir


class Pil:
    def __init__(self, esik=13.2, sabir=3.0):
        self.esik, self.sabir = esik, sabir
        self.bas = None

    def zayif(self, volt, t):
        if volt >= self.esik:
            self.bas = None
            return False
        if self.bas is None:
            self.bas = t
        return t - self.bas >= self.sabir


def karar(kacak, pil_zayif, komut_var):
    if kacak:
        return "YÜZEYE ÇIK"
    if not komut_var:
        return "MOTORLARI KES"
    if pil_zayif:
        return "GÖREVİ BİTİR"
    return "GÖREVE DEVAM"
