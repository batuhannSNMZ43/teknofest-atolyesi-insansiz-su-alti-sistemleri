"""Canlı veri: paket alıcı, seyir izi, kare bekçisi ve kamera."""
import yollar  # noqa: F401
from telemetri import coz


class Alici:
    def __init__(self, soket):
        self.soket = soket
        soket.setblocking(False)

    def oku(self):
        gelen = []
        while True:
            try:
                paket = coz(self.soket.recv(256))
            except BlockingIOError:
                return gelen
            if paket:
                gelen.append(paket)


class Iz:
    def __init__(self):
        self.noktalar, self.varis = [], None

    def ekle(self, x, y):
        if self.varis is None:
            self.noktalar.append((x, y))

    def bitir(self):
        self.varis = self.noktalar[-1]


class KareBekcisi:
    def __init__(self, kareler):
        self.kareler, self.icinde = kareler, None

    def bak(self, x, y):
        for no, (kx, ky) in enumerate(self.kareler, 1):
            uzak = max(abs(x - kx), abs(y - ky))
            if uzak <= 2 and self.icinde != no:
                self.icinde = no
                return f"{no}. kareye girdi"
            if uzak > 2.5 and self.icinde == no:
                self.icinde = None


class Kamera:
    def __init__(self):
        self.kare = None

    def geldi(self, kare):
        self.kare = kare

    def al(self):
        kare, self.kare = self.kare, None
        return kare
