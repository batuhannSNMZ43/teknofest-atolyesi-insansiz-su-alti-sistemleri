"""Döngüdeki donanım (HIL): aynı görev, ama motorları emülatördeki STM32'nin gerçek makine kodu sürer.

Kullanım: python tam_gorev_kart.py [--geo]       --geo: kamera ve model yerine geometri (hızlı deneme)
Akış: simülasyon -> algılayıcı hatları -> STM32 -> telemetri -> Kopru + Kaptan -> komut satırı -> STM32 -> motor darbeleri -> simülasyon
"""
import json, math, random, sys

import yollar14
from yollar14 import CIKTI, KOK
sys.path[:0] = [str(KOK / "kod" / "etap1" / "firmware")]
from arac import adim, Durum
from goruntu import DIP, OBJE
from ilk_dalis import kutle_farki
from jetson import Kopru
from kaptan import Kaptan
from kart_arac import Kart, gga
from kaybol import AKINTI, HAFIF, PUSULA_HATASI, gps
from tam_gorev import BASLA, DT, Goz, MERKEZ, dk

ADIM = 0.1                                                            # kart ile simülasyonun haberleşme aralığı


def itkiler(m):
    """Altı darbe genişliğinden aracın gerçek itkisi (karıştırıcının tersi)."""
    a, b, c, d, e, f = [(v - 1500) / 400 for v in m]
    return {"ileri": (a + b + c + d) / 4, "yan": (a - b - c + d) / 4, "donus": (a - b + c - d) / 4, "dikey": (e + f) / 2}


def sur(goz, sure=260, tohum=14, yaz=False):
    r, p = random.Random(tohum), kutle_farki(HAFIF)
    d, kopru = Durum(x=BASLA[0], y=BASLA[1], z=0.0, yaw=20.0), Kopru(Kaptan((MERKEZ[0] - BASLA[0], MERKEZ[1] - BASLA[1])))
    komut, yuzey, sat, i, m, gorulen = [], None, [], 0, [1500] * 6, 0
    with Kart() as k:
        while d.t < sure and kopru.kaptan.durum != "BİTTİ":
            yuzey = (d.t if yuzey is None else yuzey) if d.z < 0.06 else None
            veri = k.yon(d.yaw + PUSULA_HATASI + r.gauss(0, 0.3)) + k.derinlik(max(0, d.z + r.gauss(0, 0.003))) + k.sonar(DIP - d.z + r.gauss(0, 0.02))
            o = gps(d.t - yuzey, d, r) if yuzey is not None and i % 10 == 0 else None
            if o: veri += k.gps(gga(o[0] - BASLA[0], o[1] - BASLA[1], o[2], o[3]))
            m = k.adim(ADIM, veri, komut); itki = itkiler(m)
            for _ in range(round(ADIM / DT)): d = adim(d, p, itki, DT, AKINTI)
            if d.z > 3.5 and i % 2 == 0: kopru.goruntu(goz(d), goz.kare)
            komut = []
            for paket in k.oku(): komut = k.jetson(kopru.paket(paket))
            sat.append({"t": round(d.t, 2), "durum": {n: round(getattr(d, n), 3) for n in ("x", "y", "z", "yaw", "pitch", "roll")}, "motor": m, "mod": kopru.kaptan.durum}); i += 1
            for t, durum, olay in kopru.kaptan.olaylar[gorulen:]:
                if yaz: print(f"[{dk(t)}] {olay}", flush=True)
            gorulen = len(kopru.kaptan.olaylar)
    return kopru.kaptan, sat, d


if __name__ == "__main__":
    goreli = (OBJE[0] - BASLA[0], OBJE[1] - BASLA[1])
    if "--geo" in sys.argv:
        from test_tam_gorev import GeoGoz
        kaptan, sat, d = sur(GeoGoz(OBJE), yaz=True)
    else:
        with Goz(OBJE) as goz: kaptan, sat, d = sur(goz, yaz=True)
    CIKTI.mkdir(parents=True, exist_ok=True); (CIKTI / "sim_kart.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in sat), encoding="utf-8")
    if kaptan.obje: print(f"objenin yeri gerçeğinden {math.dist(kaptan.obje, goreli):.1f} m uzakta".replace(".", ","))
    else: print("obje bulunamadı")
    print(f"süre {dk(d.t)}   yüzeye {kaptan.cikis} kez çıktı   eve uzaklık {math.dist((d.x, d.y), BASLA):.1f} m".replace(".", ","))
