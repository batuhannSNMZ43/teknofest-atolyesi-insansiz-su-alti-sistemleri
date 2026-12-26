"""Ders 7'nin öbür denemeleri (simülasyon): titreyen komut hattı, tüpe giren su, yük altında çöken pil gerilimi.

Kullanım:  python tehlike.py [ad ...]      Çıktı: build/ders07/sim_<ad>.jsonl
"""
import json, math, random, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01"), str(KOK / "kod" / "etap1" / "ders06")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import DIP, derinlik_tut, kutle_farki, yon_tut  # noqa: E402
from guvenlik import Bekci, Pil, karar  # noqa: E402

CIKTI = KOK / "build" / "ders07"
DT, HAFIF = 0.02, -1.0
SUZMA = 0.1                                # model: tüpe saniyede 0,1 litre su girer
PIL_BOS, DIRENC, AMPER, KALKIS = 14.4, 0.08, 12.0, 1.4   # model: dört hücreli pil, iç direnç + kablo (ohm), giderken akım, dururken fazlası
KART_SU = 1.6                              # model: su bu kadar olunca kartlara ulaşır, sistem kapanır
TUP = 4.0                                  # litre: tüpte kartlardan ve kablolardan kalan boşluk (yalnızca su çizimi için)


def komut_anlari(sure, tohum=4):
    """Jetson saniyede 10 komut yollamak ister; Linux başka işlerle uğraşınca bazıları gecikir (en çok 0,3 sn)."""
    r, t, out = random.Random(tohum), 0.0, []
    while t < sure:
        out.append(t)
        t += 0.1 if r.random() < 0.72 else r.uniform(0.16, 0.30)
    return out


def dene(ad, cikti=CIKTI):
    p, d = kutle_farki(HAFIF), Durum(x=9.0, y=12.0, z=3.6)
    sure = {"kisa": 10.0, "uygun": 10.0, "kacak_yok": 40.0, "kacak": 24.0, "pil_ani": 14.0, "pil_sabir": 14.0}[ad]
    bekci = Bekci(sinir=0.12 if ad == "kisa" else 0.5)
    pil = Pil(sabir=0.0 if ad == "pil_ani" else 3.0)
    anlar = komut_anlari(sure) if ad in ("kisa", "uygun") else [k * 0.1 for k in range(int(sure * 10) + 1)]
    satir, kesinti, izinli, su, yuzeye, guc, volt, i, notlar = [], 0, True, 0.0, None, 0.0, PIL_BOS, 0, {}
    while d.t < sure:
        while anlar and anlar[0] <= d.t + 1e-9:
            bekci.komut_geldi(anlar.pop(0))
        izin, olay = bekci.izin(d.t), None
        if izinli and not izin: kesinti += 1
        izinli = izin
        if ad.startswith("kacak") and d.t >= 4.0:
            su += SUZMA * DT
            p.kutle = 18.0 + su                                            # her litre su, araca bir kilo ekler
        sensor = ad == "kacak" and su >= 0.02                              # iki ucu birleştirecek kadar su
        istek = 0.3 if ad.startswith("pil") and d.t < 4.0 else 1.0 if not ad.startswith("kacak") else 0.5
        hiz = math.hypot(d.vx, d.vy)
        volt = PIL_BOS - DIRENC * AMPER * abs(guc) * (1 + KALKIS * max(0.0, 1 - hiz))      # duran pervane daha çok akım çeker
        if su >= KART_SU:
            izin = False
            if "kart" not in notlar: notlar["kart"], olay = round(d.t, 1), "Su kartlara ulaştı"
        k = karar(sensor, pil.zayif(volt, d.t) if ad.startswith("pil") else False, izin)
        if k in ("YÜZEYE ÇIK", "GÖREVİ BİTİR") and yuzeye is None:
            yuzeye = d.t; notlar["karar"] = (round(d.t, 2), k); olay = "Tüpte su var: yüzeye çık" if sensor else "Pil zayıf: görevi bitir"
        hedef = 0.0 if k == "MOTORLARI KES" or yuzeye is not None else istek
        guc += (hedef - guc) * min(1.0, DT / 0.10)                         # motorlar anında değil, 0,1 saniyede hızlanır
        dikey = (-1.0 if yuzeye is not None and d.z > 0.05 else 0.0) if yuzeye is not None or not izin else derinlik_tut(3.6, d) - HAFIF * 9.81 / p.itici_max
        itki = {"ileri": guc, "donus": yon_tut(0.0, d) if izin else 0.0, "dikey": dikey}
        if ad == "kacak_yok" and "agir" not in notlar and su > 1.0:
            notlar["agir"] = round(d.t - 4.0, 1); olay = "Araç artık sudan ağır"
        if ad.startswith("kacak") and "yuzey" not in notlar and d.z < 0.05 and d.t > 1: notlar["yuzey"] = round(d.t, 1)
        if ad == "kacak_yok" and "dip" not in notlar and d.z > DIP - 0.26: notlar["dip"] = round(d.t, 1); olay = "Araç dibe oturdu"
        if i % 2 == 0 or olay:
            alarm = yuzeye is not None or not izin
            satir.append({"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")},
                          "itki": {a: round(v, 3) for a, v in itki.items()}, "isik": 1,
                          "gorsel": {"led": {"jetson": su < KART_SU, "alarm": alarm and su < KART_SU}, "su": round(min(0.95, su / TUP), 3)},
                          "kk": {"derinlik_m": round(d.z, 2), "hiz_ms": round(math.hypot(d.vx, d.vy), 2), "su_l": round(su, 2), "pil_v": round(volt, 1),
                                 "kesinti": kesinti, "yol_m": round(d.x - 9.0, 1), "son_komut_s": round(d.t - bekci.son, 2), "motor": [round(guc, 2)] * 4, "mod": k if yuzeye is None else notlar["karar"][1],
                                 "hatali": (["mod"] if alarm else []) + (["su"] if su > 0.02 else []) + (["pil"] if volt < pil.esik else [])},
                          **({"olay": olay} if olay else {})})
        d = adim(d, p, itki, DT)
        i += 1
    cikti = Path(cikti); cikti.mkdir(parents=True, exist_ok=True)
    (cikti / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satir), encoding="utf-8")
    return {"kesinti": kesinti, "yol": d.x - 9.0, "su": su, "volt_en_az": min(s["kk"]["pil_v"] for s in satir), "z": d.z, **notlar}


YAZI = {
    "kisa": lambda s: f"10 saniyede {s['kesinti']} kez kesildi, {s['yol']:.1f} m gitti",
    "uygun": lambda s: f"10 saniyede {s['kesinti']} kez kesildi, {s['yol']:.1f} m gitti",
    "kacak_yok": lambda s: f"su girdikten {s['agir']:.0f} saniye sonra sudan ağır, {s['dip'] - 4:.0f} saniye sonra dipte",
    "kacak": lambda s: f"su girdikten {s['yuzey'] - 4.0:.0f} saniye sonra yüzeyde",
    "pil_ani": lambda s: f"gerilim {s['volt_en_az']:.1f} V'a indi, görev bitirildi" if "karar" in s else f"gerilim {s['volt_en_az']:.1f} V'a indi, görev sürüyor",
    "pil_sabir": lambda s: f"gerilim {s['volt_en_az']:.1f} V'a indi, " + ("görev bitirildi" if "karar" in s else "görev sürüyor"),
}

if __name__ == "__main__":
    for ad in sys.argv[1:] or YAZI:
        print(f"{ad}: {YAZI[ad](dene(ad))}")
