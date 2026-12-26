"""Ders 7 denemeleri (simülasyon): araç tam güç ileri giderken üzerindeki bilgisayar (Jetson) donar.

Kullanım:  python baglanti.py bekcisiz | bekcili      Çıktı: build/ders07/sim_<ad>.jsonl
"""
import json, math, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import DIP, derinlik_tut, kutle_farki, yon_tut  # noqa: E402
from guvenlik import Bekci  # noqa: E402

CIKTI = KOK / "build" / "ders07"
DT, KOMUT_ARASI = 0.02, 5                  # fizik 50 Hz; Jetson her 5 adımda bir (saniyede 10) komut yollar
HAFIF = -1.0                               # araç, ittiği sudan 1 kg hafif: motor durursa yüzeye çıkar
DONMA = 5.0                                # saniye: Jetson bu anda donar
TEPE = dict(x=24.0, y=12.0, yukseklik=3.4, en=2.0, boy=6.0)      # sahne3d.tepeler ile aynı
ILERI = 1.0


def dip(x, y):
    return DIP - TEPE["yukseklik"] * math.exp(-((x - TEPE["x"]) / TEPE["en"]) ** 2 / 2 - ((y - TEPE["y"]) / TEPE["boy"]) ** 2 / 2)


def dene(ad, cikti=CIKTI, sure=24.0):
    p, d, bekci = kutle_farki(HAFIF), Durum(x=9.0, y=12.0, z=3.6), Bekci() if ad == "bekcili" else None
    satir, son_komut, komut, kesti, carpti, i = [], 0.0, 0.0, False, False, 0
    while d.t < sure and not carpti:
        donuk = d.t >= DONMA
        olay = "Araç bilgisayarı dondu" if donuk and not any("dondu" in s.get("olay", "") for s in satir) else None
        if not donuk and i % KOMUT_ARASI == 0:           # Jetson çalışıyorsa yeni komut gelir
            komut, son_komut = ILERI, d.t
            if bekci: bekci.komut_geldi(d.t)
        izin = bekci.izin(d.t) if bekci else True         # bekçi yoksa son komut geçerli kalır
        if not izin and not kesti:
            kesti, olay = True, "Bekçi motorları kesti"
        itki = {"ileri": komut, "donus": yon_tut(0.0, d), "dikey": derinlik_tut(3.6, d) - HAFIF * 9.81 / p.itici_max} if izin else {"ileri": 0.0, "donus": 0.0, "dikey": 0.0}
        taban = dip(d.x + 0.35, d.y)
        if taban - d.z < 0.22:
            carpti, olay = True, "Araç tepeye çarptı"
        if i % 2 == 0 or olay:
            satir.append({"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")},
                          "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(taban - d.z, 3), "yon_derece": round(d.yaw, 1)},
                          "itki": {k: round(v, 3) for k, v in itki.items()}, "isik": 1, "gorsel": {"led": {"jetson": not donuk, "alarm": donuk}},
                          "kk": {"derinlik_m": round(d.z, 3), "irtifa_m": round(taban - d.z, 3), "yon_derece": round(d.yaw, 1), "son_komut_s": round(d.t - son_komut, 2),
                                 "hiz_ms": round(math.hypot(d.vx, d.vy), 2), "motor": [round(itki["ileri"], 2)] * 4,
                                 "mod": "ÇARPTI" if carpti else "MOTORLAR KESİK" if not izin else "CEVAP YOK" if donuk else "GÖREVDE",
                                 "hatali": (["bag"] if donuk else []) + (["mod"] if donuk else [])},
                          **({"olay": olay} if olay else {})})
        d = adim(d, p, itki, DT)
        i += 1
    cikti = Path(cikti); cikti.mkdir(parents=True, exist_ok=True)
    (cikti / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satir), encoding="utf-8")
    kopma = next(s for s in satir if s["t"] >= DONMA)["durum"]["x"]
    son = satir[-1]
    return {"carpti": carpti, "sure": son["t"], "kopunca_yol": son["durum"]["x"] - kopma, "yuzeyde": son["durum"]["z"] < 0.05,
            "yuzey_t": next((s["t"] for s in satir if s["durum"]["z"] < 0.05), None)}


if __name__ == "__main__":
    for ad in sys.argv[1:] or ("bekcisiz", "bekcili"):
        s = dene(ad)
        yol = f"donduktan sonra {s['kopunca_yol']:.1f} m gitti"
        print(f"{ad}: {yol}, " + (f"{s['sure']:.1f}. saniyede tepeye çarptı" if s["carpti"] else f"durdu, {s['yuzey_t']:.1f}. saniyede yüzeyde"))
