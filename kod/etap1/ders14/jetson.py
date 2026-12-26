"""Jetson'da çalışan ana program: kamera + model + Kaptan + STM32.

    python jetson.py --port /dev/ttyTHS1 --kamera 0 --merkez 10 4 --yari 5
    python jetson.py --port COM5 --kamera 0 --dinle              (motor komutu yollamaz, yalnızca gelen veriyi yazar)

--merkez: aranacak bölgenin ortası, aracı suya bıraktığın yere göre metre (kuzey, doğu).
Kamera aşağı eğik bakmalı; açısını ders10/tespit.py içindeki KAMERA_ACISI ve KAMERA_EGIM satırlarına yaz.
"""
import argparse, math, sys, threading, time
from pathlib import Path

import yollar14
from yollar14 import KOK
sys.path[:0] = [str(KOK / "kod" / "etap1" / "ders02"), str(KOK / "kod" / "yolo")]
from telemetri import PAKET_BOYU, akistan_ayikla  # noqa: E402
from kaptan import Kaptan, Olcum  # noqa: E402

GPS_IYI, PUSULA_IYI, DERINLIK_IYI, SONAR_IYI, SU_VAR, GPS_YENI = 1, 2, 4, 8, 16, 32      # paketteki bayrak bitleri
DURUMLAR = ["BEKLİYOR", "SÜRÜYOR", "KOMUT GELMİYOR", "SU ALARMI"]
TAM_HIZ, HIZLANMA = 1.0, 0.45          # havuzda ölç: tam güçte hız (m/s) ve o hıza yaklaşma süresi (sn)


def satir(ileri, yan, donus, derinlik):
    """STM32'nin beklediği komut satırı: $K,60,0,-12,450*HH"""
    govde = f"K,{round(100 * ileri)},{round(100 * yan)},{round(100 * donus)},{round(100 * derinlik)}"
    t = 0
    for c in govde.encode(): t ^= c
    return f"${govde}*{t:02X}\r"


class Kopru:
    """STM32'den gelen paketi Kaptan'ın anladığı ölçüme, Kaptan'ın kararını STM32 satırına çevirir."""

    def __init__(self, kaptan):
        self.kaptan, self.hiz, self.ileri, self.son_ms, self.kutular, self.kare = kaptan, 0.0, 0.0, None, None, (640, 360)

    def goruntu(self, kutular, kare):
        """Kamera tarafı yeni kareyi işledikçe çağırır: [([x, y, en, boy], güven)]"""
        self.kutular, self.kare = kutular, kare

    def paket(self, p):
        dt = 0.0 if self.son_ms is None else (p["zaman_ms"] - self.son_ms) / 1000
        self.son_ms = p["zaman_ms"]
        self.hiz += (self.ileri * TAM_HIZ - self.hiz) * min(1.0, dt / HIZLANMA)      # hız ölçer yok: motor gücünden tahmin
        b = p["bayrak"]
        if b & SU_VAR or not b & PUSULA_IYI or not b & DERINLIK_IYI:
            self.ileri = 0.0
            return satir(0, 0, 0, 0)                                                  # güvenli taraf: motorları bırak, araç yüzer
        gps = (p["x"], p["y"], 12, 1.0) if b & GPS_YENI else None                     # uydu denetimini STM32 yaptı
        kutular, self.kutular = self.kutular if b & SONAR_IYI else None, None
        k = self.kaptan.adim(Olcum(t=p["zaman_ms"] / 1000, derinlik=p["derinlik"], irtifa=p["irtifa"], yon=p["yon"], hiz=self.hiz, gps=gps, kutular=kutular, kare=self.kare))
        self.ileri = k["ileri"]
        return satir(k["ileri"], 0, k["donus"], k["derinlik"])


def kamera_isi(kopru, kaynak, model, bitti):
    import cv2
    from tespit_et import Tespit
    t, v = Tespit(model), cv2.VideoCapture(int(kaynak) if str(kaynak).isdigit() else kaynak)
    while not bitti.is_set():
        var, kare = v.read()
        if not var: time.sleep(0.05); continue
        kopru.goruntu([(list(kutu), g) for _, g, kutu in t.bul(kare)], kare.shape[1::-1])


def main():
    a = argparse.ArgumentParser(description="Otonom görev (Jetson tarafı)")
    a.add_argument("--port", required=True); a.add_argument("--kamera", default="0"); a.add_argument("--model", default=KOK / "kod" / "yolo" / "modeller" / "obje.onnx")
    a.add_argument("--merkez", nargs=2, type=float, default=(10.0, 0.0), metavar=("KUZEY", "DOGU")); a.add_argument("--yari", type=float, default=5.0)
    a.add_argument("--dinle", action="store_true", help="motorlara komut yollama"); a = a.parse_args()
    import serial
    hat = serial.Serial(a.port, 115200, timeout=0.05); kopru, bitti = Kopru(Kaptan(tuple(a.merkez), a.yari)), threading.Event()
    if not a.dinle and input("Motorlar dönecek. Araç suda ve çevresi boş mu? (evet): ").strip().lower() != "evet": return
    if not a.dinle: threading.Thread(target=kamera_isi, args=(kopru, a.kamera, a.model, bitti), daemon=True).start()
    ham, yazilan, son_yazi = b"", 0, 0.0
    try:
        while kopru.kaptan.durum != "BİTTİ":
            ham += hat.read(256); paketler = akistan_ayikla(ham); ham = ham[-(PAKET_BOYU - 1):] if paketler else ham[-1024:]
            for p in paketler:
                if not a.dinle: hat.write(kopru.paket(p).encode())
            if paketler and time.time() - son_yazi > 1:
                p, son_yazi = paketler[-1], time.time()
                eksik = [ad for bit, ad in ((PUSULA_IYI, "pusula"), (DERINLIK_IYI, "derinlik"), (SONAR_IYI, "sonar"), (GPS_IYI, "gps")) if not p["bayrak"] & bit]
                print(f"{DURUMLAR[p['durum']]}  derinlik {p['derinlik']:.1f} m  irtifa {p['irtifa']:.1f} m  yön {p['yon']:.0f}  pil {p['pil_mv'] / 1000:.1f} V" + (f"  veri yok: {', '.join(eksik)}" if eksik else ""))
            for t, durum, olay in kopru.kaptan.olaylar[yazilan:]: print(f"[{t:.0f} sn] {durum}: {olay}")
            yazilan = len(kopru.kaptan.olaylar)
    except KeyboardInterrupt: print("durduruldu")
    finally:
        bitti.set()
        for _ in range(3): hat.write(satir(0, 0, 0, 0).encode())


if __name__ == "__main__":
    main()
