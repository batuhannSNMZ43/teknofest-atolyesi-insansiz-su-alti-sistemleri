from statistics import median


class SonarFiltre:
    def __init__(self, sicrama=0.3, sabir=10):
        self.sicrama, self.sabir = sicrama, sabir
        self.son, self.red, self.deger = [], 0, None

    def ekle(self, olcum):
        if (self.son and self.red < self.sabir
                and abs(olcum - self.son[-1]) > self.sicrama):
            self.red += 1
            return self.deger
        if self.red >= self.sabir:
            self.son = []
        self.red = 0
        self.son = (self.son + [olcum])[-5:]
        orta = median(self.son)
        if self.deger is None:
            self.deger = orta
        self.deger += 0.5 * (orta - self.deger)
        return self.deger
