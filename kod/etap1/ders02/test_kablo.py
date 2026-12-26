import json
from pathlib import Path

from kablo import ulasir, parazit, cozumle_crcsiz
from telemetri import paketle, akistan_ayikla

DEVRE = json.loads((Path(__file__).resolve().parents[2] / "sim" / "devre.json").read_text(encoding="utf-8"))
STM_TX, JET_RX = "stm.PA2 · USART2_TX", "jet.pin 10 · UART1_RXD"
ORNEK = {"sira": 1, "zaman_ms": 50, "x": 12.5, "y": 25.75, "irtifa": 2.4, "derinlik": 3.1, "yon": 37.5,
         "pil_mv": 15800, "durum": 2, "bayrak": 1}


def test_dogru_baglantida_veri_ulasir():
    assert ulasir(DEVRE, STM_TX, JET_RX)


def test_tx_tx_baglantida_veri_ulasmaz():
    yanlis = {"u_tx": {"b": STM_TX}, "u_rx": {"a": "jet.pin 10 · UART1_RXD", "b": "stm.PA3 · USART2_RX"}}
    assert not ulasir(DEVRE, STM_TX, JET_RX, yanlis)


def test_parazit_tohumlu_ve_bit_cevirir():
    akis = paketle(ORNEK) * 50
    a, yer_a = parazit(akis, 0.002, tohum=4)
    b, yer_b = parazit(akis, 0.002, tohum=4)
    assert a == b and yer_a == yer_b and yer_a
    assert sum(bin(x ^ y).count("1") for x, y in zip(akis, a)) == len(yer_a)


def test_crcsiz_cozum_bozuk_degeri_kabul_eder_crcli_atar():
    p = bytearray(paketle(ORNEK))
    p[19] ^= 0x80                                    # derinlik alanının yüksek baytı
    assert cozumle_crcsiz(bytes(p))[0]["derinlik"] > 300
    assert akistan_ayikla(bytes(p)) == []
