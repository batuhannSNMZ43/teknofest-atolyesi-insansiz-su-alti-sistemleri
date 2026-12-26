"""Ders 7: bekçi (watchdog) ve bağlantı kopması denemeleri."""
import pytest
import baglanti
from guvenlik import Bekci


def test_komut_gelirken_izin_verir():
    b = Bekci(sinir=0.5)
    for k in range(20):
        b.komut_geldi(k * 0.1)
        assert b.izin(k * 0.1)


def test_komut_kesilince_yarim_saniyede_keser():
    b = Bekci(sinir=0.5)
    b.komut_geldi(4.0)
    assert b.izin(4.5) and not b.izin(4.52)


def test_hic_komut_gelmediyse_motor_calismaz():
    assert not Bekci().izin(0.0)


def test_komut_geri_gelince_yeniden_izin_verir():
    b = Bekci(sinir=0.5)
    b.komut_geldi(1.0)
    assert not b.izin(3.0)
    b.komut_geldi(3.1)
    assert b.izin(3.1)


@pytest.fixture(scope="module")
def denemeler(tmp_path_factory):
    d = tmp_path_factory.mktemp("kayit")
    return {ad: baglanti.dene(ad, d) for ad in ("bekcisiz", "bekcili")}


def test_bekcisiz_arac_tepeye_carpar(denemeler):
    assert denemeler["bekcisiz"]["carpti"]


def test_bekcili_arac_durur_ve_yuzeye_cikar(denemeler):
    s = denemeler["bekcili"]
    assert not s["carpti"] and s["yuzeyde"] and s["kopunca_yol"] < 1.5
