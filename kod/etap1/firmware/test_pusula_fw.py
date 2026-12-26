"""Emülatördeki STM32, gerçek I2C hattından LSM9DS1 modelini okur; yön Python'daki hesapla aynı çıkmalı."""
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders03")]
from derle import derle  # noqa: E402
from pusula import yon_hesapla  # noqa: E402
from renode import calistir_pusula  # noqa: E402

ALANLAR = [(25.0, 0.0), (0.0, -25.0), (-25.0, 0.0), (0.0, 25.0), (12.0, -21.5)]


def satirlar(elf, alanlar):
    return [l for l in calistir_pusula(elf, alanlar).uart.replace("\r", "").split("\n") if l]


def test_kimlik_ve_yon():
    s = satirlar(derle("pusula"), ALANLAR)
    assert s[0] == "Pusula bulundu, kimlik 0x3D"
    olcum = [[int(v) / 100 for v in l.split()] for l in s[1:]]
    assert len(olcum) >= len(ALANLAR) - 1
    for x, y, yon in olcum:
        assert (yon - yon_hesapla(x, y) + 180) % 360 - 180 == pytest.approx(0, abs=0.1)
    assert {round(o[2] / 10) * 10 % 360 for o in olcum} >= {0, 90, 180}


def test_kaydirilmamis_adrese_cevap_yok():
    s = satirlar(derle("pusula", {"(adres << 1) | oku": "adres | oku"}, "pusula_adres_hatali"), ALANLAR[:2])
    assert s == ["Pusula cevap vermiyor"]


def test_kalibrasyonlu_kart_dogru_yonu_verir():
    elf = derle("pusula", {"KAYMA_X     0.0f": "KAYMA_X     12.0f", "KAYMA_Y     0.0f": "KAYMA_Y     3.5f"}, "pusula_kalibre")
    s = satirlar(elf, [(0 + 12.0, -25 + 3.5)] * 3)
    assert int(s[-1].split()[2]) / 100 == pytest.approx(90, abs=0.3)


def test_kart_denemeleri_yonu_dogru_yazar():
    import kart
    yon = lambda ad: [float(s.split("yön ")[-1].rstrip("°")) for s in kart.dene(ad)[1:]]  # noqa: E731
    fark = lambda ad: [abs((o - g + 180) % 360 - 180) for o, g in zip(yon(ad), kart.YONLER)]  # noqa: E731
    assert len(fark("masada")) == 4 and max(fark("masada")) < 2
    assert max(fark("aracta")) > 25 and max(fark("kalibre")) < 2
