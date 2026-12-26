"""Su renkleri nasıl yutar? Basit sönme modeli (kıyı suyu, 1/metre)."""
from math import exp

SONME = {"kırmızı": 0.45, "yeşil": 0.12, "mavi": 0.15}


def kalan(renk, metre):
    return exp(-SONME[renk] * metre)


if __name__ == "__main__":
    for m in (1, 3, 5):
        print(f"{m} metrede: " + ", ".join(f"{r} yüzde {100 * kalan(r, m):.0f}" for r in SONME))
