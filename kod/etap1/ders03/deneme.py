"""Ders 3 denemeleri (simülasyon): pusulaya güvenen araç Kare 1'e gider; aracın kendi alanı pusulayı saptırır.

Kullanım:  python deneme.py [once | tur | sonra]      Çıktı: build/ders03/sim_<ad>.jsonl
"""
import json, math, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import BAS, DIP, DT, KARELER, derinlik_tut, hiz_tut, kutle_farki, sinirla  # noqa: E402
from manyetik import YATAY_ALAN, Manyetometre  # noqa: E402
from pusula import kayma_bul, yon_hesapla  # noqa: E402
from sensorler import Sensorler  # noqa: E402

CIKTI = KOK / "build" / "ders03"
KAYMA = (12.0, 3.5)                       # motorların, bataryanın ve kabloların sensördeki alanı (µT)
KARE1 = KARELER["Kare 1"]
HEDEF_YON = round(math.degrees(math.atan2(KARE1[1] - BAS[1], KARE1[0] - BAS[0])))   # 74°


def fark(a, b):
    return (a - b + 180) % 360 - 180


def sapma(gercek, kayma):
    """Gürültüsüz sensörle, pusulanın gerçek yönden farkı (derece)."""
    return fark(yon_hesapla(*Manyetometre(kayma, gurultu=0).oku(gercek)), gercek)


def gercek_yon(ekran, kayma):
    """Ekranda bu yön yazarken araç gerçekte nereye bakıyor?"""
    return min((y / 10 for y in range(3600)), key=lambda g: abs(fark(yon_hesapla(*Manyetometre(kayma, gurultu=0).oku(g)), ekran)))


class Kayit:
    def __init__(self, ad, tohum=3):
        self.ad, self.s, self.satir, self.i = ad, Sensorler(tohum, dip_derinligi=DIP), [], 0

    def yaz(self, d, itki, yon, mod, hedef=None, olay=None, **ek):
        if self.i % 2 == 0 or olay:
            sensor = {**self.s.oku(d, 0), "yon_derece": round(yon, 1)}
            kk = {"yon_derece": round(yon, 1), "derinlik_m": sensor["derinlik_m"], "mod": mod, "hedef": hedef,
                  "hatali": ["gercek"] if abs(fark(yon, d.yaw)) > 10 else []}
            self.satir.append({"t": round(d.t, 2), "durum": {k: round(getattr(d, k), 3) for k in ("x", "y", "z", "yaw", "pitch", "roll")},
                               "sensor": sensor, "itki": {k: round(v, 3) for k, v in itki.items()}, "isik": 1, "kk": kk, **ek,
                               **({"olay": olay} if olay else {})})
        if olay:
            print(f"[{d.t:6.2f} sn] {olay}")
        self.i += 1

    def bitir(self):
        CIKTI.mkdir(parents=True, exist_ok=True)
        (CIKTI / f"sim_{self.ad}.jsonl").write_text("".join(json.dumps(s) + "\n" for s in self.satir), encoding="utf-8")


def seyir(ad, kalibrasyon, hiz=0.5):
    """Pusulada 74° tutarak Kare 1'e kadar olan 21,8 metreyi gider. kalibrasyon None: ham pusula."""
    p, mag, k = kutle_farki(0.0), Manyetometre(KAYMA, tohum=5), Kayit(ad)
    cikar = kalibrasyon or (0.0, 0.0)
    d = Durum(x=BAS[0], y=BAS[1], z=3.0, yaw=gercek_yon(HEDEF_YON, (KAYMA[0] - cikar[0], KAYMA[1] - cikar[1])))
    yol, yon, en_yakin, hatalar, uzunluk = 0.0, float(HEDEF_YON), 1e9, [], math.dist(BAS, KARE1)
    k.yaz(d, {}, yon, "SEYİR", HEDEF_YON, f"Kare 1: {uzunluk:.1f} m, yön {HEDEF_YON}°")
    while yol < uzunluk:
        if k.i % 2 == 0:                  # sensör saniyede 25 kez okunur, hafifçe süzülür
            yon = (yon + 0.3 * fark(yon_hesapla(*mag.oku(d.yaw), cikar), yon)) % 360
        itki = {"ileri": hiz_tut(hiz, d), "donus": sinirla(fark(HEDEF_YON, yon) / 45), "dikey": derinlik_tut(3.0, d)}
        yeni = adim(d, p, itki)
        yol += math.dist((yeni.x, yeni.y), (d.x, d.y))
        d = yeni
        en_yakin = min(en_yakin, math.dist((d.x, d.y), KARE1))
        hatalar.append(abs(fark(HEDEF_YON, yon)))
        k.yaz(d, itki, yon, "SEYİR", HEDEF_YON)
    uzak = math.dist((d.x, d.y), KARE1)
    k.yaz(d, {}, yon, "DURDU", HEDEF_YON, f"Yol bitti. Kare 1'e uzaklık: {uzak:.1f} m")
    k.bitir()
    return {"en_yakin": en_yakin, "ekran_hatasi": sum(hatalar) / len(hatalar), "uzak": uzak, "gercek": d.yaw}


def kalibre_et(ad="tur"):
    """Araç yerinde bir tam tur döner, ham x ve y değerlerini biriktirir."""
    p, mag, k = kutle_farki(0.0), Manyetometre(KAYMA, tohum=7), Kayit(ad)
    d, olcum, donus = Durum(x=BAS[0], y=BAS[1], z=3.0, yaw=0.0), [], 0.0
    k.yaz(d, {}, yon_hesapla(*mag.oku(0)), "KALİBRASYON", olay="Kalibrasyon: yerinde tam tur")
    while donus < 372:
        itki = {"donus": 0.2, "dikey": derinlik_tut(3.0, d)}
        onceki, d = d.yaw, adim(d, p, itki)
        donus += fark(d.yaw, onceki)
        x, y = mag.oku(d.yaw)
        if k.i % 8 == 0:
            olcum.append((x, y))
        k.yaz(d, itki, yon_hesapla(x, y), "KALİBRASYON")
    kayma = tuple(round(v, 2) for v in kayma_bul(olcum))
    k.yaz(d, {}, yon_hesapla(x, y), "BİTTİ", olay=f"{len(olcum)} ölçüm, kayma x = {kayma[0]:.1f}, y = {kayma[1]:.1f} µT")
    k.bitir()
    (CIKTI / "olcum.json").write_text(json.dumps({"kayma": kayma, "olcum": olcum}), encoding="utf-8")
    return kayma, olcum


if __name__ == "__main__":
    ad = sys.argv[1] if len(sys.argv) > 1 else "once"
    if ad == "once":
        seyir("once", None)
    elif ad == "tur":
        kalibre_et()
    elif ad == "sonra":
        seyir("sonra", json.loads((CIKTI / "olcum.json").read_text(encoding="utf-8"))["kayma"])
