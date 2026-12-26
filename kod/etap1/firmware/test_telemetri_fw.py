"""STM32 telemetri programı: Renode'da çalışır, UART'tan çıkan paketler Python coz() ile çözülür."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ders02"))
from telemetri import akistan_ayikla, PAKET_BOYU  # noqa: E402
from derle import derle  # noqa: E402
from renode import calistir_hil  # noqa: E402

ADIMLAR = [dict(t=i * 0.05, x=12.5, y=25.75, irtifa=2.4, derinlik=3.1 + i * 0.01, yon=37.5, pil_mv=15800, durum=2, bayrak=1)
           for i in range(30)]   # 1,5 sn (emülatör açılışta ~0,25 sn bekliyor)


@pytest.fixture(scope="module")
def paketler():
    sonuc = calistir_hil(derle("telemetri"), ADIMLAR)
    return sonuc, akistan_ayikla(sonuc.uart_bayt)


def test_paketler_python_ile_cozulur(paketler):
    sonuc, p = paketler
    assert len(sonuc.uart_bayt) == len(p) * PAKET_BOYU   # artık bayt yok, hepsi geçerli paket
    assert 20 <= len(p) <= 30                            # 1,5 sn'de 20 Hz


def test_sira_artar_ve_degerler_dogru(paketler):
    _, p = paketler
    assert [a["sira"] for a in p] == list(range(p[0]["sira"], p[0]["sira"] + len(p)))
    assert p[0]["x"] == 12.5 and p[0]["pil_mv"] == 15800
    assert 3.30 <= p[-1]["derinlik"] <= 3.39          # son adımlardaki derinlik


def test_zaman_ms_yirmi_hertz(paketler):
    _, p = paketler
    farklar = {b["zaman_ms"] - a["zaman_ms"] for a, b in zip(p, p[1:])}
    assert farklar == {50}
