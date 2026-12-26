"""Ders 1 · İlk dalış: aracı simülasyonda suya bırakır, kaydı ve terminal çıktısını yazar.

Kullanım:  python ilk_dalis.py            (bütün senaryolar)
           python ilk_dalis.py batar      (tek senaryo)
Çıktı:     build/ders01/sim_<ad>.jsonl  ve  sim_<ad>.txt
"""
import json, math, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KOK / "kod" / "sim"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arac import AracParam, Durum, adim  # noqa: E402
from sensorler import Sensorler  # noqa: E402
from butce import gereken_hiz, rota_uzunlugu  # noqa: E402

CIKTI = KOK / "build" / "ders01"
DT, KAYIT_ADIM = 0.02, 2           # 50 Hz fizik, 25 Hz kayıt
DIP = 6.0                           # havuz derinliği (m)
BAS = (6.0, 5.0)
KARELER = {"Kare 1": (12.0, 26.0), "Kare 2": (31.0, 19.0)}
OBJE = (31.4, 19.3)
ROTA = [BAS, KARELER["Kare 1"], KARELER["Kare 2"], (7.5, 6.5)]


def kutle_farki(kg):
    """Aracın kaldırma kuvvetine göre kaç kg ağır (+) ya da hafif (−) olduğunu ayarlar."""
    p = AracParam(dip=DIP)
    p.hacim = (p.kutle - kg) / p.su_yogunlugu
    return p


def sinirla(x, a=-1.0, b=1.0):
    return max(a, min(b, x))


def derinlik_tut(hedef, d):
    return sinirla(0.8 * (hedef - d.z) - 0.6 * d.vz)


def yon_tut(hedef_derece, d):
    hata = (hedef_derece - d.yaw + 180) % 360 - 180
    return sinirla(hata / 45)


def hiz_tut(hedef, d):
    on = d.vx * math.cos(math.radians(d.yaw)) + d.vy * math.sin(math.radians(d.yaw))
    return sinirla(hedef + 1.0 * (hedef - on))


class Kayit:
    def __init__(self, ad, tohum):
        self.ad, self.s, self.satirlar, self.terminal, self.i = ad, Sensorler(tohum, dip_derinligi=DIP), [], [], 0

    def yaz(self, d, itki, isik, mod="", olay=None):
        if olay:
            self.terminal.append(f"[{d.t:6.2f} sn] {olay}")
        if self.i % KAYIT_ADIM == 0 or olay:
            self.satirlar.append({"t": round(d.t, 2),
                                  "durum": {k: round(getattr(d, k), 3) for k in ("x", "y", "z", "yaw", "pitch", "roll")},
                                  "sensor": self.s.oku(d, 3.0 * abs(itki.get("ileri", 0))),
                                  "itki": {k: round(v, 3) for k, v in itki.items()}, "isik": int(isik), "mod": mod,
                                  **({"olay": olay} if olay else {})})
        self.i += 1

    def bitir(self):
        CIKTI.mkdir(parents=True, exist_ok=True)
        (CIKTI / f"sim_{self.ad}.jsonl").write_text("".join(json.dumps(s) + "\n" for s in self.satirlar), encoding="utf-8")
        (CIKTI / f"sim_{self.ad}.txt").write_text("\n".join(self.terminal) + "\n", encoding="utf-8")
        for satir in self.terminal:
            print(satir)


def serbest(ad, kg, sure, z0=0.1, isik=True, tohum=1):
    """Kodu olmayan araç: suya bırakılır, hiçbir itici çalışmaz."""
    p, d, k = kutle_farki(kg), Durum(x=BAS[0] + 2, y=BAS[1] + 1, z=z0, yaw=60), Kayit(ad, tohum)
    k.yaz(d, {}, isik, "SERBEST", f"Araç suya bırakıldı ({'+' if kg > 0 else ''}{kg:.1f} kg)")
    dipte = yuzeyde = False
    while d.t < sure:
        d = adim(d, p, {})
        olay = None
        if not dipte and d.z >= DIP - 1e-6:
            dipte, olay = True, "Araç dibe oturdu"
        if not yuzeyde and d.z <= 0.0 and d.t > 0.5:
            yuzeyde, olay = True, "Araç yüzeye çıktı, dalamıyor"
        k.yaz(d, {}, isik, "DİPTE" if dipte else "YÜZEYDE" if yuzeyde else "SERBEST", olay)
    k.bitir()


def dalis(ad, isik_acik_t, sure=22.0, tohum=2, z0=0.3, hedef_z=4.3):
    """Nötr araç 4,3 m'ye dalar, objeye doğru yavaşça ilerler. isik_acik_t: ışığın açıldığı sn (None: hiç)."""
    p = kutle_farki(0.0)
    hedef_yaw = math.degrees(math.atan2(OBJE[1] - 15.8, OBJE[0] - 25.0))
    d, k = Durum(x=25.0, y=15.8, z=z0, yaw=hedef_yaw), Kayit(ad, tohum)
    isik = False
    k.yaz(d, {}, isik, "DALIŞ", f"Dalış başladı: hedef derinlik {hedef_z:.1f} m")
    while d.t < sure:
        uzak = math.dist((d.x, d.y), OBJE)
        itki = {"dikey": derinlik_tut(hedef_z, d), "ileri": hiz_tut(0.25, d) if uzak > 2.2 and d.z > 3.5 else 0.0,
                "donus": yon_tut(hedef_yaw, d)}
        d = adim(d, p, itki)
        olay = None
        if isik_acik_t is not None and not isik and d.t >= isik_acik_t:
            isik, olay = True, "Işık açıldı"
        k.yaz(d, itki, isik, "İLERİ" if itki["ileri"] else "DERİNLİK TUT", olay)
    k.bitir()


YUZEY_TAHMIN_SN = 20   # her yüzeye çıkış, yeniden dalışla birlikte (temkinli tahmin)


def rota(ad="rota", tohum=3, hedef_z=3.0):
    """Görev bütçesinden çıkan hızla rotayı dolaşır; karelerde ve varışta yüzeye çıkar."""
    uz = rota_uzunlugu(ROTA)
    hiz = 2 * gereken_hiz(uz, 600, 3 * YUZEY_TAHMIN_SN)   # güvenlik payı: gerekenin iki katı
    p, d, k = kutle_farki(0.0), Durum(x=BAS[0], y=BAS[1], z=0.2, yaw=70), Kayit(ad, tohum)
    k.yaz(d, {}, True, "DALIŞ", f"Rota {uz:.1f} m, hedef hız {hiz:.2f} m/sn")
    adlar = ["Kare 1", "Kare 2", "Varış"]

    def surdur(kosul, hedef_xy, derinlik, mod, ilerle=True):
        nonlocal d
        while not kosul():
            hy_ = math.degrees(math.atan2(hedef_xy[1] - d.y, hedef_xy[0] - d.x))
            itki = {"dikey": derinlik_tut(derinlik, d), "donus": yon_tut(hy_, d) if ilerle else 0.0,
                    "ileri": hiz_tut(hiz, d) if ilerle and d.z > hedef_z - 0.5
                    and abs((hy_ - d.yaw + 180) % 360 - 180) < 30 else 0.0}
            d = adim(d, p, itki)
            k.yaz(d, itki, True, mod)
            if d.t > 900:
                raise RuntimeError("Rota bitmedi")
        return itki

    for hedef, ad_ in zip(ROTA[1:], adlar):
        surdur(lambda: math.dist((d.x, d.y), hedef) <= 0.8, hedef, hedef_z, f"ROTA → {ad_}")
        k.yaz(d, {}, True, f"ROTA → {ad_}", f"{ad_} noktasına varıldı ({d.t // 60:.0f} dk {d.t % 60:02.0f} sn)")
        surdur(lambda: d.z < 0.05, hedef, -0.5, "YÜZEYE ÇIKIŞ", ilerle=False)
        k.yaz(d, {}, True, "YÜZEYDE", f"{ad_}: yüzeye çıkıldı")
        bekle = d.t + 3.0
        surdur(lambda: d.t >= bekle, hedef, -0.5, "YÜZEYDE", ilerle=False)
    k.bitir()


SENARYO = {
    "batar": lambda: serbest("batar", +1.5, 20.0),
    "yuzer": lambda: serbest("yuzer", -0.8, 12.0, z0=1.2),
    "karanlik": lambda: dalis("karanlik", None),
    "aydinlik": lambda: dalis("aydinlik", 2.0),
    "giris": lambda: dalis("giris", 3.0, sure=16.0, z0=3.6),
    "rota": rota,
}

if __name__ == "__main__":
    for ad in sys.argv[1:] or SENARYO:
        print(f"--- {ad}")
        SENARYO[ad]()
