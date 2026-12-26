import binascii

from telemetri import (PAKET_BOYU, akistan_ayikla,
                       coz, crc16, paketle)

ORNEK = {
    "sira": 7, "zaman_ms": 61250,
    "x": -3.25, "y": 18.0,
    "irtifa": 1.95, "derinlik": 4.2,
    "yon": 359.99, "pil_mv": 16120,
    "durum": 3, "bayrak": 5,
}


def test_paket_28_bayt():
    assert len(paketle(ORNEK)) == PAKET_BOYU == 28


def test_gidip_donuyor():
    assert coz(paketle(ORNEK)) == ORNEK


def test_crc_hazir_kutuphaneyle_ayni():
    veri = b"123456789"
    hazir = binascii.crc_hqx(veri, 0xFFFF)
    assert crc16(veri) == hazir == 0x29B1


def test_tek_bit_bozulursa_yakalanir():
    p = bytearray(paketle(ORNEK))
    for i in range(2, PAKET_BOYU):
        for bit in range(8):
            p[i] ^= 1 << bit
            assert coz(bytes(p)) is None
            p[i] ^= 1 << bit


def test_akistan_bozugu_atlar():
    iyi1 = paketle({**ORNEK, "sira": 1})
    bozuk = bytearray(paketle({**ORNEK, "sira": 2}))
    bozuk[12] ^= 0x40
    iyi3 = paketle({**ORNEK, "sira": 3})
    akis = b"\x00\x13" + iyi1 + bytes(bozuk) + iyi3
    bulunan = akistan_ayikla(akis)
    assert [t["sira"] for t in bulunan] == [1, 3]
