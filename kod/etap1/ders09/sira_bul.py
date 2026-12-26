"""Kareleri hangi sırayla gezersek yol kısalır? Bütün sıraları dener."""
from itertools import permutations
from math import dist


def yollar(bas, kareler, varis):
    """{("Kare 1", "Kare 2"): metre, ...} kısadan uzuna"""
    sonuc = {}
    for sira in permutations(kareler):
        noktalar = [bas] + [kareler[ad] for ad in sira] + [varis]
        sonuc[sira] = sum(dist(a, b) for a, b in zip(noktalar, noktalar[1:]))
    return dict(sorted(sonuc.items(), key=lambda s: s[1]))


if __name__ == "__main__":
    for sira, m in yollar((0, 0), {"Kare 1": (10, 30), "Kare 2": (25, 10)}, (0, 5)).items():
        print(" -> ".join(sira) + f": {m:.1f} m")
