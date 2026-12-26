"""Birleşik STM32 programının testleri: gerçek makine kodu, emülatördeki kartta çalışır."""
import pytest

from kart_arac import Kart, gga, imzala
from ms5837 import ORNEK, derinlik_hesapla, paskal

DUR = [1500] * 6


@pytest.fixture(scope="module")
def kart():
    with Kart() as k:
        k.adim(2.1, k.sonar(3.0))
        yield k


def surdur(k, sn, komut, *ek):
    """Jetson gibi saniyede 10 komut yollayarak sürer; son motor değerlerini ve son paketi döndürür."""
    for _ in range(round(sn * 10)): m = k.adim(0.1, k.jetson(imzala(komut)), *ek)
    return m, k.oku()[-1]


def test_basinc_formulu_ureticinin_ornegini_verir():
    assert paskal(*ORNEK) == pytest.approx(399980, abs=10)
    assert derinlik_hesapla(101325 + 1025 * 9.81 * 5) == pytest.approx(5)


def test_komut_gelmeden_motorlar_donmez(kart):
    assert kart.adim(0.1) == DUR and kart.oku()[-1]["durum"] == 0


def test_algilayicilar_dogru_okunur(kart):
    kart.adim(1.0, kart.yon(137), kart.derinlik(2.5), kart.sonar(3.2))
    kart.adim(0.2, kart.sonar(3.2), kart.gps(gga(0, 0))); kart.adim(0.3, kart.sonar(3.2), kart.gps(gga(12.0, -7.5)))
    p = kart.oku()[-1]
    assert p["yon"] == pytest.approx(137, abs=0.5) and p["derinlik"] == pytest.approx(2.5, abs=0.03) and p["irtifa"] == pytest.approx(3.2, abs=0.1)
    assert (p["x"], p["y"]) == (pytest.approx(12, abs=0.1), pytest.approx(-7.5, abs=0.1)) and p["bayrak"] & 15 == 15


def test_komutlar_dogru_motorlara_gider(kart):
    m, p = surdur(kart, 0.3, "K,50,0,0,0"); assert m == [1700] * 4 + [1500] * 2 and p["durum"] == 1
    m, _ = surdur(kart, 0.3, "K,0,50,0,0"); assert m[:4] == [1700, 1300, 1300, 1700]
    m, _ = surdur(kart, 0.3, "K,0,0,50,0"); assert m[:4] == [1700, 1300, 1700, 1300]
    m, _ = surdur(kart, 0.3, "K,100,0,100,0"); assert max(m) <= 1900 and min(m) >= 1100


def test_derinlik_tutar(kart):
    kart.adim(1.0, kart.derinlik(2.0), kart.sonar(3.5)); m, _ = surdur(kart, 1.0, "K,0,0,0,300", kart.sonar(3.5)); assert m[4] == m[5] > 1700
    kart.adim(0.2, kart.derinlik(4.0)); m, _ = surdur(kart, 1.5, "K,0,0,0,300", kart.sonar(3.5)); assert m[4] < 1500


def test_dibe_carpmaz(kart):
    for _ in range(3): surdur(kart, 0.5, "K,0,0,0,900", kart.sonar(0.3))
    assert surdur(kart, 0.5, "K,0,0,0,900", kart.sonar(0.3))[0][4] == 1500


def test_bozuk_komut_uygulanmaz(kart):
    kart.adim(0.7); m = [kart.adim(0.1, kart.jetson("$K,90,0,0,0*00\r")) for _ in range(5)][-1]
    assert m == DUR


def test_jetson_susarsa_durur(kart):
    assert surdur(kart, 0.3, "K,50,0,0,0")[0][0] == 1700
    assert kart.adim(0.4)[0] == 1700 and kart.adim(0.3) == DUR and kart.oku()[-1]["durum"] == 2


def test_su_girerse_durur_ve_alarm_kalir(kart):          # en sonda: alarm yeniden açılana kadar silinmez
    kart.adim(0.1, kart.su(True)); kart.adim(0.1, kart.su(False))
    m, p = surdur(kart, 0.3, "K,50,0,0,300"); assert m == DUR and p["durum"] == 3 and p["bayrak"] & 16
