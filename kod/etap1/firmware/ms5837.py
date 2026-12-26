"""MS5837-30BA basınç algılayıcısının hesabı (arac/main.c içindekinin Python'daki karşılığı)."""
ORNEK = (4958179, 6815414, [0, 34982, 36352, 20328, 22354, 26646, 26146])      # D1, D2, C0..C6


def paskal(d1, d2, c):
    dt = d2 - c[5] * 256
    sicak = 2000 + int(dt * c[6] / 8388608)
    duyar, sifir = c[1] * 32768 + int(c[3] * dt / 256), c[2] * 65536 + int(c[4] * dt / 128)
    f = (sicak - 2000) ** 2
    if sicak < 2000: sifir, duyar = sifir - 3 * f // 2, duyar - 5 * f // 8
    else: sifir -= f // 16
    return (d1 * duyar // 2097152 - sifir) // 8192 * 10


def derinlik_hesapla(basinc, yuzey=101325, yogunluk=1025):
    return (basinc - yuzey) / (yogunluk * 9.81)
