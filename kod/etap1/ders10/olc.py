"""Bir bulucuyu etiketli görüntülerle ölçer: kaç objeyi buldu, kaç kez yanıldı?"""
import cv2
import numpy as np


def resim_oku(yol):
    """cv2.imread Windows'ta Türkçe harfli klasörü açamaz; dosyayı Python okur, OpenCV çözer."""
    return cv2.imdecode(np.fromfile(str(yol), np.uint8), cv2.IMREAD_COLOR)


def ortusme(a, b):
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y / (a[2] * a[3] + b[2] * b[3] - x * y)


def olc(bul, klasor, ad="sinav"):
    """bul(kare) -> [[x, y, en, boy], ...]; dönen: bulunan, toplam obje, yanlış alarm"""
    bulunan = toplam = yanlis = 0
    for g in sorted((klasor / "images" / ad).glob("*.jpg")):
        kare = resim_oku(g); h, w = kare.shape[:2]
        t = (klasor / "labels" / ad / (g.stem + ".txt")).read_text().split()
        gercek = None
        if t: x, y, en, boy = [float(a) for a in t[1:]]; gercek = [(x - en / 2) * w, (y - boy / 2) * h, en * w, boy * h]
        kutular = bul(kare); dogru = [k for k in kutular if gercek and ortusme(k, gercek) > 0.4]
        toplam += gercek is not None; bulunan += bool(dogru); yanlis += len(kutular) - len(dogru)
    return bulunan, toplam, yanlis
