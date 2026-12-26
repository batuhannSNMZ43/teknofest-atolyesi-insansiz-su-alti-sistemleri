"""Görev bütçesi: rota ne kadar uzun, araç ne hızla gitmeli, batarya kaç dakika yeter."""
from math import dist


def rota_uzunlugu(noktalar):
    """Noktaları sırayla birleştiren yolun metre cinsinden uzunluğu."""
    return sum(dist(a, b) for a, b in zip(noktalar, noktalar[1:]))


def gereken_hiz(uzunluk_m, sure_sn, yuzey_sn_toplam):
    """Rotayı görev süresinde bitirmek için gereken ortalama hız (m/sn).
    Yüzeyde beklenen süre yüzmeye sayılmaz."""
    kalan = sure_sn - yuzey_sn_toplam
    if kalan <= 0:
        raise ValueError("Yüzmeye zaman kalmıyor.")
    return uzunluk_m / kalan


def batarya_dakika(wh, ortalama_w, guvenlik=0.8):
    """Bataryanın güvenli kullanım süresi (dakika). Bataryanın tamamı kullanılmaz: guvenlik payı kadarı."""
    return wh * guvenlik / ortalama_w * 60


if __name__ == "__main__":
    rota = [(6, 5), (12, 26), (31, 19), (7.5, 6.5)]   # başlangıç → Kare 1 → Kare 2 → varış
    uzunluk = rota_uzunlugu(rota)
    hiz = gereken_hiz(uzunluk, 600, 3 * 20)            # 10 dk görev, 3 yüzeye çıkış × 20 sn
    print(f"Rota uzunluğu : {uzunluk:.1f} m")
    print(f"Gereken hız   : {hiz:.3f} m/sn")
    print(f"Hedef hız     : {2 * hiz:.2f} m/sn (iki kat pay)")
    print(f"Batarya       : {batarya_dakika(100, 150):.0f} dakika (100 Wh, 150 W)")
