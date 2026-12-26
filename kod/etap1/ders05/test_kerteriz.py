"""Geçen dersin açığı kapandı mı? Eski davranış bozulmadan, ipe takılan araç artık fırlamamalı."""
import pytest

import takilma


def test_eski_kod_firlatiyordu():
    assert takilma.dene("eski")["asma"] > 30


def test_yeni_kod_firlatmaz_ve_hedefe_oturur():
    s = takilma.dene("yeni")
    assert s["asma"] < 12 and abs(s["kalan"]) < 1


@pytest.mark.parametrize("bas", [0, 90, 180, 270])
def test_duzeltme_normal_donusu_bozmaz(bas):
    """Takılma yokken düzeltilmiş kod, eskisiyle aynı dönüşü yapar ve kabloya rağmen hedefte kalır."""
    eski, yeni = takilma.dene("kablo_eski", bas=bas), takilma.dene("kablo", bas=bas)
    assert abs(yeni["kalan"]) < 1 and yeni["asma"] <= eski["asma"] + 0.1 and yeni["oturma"] <= eski["oturma"] + 0.1
