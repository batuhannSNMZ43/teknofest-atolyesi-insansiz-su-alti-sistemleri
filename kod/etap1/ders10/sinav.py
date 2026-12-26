"""Hiç görülmemiş 200 görüntüde sınav: renkle bulma mı, model mi?"""
import tespit
from ara import CIKTI
from olc import olc
from veri_uret import VERI

if __name__ == "__main__":
    m = tespit.Model()
    for ad, bul in (("renk", tespit.renkle_bul), ("model", lambda k: [q for q, _ in m.bul(k)])):
        b, t, y = olc(bul, VERI); print(f"{ad:5}: {t} objenin {b} tanesini buldu, {y} yanlış alarm")
