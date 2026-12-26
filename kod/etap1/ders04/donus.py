"""Ders 4 denemeleri (simülasyon): araç bir yöne döner ve orada durmaya çalışır.

Kullanım:  python donus.py uzun | kisa | p_yavas | p | pd | pd_kablo | pid_hep | pid_kablo | takildi
Çıktı: build/ders04/sim_<ad>.jsonl (video), egri_<ad>.json (grafik), girdi_<ad>.json (STM32 testi)
"""
import json, sys
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import BAS, DIP, derinlik_tut, kutle_farki  # noqa: E402
from kerteriz import PID, aci_farki  # noqa: E402
from sensorler import Sensorler  # noqa: E402

CIKTI = KOK / "build" / "ders04"
DT = 0.02                                  # kontrol döngüsü: saniyede 50 kez
KABLO = -0.25                              # yana çeken kablo: dönüş gücünün dörtte biri, hep sola


class DuzCikarma(PID):
    """İlk sürüm: hatayı düz çıkarmayla bulur (videodaki ilk hata)."""
    def hesapla(self, hedef, yon, donus_hizi):
        return max(-1.0, min(1.0, self.kp * (hedef - yon) - self.kd * donus_hizi))


class HepBiriktir(PID):
    """İkinci sürüm: I terimi, hedefe uzakken de biriktirir (videodaki savrulma)."""
    def hesapla(self, hedef, yon, donus_hizi):
        hata = aci_farki(hedef, yon)
        self.toplam += hata * self.dt
        return max(-1.0, min(1.0, self.kp * hata + self.ki * self.toplam - self.kd * donus_hizi))


KP, KI, KD = 0.04, 0.02, 0.015
DENEME = {  # ad: (kontrolcü, başlangıç, hedef, kablo, süre)
    "uzun": (lambda: DuzCikarma(0.012, kd=0.004), 10, 350, 0.0, 14.0),
    "kisa": (lambda: PID(KP, kd=KD), 10, 350, 0.0, 8.0),
    "p_yavas": (lambda: PID(0.004), 0, 90, 0.0, 10.0),
    "p": (lambda: PID(KP), 0, 90, 0.0, 10.0),
    "pd": (lambda: PID(KP, kd=KD), 0, 90, 0.0, 10.0),
    "pd_kablo": (lambda: PID(KP, kd=KD), 0, 90, KABLO, 12.0),
    "pid_hep": (lambda: HepBiriktir(KP, KI, KD), 0, 90, KABLO, 12.0),
    "pid_kablo": (lambda: PID(KP, KI, KD), 0, 90, KABLO, 12.0),
    "takildi": (lambda: PID(KP, KI, KD), 80, 90, 0.0, 22.0),
}
TAKILI = (0.0, 8.0)                        # "takildi": bu saniyeler arasında araç bir ipe takılı, dönemiyor


def dene(ad, deneme=None, bas=None, tohum=4):
    kur, bas0, hedef, kablo, sure = DENEME[deneme or ad]
    d = Durum(x=BAS[0] + 6, y=BAS[1] + 6, z=3.0, yaw=float(bas0 if bas is None else bas))
    p, pid, s, r = kutle_farki(0.0), kur(), Sensorler(tohum, dip_derinligi=DIP), np.random.default_rng(tohum)
    yon, birikmis, satir, egri, girdi = d.yaw, d.yaw, [], [], []
    n = round(sure / DT)
    for i in range(n + 1):
        takili = (deneme or ad) == "takildi" and TAKILI[0] <= d.t < TAKILI[1]
        yon = (yon + 0.3 * aci_farki(d.yaw + r.normal(0, 0.5), yon)) % 360       # süzülmüş pusula
        hiz = d.yaw_hizi + r.normal(0, 0.2)                                       # jiroskop
        komut = pid.hesapla(hedef, yon, hiz)
        girdi.append({"hedef": hedef, "yon": yon, "hiz": hiz, "komut": komut})
        hata = aci_farki(hedef, yon)
        if i % 2 == 0:
            olay = f"Hedef {hedef}°, araç {bas0 if bas is None else bas}°" if i == 0 else None
            sensor = {**s.oku(d, 0), "yon_derece": round(yon, 1)}
            satir.append({"t": round(d.t, 2), "durum": {k: round(getattr(d, k), 3) for k in ("x", "y", "z", "pitch", "roll")}
                          | {"yaw": round(birikmis, 3)}, "sensor": sensor, "itki": {"donus": round(komut, 3)}, "isik": 1,
                          "kk": {"yon_derece": round(yon, 1), "derinlik_m": sensor["derinlik_m"], "hedef": float(hedef),
                                 "hata": round(hata, 1), "mod": "TAKILDI" if takili else "OTO KERTERİZ"},
                          **({"olay": olay} if olay else {})})
            egri.append([round(d.t, 2), round(birikmis, 2)])
        onceki = d.yaw
        d = adim(d, p, {"donus": 0.0 if takili else komut + kablo, "dikey": derinlik_tut(3.0, d)}, DT)
        if takili:
            d.yaw, d.yaw_hizi = onceki, 0.0
        birikmis += aci_farki(d.yaw, onceki)
    # ölçütler: hedefe göre gerçek açılar (kısa yoldan)
    son_hedef = egri[0][1] + aci_farki(hedef, egri[0][1]) if abs(egri[-1][1] - egri[0][1]) < 270 else hedef
    yonu = 1 if son_hedef >= egri[0][1] else -1
    asma = max(0.0, max(yonu * (a - son_hedef) for _, a in egri))
    disarida = [t for t, a in egri if abs(a - son_hedef) > 3]
    kalan = son_hedef - sum(a for _, a in egri[-50:]) / 50
    sonuc = {"asma": asma, "kalan": kalan, "oturma": max(disarida, default=0.0), "donulen": egri[-1][1] - egri[0][1]}
    ozet = f"Döndü: {sonuc['donulen']:.0f}°, hedefi aşma: {asma:.1f}°, kalan hata: {abs(kalan):.1f}°"
    satir[-1]["olay"] = ozet
    CIKTI.mkdir(parents=True, exist_ok=True)
    (CIKTI / f"sim_{ad}.jsonl").write_text("".join(json.dumps(v) + "\n" for v in satir), encoding="utf-8")
    (CIKTI / f"egri_{ad}.json").write_text(json.dumps(egri), encoding="utf-8")
    (CIKTI / f"girdi_{ad}.json").write_text(json.dumps(girdi), encoding="utf-8")
    return sonuc | {"ozet": ozet}


if __name__ == "__main__":
    for ad in sys.argv[1:] or DENEME:
        print(f"{ad}: {dene(ad)['ozet']}")
