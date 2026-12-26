import pytest

from pusula import kayma_bul, yon_hesapla

KAYMA = (12.0, 3.5)   # aracın kendi alanı, mikrotesla


@pytest.mark.parametrize("alan, yon", [
    ((25, 0), 0), ((0, -25), 90), ((-25, 0), 180), ((0, 25), 270)])
def test_dort_ana_yon(alan, yon):
    assert yon_hesapla(*alan) == pytest.approx(yon)


def test_kayma_cikarilinca_yon_duzelir():
    yon = yon_hesapla(0 + 12.0, -25 + 3.5, KAYMA)
    assert yon == pytest.approx(90)


def test_merkez_tam_turdan_bulunur(tam_tur):
    ox, oy = kayma_bul(tam_tur(KAYMA))
    assert ox == pytest.approx(12.0, abs=0.6)
    assert oy == pytest.approx(3.5, abs=0.6)


def test_yarim_tur_yetmez(tam_tur):
    with pytest.raises(ValueError):
        kayma_bul(tam_tur(KAYMA, son=150))
