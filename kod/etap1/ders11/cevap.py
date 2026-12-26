"""Geçen dersin sorusu: obje 0,4 saniye görünüyor, kural son 5 karenin 3'ü. Hangi ayarda bildirir?"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ders10"))
from tespit import Kararli  # noqa: E402


def bildirir(kare_sn, gorunme_sn):
    k, kare = Kararli(), round(kare_sn * gorunme_sn)
    return kare, any([k.ekle(True) for _ in range(kare)])


if __name__ == "__main__":
    for ad, kare_sn, sure in (("saniyede 5 kare          ", 5, 0.4), ("saniyede 10 kare         ", 10, 0.4), ("5 kare, yarı hızla geçince", 5, 0.8)):
        n, b = bildirir(kare_sn, sure); print(f"{ad.strip()}: {n} karede gördü, {'bildirdi' if b else 'bildirmedi'}")
