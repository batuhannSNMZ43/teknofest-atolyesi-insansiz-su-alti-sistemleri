"""Şemadaki her bacak, birleşik programda gerçekten o iş için açılmış mı?"""
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "semalar"))
from ciz import KART  # noqa: E402

KOD = (KOK / "arac" / "main.c").read_text(encoding="utf-8")
ISLEV_NO = {"TIM1": 1, "TIM3": 2, "I2C1": 4, "USART2": 7, "USART3": 7, "UART4": 8}


def test_bacaklar_kodla_ayni():
    acilan = {(p, int(n)): int(a) for p, n, a in re.findall(r"bacak\(GPIO([A-E]), (\d+), (\d+)\)", KOD)}
    assert "for (int n = 9; n <= 14; n++) if (n != 10 && n != 12) bacak(GPIOE, n, 1);" in KOD
    acilan.update({("E", n): 1 for n in (9, 11, 13, 14)})
    sema = {(b[1], int(b[2:])): ISLEV_NO[i.split()[0]] for b, _, i, *_ in KART if i.split()[0] in ISLEV_NO}
    assert sema == acilan
    assert "IDR(GPIOC) & (1u << 1)" in KOD and "ADC1_SQR3 = 14" in KOD      # PC1 su, PC4 pil


def test_her_bacak_bir_kez_kullanilir():
    assert len({k[0] for k in KART}) == len(KART) == len({k[1] for k in KART})


def test_baslikta_yazanla_ayni():
    for bacak, *_ in KART: assert bacak in KOD[:KOD.index("#include")]
