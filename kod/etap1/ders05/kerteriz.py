def aci_farki(hedef, yon):
    return (hedef - yon + 180) % 360 - 180


class PID:
    def __init__(self, kp, ki=0.0, kd=0.0, dt=0.02):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.dt = dt
        self.toplam = 0.0

    def hesapla(self, hedef, yon, donus_hizi):
        hata = aci_farki(hedef, yon)
        if abs(hata) < 15:
            self.toplam += hata * self.dt
            self.toplam = max(-20, min(20, self.toplam))
        else:
            self.toplam = 0.0

        komut = (self.kp * hata
                 + self.ki * self.toplam
                 - self.kd * donus_hizi)
        return max(-1.0, min(1.0, komut))
