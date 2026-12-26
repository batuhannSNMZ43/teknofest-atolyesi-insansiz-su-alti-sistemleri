"""Emülatördeki STM32, altı iticiye Python'daki matrisle aynı darbeleri vermeli; açılışta iki saniye 'dur' demeli."""
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders06")]
from derle import derle  # noqa: E402
from itici import dagit, olcekle  # noqa: E402
from renode import calistir_iticiler  # noqa: E402

KOMUT = [(0.5, 0, 0, 0), (0, 0.6, 0, 0), (0, 0, -0.3, 0), (1.0, 0.4, 0, 0.25), (0, 0, 0, -1.0)]


def test_alti_darbe_python_ile_ayni():
    acilis, *okunan = calistir_iticiler(derle("iticiler"), KOMUT)
    assert acilis == [1500] * 6
    for (ileri, yan, donus, dikey), darbe in zip(KOMUT, okunan):
        beklenen = [1500 + 400 * m for m in olcekle(dagit(ileri, yan, donus))] + [1500 + 400 * dikey] * 2
        assert darbe == pytest.approx(beklenen, abs=2)
