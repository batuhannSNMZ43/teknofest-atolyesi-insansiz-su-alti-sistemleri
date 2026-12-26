"""Kaptan'ın testleri. Hızlı olsun diye kamera yerine objenin karedeki yerini geometriyle veren GeoGoz kullanılır;
gerçek görüntü ve modelle koşmak için: python tam_gorev.py"""
import math

import pytest

from kaptan import KAMERA_YUKARI, Kaptan, Olcum, aci_farki, arama_yolu
from tam_gorev import BASLA, DIP, sur
from tespit import KAMERA_ACISI, KAMERA_EGIM


class GeoGoz:
    kare = (640, 360)

    def __init__(self, obje, menzil=5.0): self.obje, self.menzil = obje, menzil

    def __call__(self, d):
        if self.obje is None: return []
        w, h = self.kare; f = h / 2 / math.tan(math.radians(KAMERA_ACISI / 2)); a, e = math.radians(d.yaw), math.radians(KAMERA_EGIM)
        dx, dy, asagi = self.obje[0] - d.x, self.obje[1] - d.y, DIP - d.z + KAMERA_YUKARI
        ileri, sag = dx * math.cos(a) + dy * math.sin(a) - 0.33, dy * math.cos(a) - dx * math.sin(a)
        derin = ileri * math.cos(e) + asagi * math.sin(e)
        if derin < 0.3 or math.hypot(ileri, sag) > self.menzil: return []
        x, y = w / 2 + f * sag / derin, h / 2 + f * (asagi * math.cos(e) - ileri * math.sin(e)) / derin
        return [([x - 20, y - 20, 40, 40], 0.9)] if 0 < x < w and 0 < y < h else []


@pytest.mark.parametrize("obje", [(31.4, 19.3), (26.5, 21.5), (33.5, 14.5), (28.0, 16.0)])
def test_objeyi_nerede_olursa_olsun_bulur_ve_doner(obje):
    k, sat, d = sur(GeoGoz(obje))
    assert k.durum == "BİTTİ" and k.obje
    assert math.dist(k.obje, obje) < 1.5                 # GPS'in kendi hatası dahil
    assert math.dist((d.x, d.y), BASLA) < 2.5
    assert k.cikis <= 5 and k.yuzey_sn <= 60


def test_obje_yoksa_uydurmaz_ve_eve_doner():
    k, _, d = sur(GeoGoz(None))
    assert k.durum == "BİTTİ" and k.obje is None and math.dist((d.x, d.y), BASLA) < 2.5


def test_tek_karelik_yanlis_alarma_inanmaz():
    k = Kaptan((0, 0)); k.durum = "GPS"
    k.adim(Olcum(t=0, derinlik=4.5, irtifa=1.5, yon=0, hiz=0, kutular=[([300, 200, 40, 40], 0.9)]))
    assert k.goreli is None


@pytest.mark.parametrize("kutu", [[300, 20, 40, 10], [300, 95, 40, 10]])
def test_baliga_ve_cok_uzaga_inanmaz(kutu):
    k = Kaptan((0, 0))
    for i in range(10): k.adim(Olcum(t=i / 5, derinlik=4.5, irtifa=1.5, yon=0, hiz=0, kutular=[(kutu, 0.9)]))
    assert k.goreli is None


def test_arama_yolu_bolgenin_icinde_ve_serit_serit():
    yol = arama_yolu((30, 18), 5)
    assert len(yol) == 6 and all(25 <= x <= 35 and 13 <= y <= 23 for x, y in yol)
    assert all(yol[i][1] == yol[i + 1][1] for i in range(0, 6, 2))


def test_aci_farki_kisa_yoldan():
    assert aci_farki(350, 10) == -20 and aci_farki(10, 350) == 20
