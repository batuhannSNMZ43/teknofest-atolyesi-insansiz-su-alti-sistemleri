YATAY = {               # ileri, yan, dönüş
    "ön sol":   (1,  1,  1),
    "ön sağ":   (1, -1, -1),
    "arka sol": (1, -1,  1),
    "arka sağ": (1,  1, -1),
}


def dagit(ileri, yan, donus):
    return [a * ileri + b * yan + c * donus
            for a, b, c in YATAY.values()]


def kirp(motor):
    return [max(-1.0, min(1.0, m)) for m in motor]


def olcekle(motor):
    buyuk = max(1.0, max(abs(m) for m in motor))
    return [m / buyuk for m in motor]


if __name__ == "__main__":
    for ad, komut in [("ileri", (0.6, 0, 0)), ("sağa kay", (0, 0.6, 0)), ("sağa dön", (0, 0, 0.6))]:
        print(f"{ad:9}", *[f"{m:+.1f}" for m in dagit(*komut)])
