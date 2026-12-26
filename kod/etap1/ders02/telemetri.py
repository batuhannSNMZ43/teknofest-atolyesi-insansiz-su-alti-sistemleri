import struct

BASLIK = b"\xaa\x55"
DUZEN = "<2sHIffHHHHBB"
GOVDE = struct.calcsize(DUZEN)
PAKET_BOYU = GOVDE + 2  # + CRC-16


def crc16(veri):
    crc = 0xFFFF
    for bayt in veri:
        crc ^= bayt << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def paketle(t):
    govde = struct.pack(
        DUZEN, BASLIK, t["sira"], t["zaman_ms"],
        t["x"], t["y"],
        round(t["irtifa"] * 100),
        round(t["derinlik"] * 100),
        round(t["yon"] * 100),
        t["pil_mv"], t["durum"], t["bayrak"],
    )
    return govde + struct.pack("<H", crc16(govde))


def coz(paket):
    if len(paket) != PAKET_BOYU:
        return None
    if paket[:2] != BASLIK:
        return None
    govde = paket[:-2]
    (crc,) = struct.unpack("<H", paket[-2:])
    if crc16(govde) != crc:
        return None
    a = struct.unpack(DUZEN, govde)
    return {
        "sira": a[1], "zaman_ms": a[2],
        "x": a[3], "y": a[4],
        "irtifa": a[5] / 100,
        "derinlik": a[6] / 100,
        "yon": a[7] / 100,
        "pil_mv": a[8],
        "durum": a[9], "bayrak": a[10],
    }


def akistan_ayikla(akis):
    paketler, i = [], 0
    while True:
        i = akis.find(BASLIK, i)
        if i < 0 or i + PAKET_BOYU > len(akis):
            return paketler
        t = coz(akis[i:i + PAKET_BOYU])
        if t:
            paketler.append(t)
            i += PAKET_BOYU
        else:
            i += 1


if __name__ == "__main__":
    import json
    ornek = {
        "sira": 1, "zaman_ms": 42500,
        "x": 12.5, "y": 25.75,
        "irtifa": 2.4, "derinlik": 3.1,
        "yon": 37.5, "pil_mv": 15800,
        "durum": 2, "bayrak": 1,
    }
    p = paketle(ornek)
    print("Paket:", len(p), "bayt")
    print("JSON:", len(json.dumps(ornek)), "bayt")
    print(p.hex(" "))
    print("Çözüldü:", coz(p) == ornek)
    bozuk = bytearray(p)
    bozuk[10] ^= 0x01  # x alanında tek bit
    print("Bir bit bozuk:", coz(bytes(bozuk)))
