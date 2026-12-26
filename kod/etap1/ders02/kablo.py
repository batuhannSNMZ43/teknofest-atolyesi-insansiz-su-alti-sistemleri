"""Kablo modeli (simülasyon): hangi pin hangi pine bağlı, ve hattaki parazit baytları nasıl bozar.
Ayrıca Jetson'daki ilk, CRC'ye bakmayan çözücü: videoda bu hatayı bulup düzeltiyoruz."""
import random
import struct

from telemetri import BASLIK, DUZEN, PAKET_BOYU


def ulasir(devre, kaynak, hedef, degistir=None):
    """kaynak pinden çıkan sinyal, bir kabloyla hedef pine ulaşıyor mu? degistir: {kablo_id: {"a"/"b": yeni uç}}"""
    for c in devre["kablolar"]:
        c = {**c, **(degistir or {}).get(c["id"], {})}
        if {c["a"], c["b"]} == {kaynak, hedef}:
            return True
    return False


def parazit(veri, olasilik, tohum):
    """Her bayt, olasilik kadar ihtimalle tek bir bitini kaybeder (motor gürültüsü, uzun kablo). Tohumlu."""
    r = random.Random(tohum)
    out, yer = bytearray(veri), []
    for i in range(len(out)):
        if r.random() < olasilik:
            bit = r.randrange(8)
            out[i] ^= 1 << bit
            yer.append((i, bit))
    return bytes(out), yer


def coz_crcsiz(paket):
    """İlk sürüm: başlığa ve boya bakıyor, CRC'ye bakmıyor."""
    if len(paket) != PAKET_BOYU or paket[:2] != BASLIK:
        return None
    a = struct.unpack(DUZEN, paket[:-2])
    return {"sira": a[1], "zaman_ms": a[2], "x": a[3], "y": a[4], "irtifa": a[5] / 100,
            "derinlik": a[6] / 100, "yon": a[7] / 100, "pil_mv": a[8], "durum": a[9], "bayrak": a[10]}


def cozumle_crcsiz(akis):
    paketler, i = [], 0
    while True:
        i = akis.find(BASLIK, i)
        if i < 0 or i + PAKET_BOYU > len(akis):
            return paketler
        t = coz_crcsiz(akis[i:i + PAKET_BOYU])
        if t:
            paketler.append(t)
            i += PAKET_BOYU
        else:
            i += 1
