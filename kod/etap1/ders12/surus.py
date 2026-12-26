"""Ders 12 sürüşü (simülasyon): araç rotayı izler, paket ve kamera karesi gönderir. Çıktı: build/ders12/sim_<ad>.jsonl ve kareler/"""
import json, math, sys
import yollar
from yollar import CIKTI, KOK
import cv2, numpy as np
from arac_gorev import DT, HAFIF, Arac, adim, derinlik_tut, yon_tut
from goruntu import DIP, OBJE, SAHNE, Kamera
from telemetri import paketle
import tespit

KARELER = [tuple(k) for k in SAHNE["kareler"]]
ROTA = [(8, 14, 3.0, 0.7), (12, 26, 3.0, 0.7), (27.2, 20.9, 4.5, 0.7), (31.2, 19.2, 4.5, 0.25), (29, 10, 3.0, 0.7)]   # kuzey, doğu, derinlik, en çok itki
KOD = ["HAZIR", "GÖREVDE", "GÖREV TAMAM", "İPTAL EDİLDİ"]


class Surus(Arac):
    def ilerle(self):
        d = self.d
        self.konum = (d.x + self.r.gauss(0, 0.12), d.y + self.r.gauss(0, 0.12)) if self.i % 50 == 0 else (self.konum[0] + d.vx * DT, self.konum[1] + d.vy * DT)
        itki = {"ileri": 0.0, "donus": 0.0, "dikey": 0.0}
        if self.durum == "GÖREVDE":
            hx, hy, derin, guc = self.rota[self.no]; uzak = math.dist(self.konum, (hx, hy))
            if uzak < 0.6:
                self.no += 1
                if self.no == len(self.rota): self.durum, self.no = "GÖREV TAMAM", self.no - 1
            fark = (math.degrees(math.atan2(hy - self.konum[1], hx - self.konum[0])) - d.yaw + 180) % 360 - 180
            itki = {"ileri": min(guc, 0.25 + 0.2 * uzak) if abs(fark) < 25 and d.z > 1.5 else 0.0, "donus": yon_tut(d.yaw + fark, d),
                    "dikey": max(-1, min(1, derinlik_tut(derin, d) - HAFIF * 9.81 / self.p.itici_max))}
        self.itki = itki; self.d = adim(d, self.p, itki, DT); self.i += 1

    def paket(self, sira):
        d = self.d
        return paketle(dict(sira=sira % 65536, zaman_ms=round(d.t * 1000), x=self.konum[0], y=self.konum[1], irtifa=max(0, DIP - d.z), derinlik=max(0, d.z), yon=d.yaw % 360, pil_mv=15800, durum=KOD.index(self.durum), bayrak=1))


def sur(basla=2.0, iptal=None, kal=9.0, en_cok=220):
    """Saniyede 10 satır ve 10 paket."""
    a, sat, pak, bitti = Surus(), [], [], None
    while a.d.t < en_cok:
        if a.i == round(basla / DT): a.al({"tur": "BAŞLAT", "rota": ROTA})
        if iptal is not None and a.i == round(iptal / DT): a.al({"tur": "İPTAL"})
        if a.i % 5 == 0: sat.append(a.satir()); pak.append(a.paket(len(pak)))
        a.ilerle()
        if a.durum in KOD[2:]:
            bitti = bitti or a.d.t
            if a.d.t > bitti + kal: break
    return sat, pak


def goruntuler(sat, ad="gorev"):
    """Kameranın gördüğü kareler ve modelin bulduğu çerçeveler (saniyede 5 kare işlenir); bir kez üretilir."""
    y = CIKTI / "kareler" / ad; anahtar = json.dumps([s["durum"] for s in sat])
    if not (y / "rota.json").exists() or (y / "rota.json").read_text() != anahtar:
        y.mkdir(parents=True, exist_ok=True); model, bulunan = tespit.Model(), []
        with Kamera(sahne=SAHNE3D) as k:
            for i, s in enumerate(sat):
                jpg, _ = k.cek({**s["durum"], "t": s["t"]}, 1); (y / f"{i:04d}.jpg").write_bytes(jpg)
                bulunan.append(model.bul(cv2.imdecode(np.frombuffer(jpg, np.uint8), 1)))
        (y / "bulunan.json").write_text(json.dumps(bulunan)); (y / "rota.json").write_text(anahtar)
    return y, json.loads((y / "bulunan.json").read_text())


SAHNE3D = {**SAHNE, "bosluk": SAHNE["bosluk"] + [[8, 14, 1.5], [12, 26, 2.4], [27.2, 20.9, 1.4], [29, 10, 1.6], [2, 2, 2]]}


def yaz(ad, sat):
    CIKTI.mkdir(parents=True, exist_ok=True); (CIKTI / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in sat), encoding="utf-8")


KESIK, BASIS = (12.0, 17.0), 13.4                       # telemetri kesintisi; İPTAL'e basılan an
SURUS = dict(gorev=lambda: sur(), donuk=lambda: [a[:240] for a in sur(iptal=KESIK[1] + 0.2)], akici=lambda: [a[:240] for a in sur(iptal=BASIS)])

if __name__ == "__main__":
    for ad in sys.argv[1:] or SURUS:
        sat, pak = SURUS[ad](); y, b = goruntuler(sat, ad); g = [i for i, k in enumerate(b) if k]
        print(f"{ad}: {len(sat)} kare, {len(g)} tanesinde obje" + (f", {g[0] / 10} - {g[-1] / 10} sn" if g else ""))
