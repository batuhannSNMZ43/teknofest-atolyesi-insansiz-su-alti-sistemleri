"""Aracın içindeki taraf (simülasyon): kıyıdan gelen rotayı izler, her mesaja cevap verir."""
import math, random, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import DIP, derinlik_tut, kutle_farki, yon_tut  # noqa: E402

DT, DERIN, HAFIF = 0.02, 3.0, -1.0


class Arac:
    def __init__(self, x=2.0, y=2.0, yaw=50.0, z=0.05):
        self.d, self.p = Durum(x=x, y=y, z=z, yaw=yaw), kutle_farki(HAFIF)
        self.rota, self.no, self.durum, self.i, self.r = [], 0, "HAZIR", 0, random.Random(11)
        self.konum, self.itki, self.giden = (x, y), {"ileri": 0.0, "donus": 0.0, "dikey": 0.0}, []

    def al(self, m):
        if m["tur"] == "BAŞLAT":
            self.rota, self.no, self.durum = [tuple(n) for n in m["rota"]], 0, "GÖREVDE"
        elif m["tur"] == "İPTAL":
            self.durum = "İPTAL EDİLDİ"
        self.giden.append({"durum": self.durum})

    def ilerle(self):
        d = self.d
        if self.i % 50 == 0:                                            # şamandıradaki GPS: saniyede bir konum
            self.konum = (d.x + self.r.gauss(0, 0.12), d.y + self.r.gauss(0, 0.12))
        else:
            self.konum = (self.konum[0] + d.vx * DT, self.konum[1] + d.vy * DT)
        itki = {"ileri": 0.0, "donus": 0.0, "dikey": 0.0}
        if self.durum == "GÖREVDE":
            hedef = self.rota[self.no]; uzak = math.dist(self.konum, hedef)
            if uzak < 0.6:
                self.no += 1
                if self.no == len(self.rota):
                    self.durum = "GÖREV TAMAM"; self.giden.append({"durum": self.durum})
                    self.no -= 1
            else:
                fark = (math.degrees(math.atan2(hedef[1] - self.konum[1], hedef[0] - self.konum[0])) - d.yaw + 180) % 360 - 180
                itki = {"ileri": min(0.7, 0.25 + 0.2 * uzak) if abs(fark) < 25 and d.z > 1.5 else 0.0, "donus": yon_tut(d.yaw + fark, d),
                        "dikey": max(-1, min(1, derinlik_tut(DERIN, d) - HAFIF * 9.81 / self.p.itici_max))}
        self.itki = itki
        self.d = adim(d, self.p, itki, DT); self.i += 1

    def telemetri(self):
        return dict(kuzey=self.konum[0], dogu=self.konum[1], yon=self.d.yaw, derinlik=self.d.z)

    def satir(self, olay=None):
        d = self.d
        return {"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")}, "isik": 1,
                "itki": {k: round(v, 3) for k, v in self.itki.items()}, "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": round(d.yaw, 1)},
                "kk": {"derinlik_m": round(d.z, 3), "yon_derece": round(d.yaw, 1), "motor": [round(self.itki["ileri"], 2)] * 4, "mod": self.durum}, **({"olay": olay} if olay else {})}
