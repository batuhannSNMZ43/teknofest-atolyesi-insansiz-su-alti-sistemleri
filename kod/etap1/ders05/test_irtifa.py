"""Filtre ve dikey PID: her parça söz verdiği işi yapıyor mu?"""
import pytest

from irtifa import IrtifaPID, SonarFiltre, mesafe


def test_ses_gidip_gelir():
    assert mesafe(0.004) == pytest.approx(3.0)          # 4 ms, 1500 m/sn: 6 metre yol, dip 3 metrede


def test_tek_yanlis_yanki_filtreden_gecmez():
    f = SonarFiltre(yumusak=1.0)
    for v in [2.00, 2.02, 1.98, 2.01]:
        f.ekle(v)
    assert f.ekle(0.40) == pytest.approx(2.00)


def test_yumusatma_kucuk_titremeyi_azaltir():
    f = SonarFiltre()
    c = [f.ekle(2.0 + (0.05 if i % 2 else -0.05)) for i in range(60)]
    assert max(c[20:]) - min(c[20:]) < 0.06


def test_filtre_gercek_degisimi_izler():
    f = SonarFiltre()
    for _ in range(10):
        f.ekle(2.0)
    for _ in range(12):
        son = f.ekle(3.0)
    assert son == pytest.approx(3.0, abs=0.03)


def test_dibe_yakinsa_yukari_iter():
    assert IrtifaPID(kp=0.8).hesapla(hedef=2.0, irtifa=1.5) == pytest.approx(0.4)
    assert IrtifaPID(kp=0.8).hesapla(hedef=2.0, irtifa=2.5) == pytest.approx(-0.4)


def test_birikim_sinirli_ve_uzakta_sifir():
    pid = IrtifaPID(kp=0.0, ki=1.0)
    for _ in range(500):
        pid.hesapla(2.0, 1.6)
    assert pid.toplam == 1.0
    pid.hesapla(2.0, 0.5)
    assert pid.toplam == 0.0
