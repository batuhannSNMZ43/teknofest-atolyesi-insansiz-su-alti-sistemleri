"""Renk modeli, renkle bulma, kararlı tespit, haritaya çevirme ve eğitilen ağ."""
import math

import cv2
import numpy as np
import pytest

import tespit
from ara import CIKTI, ara, kareler, rota, yarim
from olc import olc
from renk import kalan


@pytest.fixture(scope="module")
def kare(): return kareler(rota())[0][280]


def test_kirmizi_once_soner():
    assert kalan("kırmızı", 5) == pytest.approx(0.105, abs=0.01) and kalan("yeşil", 5) > 0.5


def test_ham_karede_bulur_duzeltilmiste_kuma_aldanir(kare):
    ham, duz = tespit.renkle_bul(kare), tespit.renkle_bul(tespit.renk_duzelt(kare))
    assert len(ham) == 1 and ham[0][2] < 120
    assert max(k[2] for k in duz) > 200                     # kum lekesinin tamamı "kırmızı"


def test_tek_kareye_inanmaz():
    k = tespit.Kararli()
    assert [k.ekle(g) for g in (1, 0, 0, 1, 0)] == [False] * 5
    assert [k.ekle(g) for g in (1, 1)] == [False, True]


def test_haritaya_cevirme():
    """Bilinen bir noktayı görüntüye izdüşürüp geri çeviririz."""
    irtifa, ileri, sag, h, w = 1.4, 2.5, 0.6, 360, 640
    f = h / 2 / math.tan(math.radians(31)); e = math.radians(tespit.KAMERA_EGIM)
    derin = ileri * math.cos(e) + irtifa * math.sin(e); asagi = irtifa * math.cos(e) - ileri * math.sin(e)
    x, y = tespit.haritaya(w / 2 + f * sag / derin, h / 2 + f * asagi / derin, w, h, 10, 20, 90, irtifa)
    assert (x, y) == (pytest.approx(10 - 0.6, abs=0.01), pytest.approx(20 + 2.5 + 0.33, abs=0.01))
    assert tespit.haritaya(320, 10, w, h, 0, 0, 0, irtifa) is None


def test_model_sinavda_rengi_gecer(sinav):
    m = tespit.Model()
    b, t, y = olc(lambda k: [q for q, _ in m.bul(k)], sinav); rb, _, ry = olc(tespit.renkle_bul, sinav)
    assert b / t > 0.9 and y < ry and b > rb


def test_arama_objeyi_bildirir(tmp_path):
    s = ara("kararli", tmp_path)
    assert s["bildirim"] and s["hata"] < 0.5
    assert s["dogru"] == s["gorulen"] and s["yanlis"] == 0


def test_yarim_gorunen_obje_olcume_girmez():
    """Çerçevesi olmayan ama bir ucu görünen obje ne doğru ne yanlış sayılır."""
    sat = rota(); g = kareler(sat)[1]; son = max(i for i, k in enumerate(g) if k)
    assert yarim(sat[son + 1]["durum"]) and not yarim(sat[son + 40]["durum"]) and not yarim(sat[0]["durum"] | {"yaw": 180})
