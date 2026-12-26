"""Bütün parçalar tek görevde (simülasyon): GPS al, dal, objeyi ara, bul, yaklaş, yerini kaydet, eve dön.

Kullanım:  python tam_gorev.py [--obje X Y]        Çıktı: build/ders14/sim_tam.jsonl
Simülasyon gerçeği bilir; Kaptan yalnızca gürültülü algılayıcıları ve kameranın gördüğü kareyi alır.
"""
import json, math, random, sys
from dataclasses import replace

import yollar14
from yollar14 import CIKTI, KOK
from arac import Durum, adim
from goruntu import DIP, OBJE, SAHNE
from ilk_dalis import derinlik_tut, kutle_farki
from kaptan import KAMERA_YUKARI, Kaptan, Olcum
from kaybol import AKINTI, HAFIF, HIZ_HATASI, PUSULA_HATASI, gps

DT, BASLA, MERKEZ = 0.02, (19.0, 14.0), (30.0, 18.0)
SUNGER = [26.5, 15.0, 0.34]                              # tuzak: kırmızı ama obje değil
SAHNE14 = {**SAHNE, "kareler": [], "bosluk": [[30, 18, 3.0], [26, 16, 1.5]]}


class Goz:
    """Aracın kamerası ve eğittiğimiz model: with Goz(obje) as g: kutular = g(durum)"""
    kare = (640, 360)

    def __init__(self, obje): self.obje = obje

    def __enter__(self):
        import cv2, numpy as np
        from goruntu import Kamera
        from tespit import Model
        self.coz = lambda jpg: cv2.imdecode(np.frombuffer(jpg, np.uint8), 1)
        self.model = Model()
        self.kamera = Kamera(sahne=SAHNE14).__enter__()
        return self

    def __exit__(self, *a): self.kamera.__exit__(*a)

    def __call__(self, d):
        durum = {k: getattr(d, k) for k in ("x", "y", "z", "yaw", "pitch", "roll", "t")}
        jpg, _ = self.kamera.cek(durum, 1, {"obje": [*self.obje, None, 0, 0], "sunger": SUNGER})
        return self.model.bul(self.coz(jpg))


def sur(goz, sure=420, tohum=14, akinti=AKINTI):
    """Görevi sürer. Döner: kaptan, saniyede 10 kayıt satırı, aracın son durumu."""
    r, p = random.Random(tohum), kutle_farki(HAFIF)
    d, kaptan, sat, i = Durum(x=BASLA[0], y=BASLA[1], z=0.0, yaw=20.0), Kaptan(MERKEZ), [], 0
    z_eski, vz, yuzey, kutular = 0.0, 0.0, None, []
    while d.t < sure:
        # algılayıcılar: hepsi biraz hatalı
        z = d.z + r.gauss(0, 0.004); vz += 0.06 * ((z - z_eski) / DT - vz); z_eski = z
        a = math.radians(d.yaw); suda = (d.vx - akinti[0]) * math.cos(a) + (d.vy - akinti[1]) * math.sin(a)
        yuzey = (d.t if yuzey is None else yuzey) if d.z < 0.06 else None
        olcum = Olcum(t=d.t, derinlik=z, irtifa=DIP - d.z + r.gauss(0, 0.02), yon=d.yaw + PUSULA_HATASI + r.gauss(0, 0.3), hiz=suda * HIZ_HATASI, kare=goz.kare)
        if yuzey is not None and i % 50 == 0: olcum.gps = gps(d.t - yuzey, d, r)
        if d.z > 3.5 and i % 10 == 0: olcum.kutular = kutular = goz(d)          # saniyede 5 kare
        elif d.z <= 3.5: kutular = []

        once = len(kaptan.olaylar); k = kaptan.adim(olcum)
        dikey = derinlik_tut(k["derinlik"], replace(d, z=z, vz=vz)) - HAFIF * 9.81 / p.itici_max if k["derinlik"] else 0.0
        itki = {"ileri": k["ileri"], "donus": k["donus"], "dikey": max(-1, min(1, dikey))}
        if i % 5 == 0:
            w, h = goz.kare; s = {"t": round(d.t, 2), "durum": {n: round(getattr(d, n), 3) for n in ("x", "y", "z", "yaw", "pitch", "roll")}, "isik": 1, "itki": {n: round(v, 3) for n, v in itki.items()},
                                  "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": round(d.yaw % 360, 1)}, "kk": {"derinlik_m": round(d.z, 2), "yon_derece": round(d.yaw % 360, 1), "mod": kaptan.durum},
                                  "kutular": [[round(q[0] / w, 4), round(q[1] / h, 4), round(q[2] / w, 4), round(q[3] / h, 4), "obje", round(g, 2), "#46e08a"] for q, g in kutular]}
            if kaptan.hesap: s["tahmin"] = {"x": round(kaptan.hesap.x, 3), "y": round(kaptan.hesap.y, 3)}
            sat.append(s)
        if len(kaptan.olaylar) > once: sat[-1]["olay"] = kaptan.olaylar[-1][2]
        d = adim(d, p, itki, DT, akinti); i += 1
        if kaptan.durum == "BİTTİ": break
    return kaptan, sat, d


def dk(t): return f"{int(t // 60)}:{int(t % 60):02d}"


if __name__ == "__main__":
    obje = tuple(map(float, sys.argv[sys.argv.index("--obje") + 1:][:2])) if "--obje" in sys.argv else OBJE
    with Goz(obje) as goz: kaptan, sat, d = sur(goz)
    CIKTI.mkdir(parents=True, exist_ok=True)
    sat[0] |= {"sahne": SAHNE14, "ek": {"obje": [*obje, None, 0, 0], "sunger": SUNGER}}                     # kod/sim/izle.py aynı sahneyi çizebilsin
    (CIKTI / "sim_tam.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in sat), encoding="utf-8")
    for t, _, olay in kaptan.olaylar: print(f"[{dk(t)}] {olay}")
    if kaptan.obje: print(f"objenin yeri: ({kaptan.obje[0]:.1f}, {kaptan.obje[1]:.1f})   gerçeğinden {math.dist(kaptan.obje, obje):.1f} m uzakta".replace(".", ","))
    else: print("obje bulunamadı")
    print(f"süre {dk(d.t)}   yüzeye {kaptan.cikis} kez çıktı   yüzeyde {kaptan.yuzey_sn:.0f} saniye   eve uzaklık {math.dist((d.x, d.y), BASLA):.1f} m".replace(".", ","))
