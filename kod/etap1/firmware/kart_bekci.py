"""Bekçiyi emülatördeki STM32'de dener. Kullanım:  python kart_bekci.py sus | don | su"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from derle import derle  # noqa: E402
from renode import calistir_bekci  # noqa: E402

KOMUT = lambda bas, adet: [(round(bas + 0.1 * k, 2), "G60\r") for k in range(adet)]  # noqa: E731  saniyede 10 komut
DENEME = {
    "sus": (KOMUT(0.2, 10), 2.0),                              # 1,1. saniyeden sonra Jetson susar
    "don": (KOMUT(0.2, 9) + [(1.05, "X")] + KOMUT(1.1, 5), 1.6),   # 1,05. saniyede kartın programı kilitlenir
    "su": (KOMUT(0.2, 9) + [(1.05, "su")] + KOMUT(1.1, 5), 1.6),   # 1,05. saniyede su sensörünün uçları birleşir
}
AD = {"acildi": "kart açıldı", "surus": "itici çalışıyor", "dur": "itici durdu", "su": "su sensörü uyardı"}


def dene(ad):
    """[(kart açılalı geçen ms, olay, darbe µs), ...]"""
    satirlar = calistir_bekci(derle("bekci"), *DENEME[ad]).uart.split("\r\n")
    return [(int(a), b, int(c)) for a, b, c in (s.split() for s in satirlar if s.strip())]


if __name__ == "__main__":
    for ms, olay, darbe in dene(sys.argv[1]):
        print(f"{ms:5} ms  {AD[olay]:18} darbe {darbe}")
