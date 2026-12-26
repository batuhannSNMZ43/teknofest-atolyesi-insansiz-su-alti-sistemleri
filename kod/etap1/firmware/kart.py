"""Emülatördeki STM32'yi pusulayla dener: kart dört ana yöne çevrilir, kartın yazdığı satırlar basılır.

Kullanım:  python kart.py ilk | masada | aracta | kalibre
"""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders03"), str(KOK.parents[1] / "sim")]
from deneme import KAYMA  # noqa: E402
from derle import derle  # noqa: E402
from manyetik import Manyetometre  # noqa: E402
from renode import calistir_pusula  # noqa: E402

ILK = {"(adres << 1) | oku": "adres | oku"}
KALIBRE = {"KAYMA_X     0.0f": "KAYMA_X     11.9f", "KAYMA_Y     0.0f": "KAYMA_Y     3.5f"}
SURUM = {"ilk": (ILK, "pusula_ilk", (0.0, 0.0)), "masada": (None, "pusula", (0.0, 0.0)),
         "aracta": (None, "pusula", KAYMA), "kalibre": (KALIBRE, "pusula_kalibre", KAYMA)}
YONLER = [0, 90, 180, 270]


def dene(ad):
    degis, cikti, kayma = SURUM[ad]
    sensor = Manyetometre(kayma, tohum=2)
    uart = calistir_pusula(derle("pusula", degis, cikti), [sensor.oku(y) for y in YONLER]).uart
    ilk, *olcum = [s for s in uart.replace("\r", "").split("\n") if s]
    return [ilk] + [f"kart {g:3}° yönünde:  " + "x {:6.1f}  y {:6.1f}  yön {:5.1f}°".format(*(int(v) / 100 for v in s.split()))
                    for g, s in zip(YONLER, olcum)]


if __name__ == "__main__":
    print("\n".join(dene(sys.argv[1])))
