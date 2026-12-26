import pytest
from arac import AracParam, Durum, adim


def calistir(d, p, itki, sn):
    for _ in range(int(sn / 0.02)):
        d = adim(d, p, itki)
    return d


def test_notr_arac_derinlik_korur():
    p = AracParam()
    p.hacim = p.kutle / p.su_yogunlugu  # tam nötr
    d = calistir(Durum(z=3.0), p, {}, 30)
    assert abs(d.z - 3.0) < 0.05


def test_pozitif_yuzerlik_yukari_cikar():
    p = AracParam(kutle=17.5)
    d0 = Durum(z=3.0)
    d = calistir(d0, p, {}, 20)
    assert d.z < d0.z
    assert d.z >= 0.0
    assert d.z < 0.05  # yüzeye ulaştı


def test_ileri_itki_limit_hiz():
    p = AracParam(); p.hacim = p.kutle / p.su_yogunlugu
    d = calistir(Durum(z=2.0), p, {"ileri": 1.0}, 50)
    v1 = d.vx
    d = calistir(d, p, {"ileri": 1.0}, 10)
    assert abs(d.vx - v1) / d.vx < 0.01
    assert 0.4 <= d.vx <= 1.2


def test_donus_isareti():
    p = AracParam(); p.hacim = p.kutle / p.su_yogunlugu
    d = calistir(Durum(z=2.0), p, {"donus": 0.5}, 3)
    assert d.yaw > 0


def test_agir_arac_dibe_oturur():
    p = AracParam(hacim=16.5 / 1025, dip=6.0)   # 1,5 kg fazla ağır
    d = Durum(z=0.1)
    for _ in range(int(40 / 0.02)):
        d = adim(d, p, {})
    assert d.z == pytest.approx(6.0, abs=0.01)
    assert d.vz == pytest.approx(0.0, abs=1e-6)


def test_yan_itki_burnu_dondurmeden_saga_kaydirir():
    d = Durum(z=3.0, yaw=90.0)                     # burun +y: sağ taraf −x
    for _ in range(200):
        d = adim(d, AracParam(), {"yan": 0.5})
    assert d.x < -1 and abs(d.y) < 0.05 and d.yaw == 90.0
