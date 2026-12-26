"""Emülatördeki STM32: GGA satırını çözer, kötü ölçümü bekletir, bozuk satırı atar; sonuç Python ile aynı."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ders08"))
from kart_gps import BAS, dene  # noqa: E402
from konum import metreye  # noqa: E402


@pytest.fixture(scope="module")
def cikti():
    return [s.split() for s in dene()]


def test_iyi_olcum_metreye_cevrilir(cikti):
    x, y = metreye(BAS[0] + 0.000054, BAS[1] + 0.000250, *BAS)
    assert cikti[0] == ["konum", "9.0", "1.0", "0.0", "0.0"]
    assert (float(cikti[3][3]), float(cikti[3][4])) == (pytest.approx(x, abs=0.06), pytest.approx(y, abs=0.06))


def test_az_uydu_bekletir_bozuk_satir_atilir(cikti):
    assert cikti[1][0] == "bekle" and cikti[2] == ["bozuk"]
