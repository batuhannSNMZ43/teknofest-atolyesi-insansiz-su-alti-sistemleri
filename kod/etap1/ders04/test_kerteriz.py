import pytest

from kerteriz import PID, aci_farki


@pytest.mark.parametrize("hedef, yon, fark", [(350, 10, -20), (10, 350, 20), (90, 0, 90), (0, 90, -90), (74, 74, 0)])
def test_kisa_yoldan_doner(hedef, yon, fark):
    assert aci_farki(hedef, yon) == fark


def test_p_hata_kadar_iter():
    assert PID(kp=0.04).hesapla(hedef=10, yon=0, donus_hizi=0) == pytest.approx(0.4)


def test_d_donerken_frenler():
    assert PID(kp=0.04, kd=0.015).hesapla(10, 0, donus_hizi=20) == pytest.approx(0.4 - 0.3)


def test_i_kalan_hatayi_biriktirir():
    pid = PID(kp=0.0, ki=0.02)
    for _ in range(50):                  # bir saniye boyunca 5 derece hata
        komut = pid.hesapla(5, 0, 0)
    assert komut == pytest.approx(0.1)


def test_i_uzaktayken_beklemede():
    pid = PID(kp=0.0, ki=0.02)
    for _ in range(50):
        pid.hesapla(90, 0, 0)
    assert pid.toplam == 0


def test_komut_sinirli():
    assert PID(kp=0.04).hesapla(170, 0, 0) == 1.0 and PID(kp=0.04).hesapla(-170, 0, 0) == -1.0
