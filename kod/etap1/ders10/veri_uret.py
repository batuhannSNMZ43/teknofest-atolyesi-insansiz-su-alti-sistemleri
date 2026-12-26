"""Eğitim, doğrulama ve sınav görüntülerini üretir; çerçeveleri simülasyon yazar.  python veri_uret.py [kaç]"""
import math, random, sys
from pathlib import Path

from goruntu import DIP, KOK, Kamera, durum

VERI = KOK / "build" / "ders10" / "veri"


def sahne(r):
    x, y, yaw = r.uniform(-4, 36), r.uniform(-6, 30), r.uniform(0, 360)
    irtifa = r.uniform(0.8, 2.4)
    d = durum(x, y, DIP - irtifa, yaw, r.uniform(-5, 5), r.uniform(-5, 5), r.uniform(0, 100))

    def onune(a, b):
        u, s = r.uniform(a, b), math.radians(yaw + r.uniform(-32, 32))
        return x + u * math.cos(s), y + u * math.sin(s)
    var = r.random() < 0.75
    ox, oy = onune(1.3, 6.5)
    ek = {"obje": [ox, oy, None if var else 60, r.uniform(0, 360), r.uniform(-12, 12)]}
    if r.random() < 0.5: ek["sunger"] = [*onune(1.3, 6), r.uniform(0.2, 0.45)]
    return d, r.choice([1, 1, 1, 0.5, 0]), ek


def uret(ad, n, tohum):
    r = random.Random(tohum); g, e = VERI / "images" / ad, VERI / "labels" / ad
    g.mkdir(parents=True, exist_ok=True); e.mkdir(parents=True, exist_ok=True)
    with Kamera() as k:
        for i in range(n):
            jpg, kutu = k.cek(*sahne(r))
            (g / f"{i:04d}.jpg").write_bytes(jpg)
            (e / f"{i:04d}.txt").write_text("" if not kutu else f"0 {kutu[0] + kutu[2] / 2:.5f} {kutu[1] + kutu[3] / 2:.5f} {kutu[2]:.5f} {kutu[3]:.5f}\n")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    for ad, m, t in (("egitim", n, 1), ("dogrulama", n // 8, 2), ("sinav", n // 4, 3)): uret(ad, m, t); print(ad, m, flush=True)
    (VERI / "veri.yaml").write_text(f"path: {VERI.as_posix()}\ntrain: images/egitim\nval: images/dogrulama\ntest: images/sinav\nnames: [obje]\n", encoding="utf-8")
