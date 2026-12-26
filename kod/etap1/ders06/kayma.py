"""Ders 6 denemeleri (simülasyon): dört açılı yatay iticiyle yana kayma.

Kullanım:  python kayma.py ters | saga | kirp | olcekle | uc_itici      Çıktı: build/ders06/sim_<ad>.jsonl
"""
import json, math, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import DIP, derinlik_tut, kutle_farki  # noqa: E402
from itici import YATAY, dagit, kirp, olcekle  # noqa: E402

CIKTI = KOK / "build" / "ders06"
DT = 0.02
BAS = (14.0, 12.0)
OBJE = (14.0, 15.0)                              # aracın tam 3 m sağında (burun +x)


def etki(motor, ters=()):
    """Motorların gerçekte yaptığı itişten aracın üzerindeki net etki: (ileri, yan, dönüş). ters: yanlış bağlı iticiler."""
    m = [-v if i in ters else v for i, v in enumerate(motor)]
    return tuple(sum(k[e] * v for k, v in zip(YATAY.values(), m)) / 4 for e in range(3))


def git(ad, komut, sure, sinir=kirp, ters=(), motorlar=None, hedef=None, dur=None, ozet=None):
    """komut: (ileri, yan, dönüş). motorlar verilirse doğrudan uygulanır. hedef: en yakın geçiş uzaklığı ölçülür."""
    p, d = kutle_farki(0.0), Durum(x=BAS[0], y=BAS[1], z=3.6, yaw=0.0)
    satir, en_yakin, donus, i = [], 1e9, 0.0, 0
    while d.t < sure:
        motor = sinir(list(motorlar) if motorlar else dagit(*komut))
        if dur and d.t >= dur:
            motor = [0.0] * 4
        ileri, yan, don = etki(motor, ters)
        if i % 2 == 0:
            satir.append({"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "pitch", "roll")} | {"yaw": round(donus, 3)},
                          "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": round(d.yaw, 1)},
                          "itki": {"ileri": round(ileri, 3), "donus": round(don, 3)}, "isik": 1,
                          "kk": {"derinlik_m": round(d.z, 3), "yon_derece": round(d.yaw, 1), "motor": [round(v, 2) for v in motor],
                                 "kayma_m": round(d.y - BAS[1], 2), "ileri_m": round(d.x - BAS[0], 2),
                                 "mod": "KAYIYOR" if any(motor) else "DURDU"}})
        onceki = d.yaw
        d = adim(d, p, {"ileri": ileri, "yan": yan, "donus": don, "dikey": derinlik_tut(3.6, d)}, DT)
        donus += (d.yaw - onceki + 180) % 360 - 180
        if hedef:
            en_yakin = min(en_yakin, math.dist((d.x, d.y), hedef))
        i += 1
    s = {"saga": d.y - BAS[1], "ileri": d.x - BAS[0], "donus": donus, "en_yakin": en_yakin}
    s["ozet"] = (ozet or "Sağa {saga:.1f} m, ileri {ileri:.1f} m, dönüş {donus:.0f}°").format(**s).replace("-0°", "0°").replace("-0.0", "0.0")
    satir[0]["olay"], satir[-1]["olay"] = "Komut: " + ("sağa kay" if komut[0] == 0 else f"ileri {komut[0]:.0%}, sağa {komut[1]:.0%}"), s["ozet"]
    CIKTI.mkdir(parents=True, exist_ok=True)
    (CIKTI / f"sim_{ad}.jsonl").write_text("".join(json.dumps(v) + "\n" for v in satir), encoding="utf-8")
    return s


SAGA, CAPRAZ = (0.0, 0.6, 0.0), (1.0, 0.4, 0.0)
KAPI = (24.0, 12.0 + 10.0 * (0.4 / 60) / (1.0 / 40))      # istenen oranla giden aracın 10 m ilerideki yeri
GECIS = "Hedefe en yakın: {en_yakin:.1f} m"
DENEME = {
    "ters": lambda ad="ters": git(ad, SAGA, 9.0, ters=(3,)),
    "saga": lambda ad="saga": git(ad, SAGA, 10.0, dur=7.4),
    "kirp": lambda ad="kirp": git(ad, CAPRAZ, 14.0, kirp, hedef=KAPI, ozet=GECIS),
    "olcekle": lambda ad="olcekle": git(ad, CAPRAZ, 15.0, olcekle, hedef=KAPI, ozet=GECIS),
    "uc_itici": lambda ad="uc_itici": git(ad, SAGA, 12.0, motorlar=(0.6, 0.0, -0.6, 0.0)),
}

if __name__ == "__main__":
    for ad in sys.argv[1:] or DENEME:
        print(f"{ad}: {DENEME[ad]()['ozet']}")
