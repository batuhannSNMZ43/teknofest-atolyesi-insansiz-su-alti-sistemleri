import math


def yon_hesapla(x, y, kayma=(0.0, 0.0)):
    x = x - kayma[0]
    y = y - kayma[1]
    return math.degrees(math.atan2(-y, x)) % 360


def kayma_bul(olcumler):
    xler = [x for x, y in olcumler]
    yler = [y for x, y in olcumler]
    merkez = ((min(xler) + max(xler)) / 2,
              (min(yler) + max(yler)) / 2)

    dilimler = {int(yon_hesapla(x, y, merkez) // 45)
                for x, y in olcumler}
    if len(dilimler) < 8:
        raise ValueError("Araç tam tur dönmedi")
    return merkez


if __name__ == "__main__":
    for x, y in [(25, 0), (0, -25), (-25, 0), (0, 25)]:
        print(f"x {x:4}  y {y:4}  yön {yon_hesapla(x, y):5.0f}°")
