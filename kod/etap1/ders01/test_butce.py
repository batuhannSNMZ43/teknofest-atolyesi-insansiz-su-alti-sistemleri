import pytest
from butce import rota_uzunlugu, gereken_hiz, batarya_dakika

ROTA = [(6, 5), (12, 26), (31, 19), (7.5, 6.5)]


def test_rota_uzunlugu():
    assert rota_uzunlugu(ROTA) == pytest.approx(21.84 + 20.25 + 26.62, abs=0.02)


def test_tek_nokta_sifir():
    assert rota_uzunlugu([(3, 4)]) == 0


def test_gereken_hiz_yuzey_beklemesini_duser():
    # 600 sn görev, 4 kez 20 sn yüzeyde: yüzmeye 520 sn kalır
    assert gereken_hiz(68.71, 600, 4 * 20) == pytest.approx(68.71 / 520, abs=1e-4)


def test_zaman_kalmazsa_hata():
    with pytest.raises(ValueError):
        gereken_hiz(50, 60, 60)


def test_batarya_dakika():
    assert batarya_dakika(100, 150) == pytest.approx(32.0)


def test_batarya_guvenlik_payi():
    assert batarya_dakika(100, 150, guvenlik=1.0) == pytest.approx(40.0)
