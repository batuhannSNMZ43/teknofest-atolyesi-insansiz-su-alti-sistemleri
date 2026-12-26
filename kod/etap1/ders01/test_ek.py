"""Ders 1 meydan okuması: 40 Wh batarya, araç ortalama 220 W çekiyor, görev 10 dakika."""
import pytest
from butce import batarya_dakika


def test_meydan_okuma_cevabi():
    dakika = batarya_dakika(40, 220)
    assert dakika == pytest.approx(8.73, abs=0.01)
    assert dakika < 10                       # yetmez
    en_az_wh = 10 / 60 * 220 / 0.8
    assert en_az_wh == pytest.approx(45.83, abs=0.01)   # en az ≈ 46 Wh
