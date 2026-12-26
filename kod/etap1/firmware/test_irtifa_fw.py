"""Emülatördeki STM32, sonar satırlarını okuyup Python ile aynı dikey komutu vermeli; yanlış yankı motoru zıplatmamalı."""
import json, sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders05")]
from derle import derle  # noqa: E402
from renode import calistir_irtifa  # noqa: E402
import ucus  # noqa: E402

TIM3_CCR3, TIM3_CCR4 = 0x4000043C, 0x40000440


def test_kart_python_ile_ayni_komutu_verir():
    ucus.basamak("test_fw")
    adim = json.loads((ucus.CIKTI / "girdi_test_fw.json").read_text(encoding="utf-8"))[:80]
    s = calistir_irtifa(derle("irtifa"), [a["olcum"] for a in adim], oku=(TIM3_CCR3, TIM3_CCR4))
    kart = [int(v) / 1000 for v in s.uart.split()]
    assert len(kart) == len(adim)
    for k, a in zip(kart, adim):
        assert k == pytest.approx(a["komut"], abs=0.003)
    assert s.yazmac[TIM3_CCR3] == s.yazmac[TIM3_CCR4] == pytest.approx(1500 + 400 * kart[-1], abs=2)


def test_tek_yanlis_yanki_karti_ziplatmaz():
    s = calistir_irtifa(derle("irtifa"), [2.0] * 8 + [0.4] + [2.0] * 4)
    assert all(abs(int(v)) < 20 for v in s.uart.split())
