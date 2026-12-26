from statistics import median


def mesafe(sure, ses_hizi=1500):
    return sure * ses_hizi / 2


class SonarFiltre:
    def __init__(self, pencere=5, yumusak=0.5):
        self.pencere, self.yumusak = pencere, yumusak
        self.son = []
        self.deger = None

    def ekle(self, olcum):
        self.son = (self.son + [olcum])[-self.pencere:]
        orta = median(self.son)
        if self.deger is None:
            self.deger = orta
        self.deger += self.yumusak * (orta - self.deger)
        return self.deger


class IrtifaPID:
    def __init__(self, kp, ki=0.0, kd=0.0, dt=0.1):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.dt = dt
        self.toplam = 0.0
        self.onceki = None

    def hesapla(self, hedef, irtifa):
        hata = hedef - irtifa
        if abs(hata) < 0.5:
            self.toplam += hata * self.dt
            self.toplam = max(-1, min(1, self.toplam))
        else:
            self.toplam = 0.0

        if self.onceki is None:
            self.onceki = irtifa
        hiz = (irtifa - self.onceki) / self.dt
        self.onceki = irtifa

        komut = (self.kp * hata
                 + self.ki * self.toplam
                 - self.kd * hiz)
        return max(-1.0, min(1.0, komut))


if __name__ == "__main__":
    olcumler = [2.01, 1.98, 0.52, 2.03, 2.00]
    print(f"Ortalama: {sum(olcumler) / 5:.2f} m")
    print(f"Ortanca:  {median(olcumler):.2f} m")
