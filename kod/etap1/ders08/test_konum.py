"""Ölü hesap, GPS bekleme, metreye çevirme ve şamandıra."""
import math
import pytest
from konum import AkintiliHesap, GpsBekle, OluHesap, metreye, samandira_kaymasi
from sinyal import kalan


def test_kuzeye_ve_doguya_gider():
    h = OluHesap(0, 0)
    for _ in range(100): h.adim(1.0, 0, 0.1)
    for _ in range(100): h.adim(0.5, 90, 0.1)
    assert (h.x, h.y) == (pytest.approx(10), pytest.approx(5))


def test_kaba_olcum_beklenir_iyi_olcumler_ortalanir():
    b = GpsBekle(adet=3)
    assert b.ekle(50, 50, 4, 6.4) is None and b.iyi == []
    assert b.ekle(1, 2, 8, 1.2) is None and b.ekle(2, 3, 9, 1.0) is None
    assert b.ekle(3, 4, 9, 1.0) == (2, 3)


def test_duzeltme_akintiyi_ogrenir():
    h = AkintiliHesap(0, 0)
    for _ in range(100): h.adim(0, 0, 0.1)
    h.duzelt(1.0, -2.0)
    for _ in range(100): h.adim(0, 0, 0.1)
    assert (h.x, h.y) == (pytest.approx(2.0), pytest.approx(-4.0))


def test_enlem_boylam_metreye_cevrilir():
    x, y = metreye(41.001, 29.001, 41.0, 29.0)
    assert x == pytest.approx(111.32, abs=0.01) and y == pytest.approx(111.32 * math.cos(math.radians(41)), abs=0.01)


def test_samandira_kablo_kadar_uzaklasabilir():
    assert samandira_kaymasi(5, 3) == pytest.approx(4.0) and samandira_kaymasi(3.5, 3) == pytest.approx(1.8, abs=0.01)


def test_gps_sinyali_deniz_suyunda_soner():
    assert kalan(0) == 1 and 0.0001 < kalan(5) < 0.0005
