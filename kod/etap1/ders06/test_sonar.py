"""Geçen dersin açığı: balık üç ölçüm boyunca dursa da araç fırlamamalı; dip gerçekten değişirse filtre inat etmemeli."""
import balik
from sonar import SonarFiltre


def test_balik_artik_kandiramaz():
    assert balik.dene("test_eski", "eski") > 0.3
    assert balik.dene("test_yeni", "yeni") < 0.05


def test_dip_gercekten_degisirse_inanir():
    f = SonarFiltre()
    for _ in range(10):
        f.ekle(2.0)
    for _ in range(25):
        son = f.ekle(3.5)
    assert abs(son - 3.5) < 0.05


def test_ilk_olcum_yanlis_olsa_da_toparlar():
    f = SonarFiltre()
    f.ekle(0.4)
    for _ in range(25):
        son = f.ekle(2.0)
    assert abs(son - 2.0) < 0.05


def test_tepe_hala_asiliyor():
    s = balik.tepe("test_tepe")
    assert not s["carpti"] and s["en_yakin"] > 1.4
