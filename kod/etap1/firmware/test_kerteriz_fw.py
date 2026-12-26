"""Emülatördeki STM32, Python ile aynı girdiye aynı dönüş komutunu vermeli; motor darbeleri doğru olmalı."""
import json
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders04")]
from derle import derle  # noqa: E402
from renode import calistir_kerteriz  # noqa: E402
import donus  # noqa: E402

TIM1_CCR1, TIM1_CCR2 = 0x40010034, 0x40010038


def test_kart_python_ile_ayni_komutu_verir():
    donus.dene("test_fw", "pid_kablo")
    adimlar = json.loads((donus.CIKTI / "girdi_test_fw.json").read_text(encoding="utf-8"))[:150]
    s = calistir_kerteriz(derle("kerteriz"), adimlar, oku=(TIM1_CCR1, TIM1_CCR2))
    kart = [int(v) / 1000 for v in s.uart.split()]
    assert len(kart) >= 149
    for k, a in zip(kart, adimlar):
        assert k == pytest.approx(a["komut"], abs=0.003)
    sol, sag = s.yazmac[TIM1_CCR1], s.yazmac[TIM1_CCR2]
    assert sol + sag == pytest.approx(3000, abs=2) and sol - 1500 == pytest.approx(400 * kart[-1], abs=2)
