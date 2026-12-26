"""GPS okuyucuyu emülatördeki STM32'de dener. Kullanım:  python kart_gps.py"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from derle import derle  # noqa: E402
from renode import calistir_bekci  # noqa: E402

BAS = (40.985200, 29.036100)            # temsilî başlangıç noktası


def gga(enlem, boylam, uydu, hdop, boz=False):
    """Alıcının yolladığı GGA satırı (NMEA 0183), sağlama toplamıyla."""
    dk = lambda v, n: f"{int(v):0{n}d}{(v - int(v)) * 60:09.6f}"  # noqa: E731
    s = f"GPGGA,120000.00,{dk(enlem, 2)},N,{dk(boylam, 3)},E,1,{uydu:02d},{hdop:.1f},0.0,M,0.0,M,,"
    t = 0
    for c in s: t ^= ord(c)
    if boz: s = s.replace("N", "S", 1)
    return f"${s}*{t:02X}\r"


SATIRLAR = [gga(*BAS, 9, 1.0),                                       # başlangıçta, yüzeyde
            gga(BAS[0] + 0.000200, BAS[1] + 0.000300, 4, 6.4),       # yeni çıktı: az uydu
            gga(BAS[0] + 0.000054, BAS[1] + 0.000250, 9, 1.1, boz=True),
            gga(BAS[0] + 0.000054, BAS[1] + 0.000250, 9, 1.1)]


def dene(satirlar=SATIRLAR):
    olay = [(round(0.1 + 0.1 * i, 2), s) for i, s in enumerate(satirlar)]
    return [s for s in calistir_bekci(derle("gps"), olay, 0.5 + 0.1 * len(satirlar)).uart.split("\r\n") if s.strip()]


def yaz(s):
    a = s.split()
    if a[0] == "bozuk": return "satır yolda bozulmuş: atıldı"
    u = f"{float(a[1]):.0f} uydu, hdop {a[2]}: "
    return u + ("bekle" if a[0] == "bekle" else f"kuzey {a[3]} m, doğu {a[4]} m")


if __name__ == "__main__":
    for s in dene():
        print(yaz(s))
