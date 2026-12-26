"""Kabiliyet videosunun provası (simülasyon): bütün parçalar tek çekimde. Çıktı: build/ders13/sim_<ad>.jsonl, kareler/<ad>/

Kullanım: python prova.py [ilk | catisma | son]
  ilk      noktalar uzakta: çekim beş dakikayı aşar       catisma  Oto İrtifa açık unutuldu       son  düzeltilmiş tek çekim
"""
import json, math, random, sys
from pathlib import Path
import yollar13
from yollar13 import CIKTI, KOK
import birlesim
from arac_gorev import DT, HAFIF, Durum, adim, kutle_farki, yon_tut
from goruntu import DIP, OBJE, SAHNE
from hatalar13 import IKI_SURUCU
from telemetri import paketle

ASAMA = ["SIZDIRMAZLIK", "TEMEL HAREKETLER", "OTO KERTERİZ", "OTO İRTİFA", "GÖREV: DAL", "GÖREV: GİT", "GÖREV TAMAM"]
BAS, DERIN, ARADA = (17.0, 22.5), 4.5, 6.0                                  # derin: görev derinliği; arada: parçalar arası bekleme (ilk prova)
UZAK, YAKIN = [(5.0, 12.0), (31.2, 19.2), BAS], [(24.6, 22.0), (31.2, 19.2), BAS]
SAHNE3D = {**SAHNE, "kareler": [], "bosluk": [[31.4, 19.3, 1.6], [28.6, 18.2, 1.1], [17, 22.5, 3.2], [24.6, 22, 1.5], [5, 12, 1.5]]}


def surum(degis):
    k = Path(birlesim.__file__).read_text(encoding="utf-8"); assert k.count(degis[0]) == 1; a = {"__name__": "hatali"}; exec(compile(k.replace(*degis), "hatali.py", "exec"), a); return a


def sur(ad):
    """Döner: satırlar (saniyede 10), paketler, aşama başlangıçları."""
    noktalar, arada = (UZAK, ARADA) if ad == "ilk" else (YAKIN, 1.0)
    dikey = (surum(IKI_SURUCU)["Dikey"] if ad == "catisma" else birlesim.Dikey)()
    d, p, r = Durum(x=BAS[0], y=BAS[1], z=0.3, yaw=0.0), kutle_farki(HAFIF), random.Random(13)
    sat, pak, basl, i, asama, t0, no, konum, telafi = [], [], [], 0, None, 0.0, 0, BAS, -HAFIF * 9.81 / p.itici_max
    planli = [("SIZDIRMAZLIK", 120.0), ("TEMEL HAREKETLER", 26.0), ("OTO KERTERİZ", 16.0), ("OTO İRTİFA", 16.0)]
    sira = 3 if ad == "catisma" else 0
    if ad == "catisma": d = Durum(x=BAS[0], y=BAS[1], z=3.0, yaw=0.0)
    while True:
        s = d.t - t0; olay = None
        if asama is None or asama == "BEKLE" and s > arada:
            asama, t0, s = planli[sira][0] if sira < 4 else "GÖREV: DAL", d.t, 0.0; olay = asama; basl.append((asama, round(d.t, 1)))
            dikey.sec(*{"SIZDIRMAZLIK": ("DERİNLİK", 1.2), "TEMEL HAREKETLER": ("DERİNLİK", 2.0), "OTO KERTERİZ": ("DERİNLİK", 3.0), "OTO İRTİFA": ("İRTİFA", 3.0)}.get(asama, ("DERİNLİK", DERIN)))
            if ad == "catisma" and asama == "OTO İRTİFA": pass
        elif sira < 4 and asama != "BEKLE" and s > planli[sira][1]: asama, t0, sira = "BEKLE", d.t, sira + 1
        konum = (d.x + r.gauss(0, 0.12), d.y + r.gauss(0, 0.12)) if i % 50 == 0 else (konum[0] + d.vx * DT, konum[1] + d.vy * DT)
        itki = {"ileri": 0.0, "yan": 0.0, "donus": yon_tut(0.0, d), "dikey": 0.0}
        if asama == "TEMEL HAREKETLER":                                       # ileri, geri, sağa, sola, tam tur, dal-çık
            for bas, son, k in ((1, 4, {"ileri": .5}), (5, 8, {"ileri": -.5}), (9, 12, {"yan": .5}), (13, 16, {"yan": -.5}), (17, 25, {"donus": 0.75})):
                if bas <= s < son: itki.update(k)
        elif asama == "OTO KERTERİZ":                                        # hedef yön 90; iki kez dışarıdan itilir
            itki["donus"] = -0.9 if 7 <= s < 8 or 11 <= s < 12 else yon_tut(90.0, d)
        elif asama == "OTO İRTİFA": itki["ileri"], itki["donus"] = (0.25 if 6 < s < 11 else 0.0), yon_tut(90.0 if d.yaw > 30 else 0.0, d)
        elif asama == "GÖREV: DAL" and d.z > DERIN - 0.3: asama = "GÖREV: GİT"; basl.append((asama, round(d.t, 1)))
        elif asama == "GÖREV: GİT":
            h = noktalar[no]; uzak = math.dist(konum, h); fark = (math.degrees(math.atan2(h[1] - konum[1], h[0] - konum[0])) - d.yaw + 180) % 360 - 180
            guc = 0.25 if no == 1 and uzak < 4.5 else 0.7; itki.update(ileri=min(guc, 0.25 + 0.2 * uzak) if abs(fark) < 25 else 0.0, donus=yon_tut(d.yaw + fark, d))
            if uzak < 0.6:
                no += 1
                if no == len(noktalar): asama, t0, no = "GÖREV TAMAM", d.t, 1; basl.append((asama, round(d.t, 1)))
        itki["dikey"] = max(-1, min(1, dikey.komut(d, DIP) + telafi)) if asama != "GÖREV TAMAM" else 0.0
        if i % 5 == 0 or olay:
            gor = planli[sira - 1][0] if asama == "BEKLE" else asama
            if i % 5 == 0:
                sat.append({"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")}, "isik": 1, "itki": {k: round(v, 3) for k, v in itki.items()},
                            "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": round(d.yaw, 1)}, "kk": {"derinlik_m": round(d.z, 3), "yon_derece": round(d.yaw, 1), "mod": gor}})
                pak.append(paketle(dict(sira=len(pak) % 65536, zaman_ms=round(d.t * 1000), x=konum[0], y=konum[1], irtifa=max(0, DIP - d.z), derinlik=max(0, d.z), yon=d.yaw % 360, pil_mv=round(16600 - d.t * 1.5), durum=ASAMA.index(gor), bayrak=1)))
        d = adim(d, p, itki, DT); i += 1
        if asama == "GÖREV TAMAM" and d.t - t0 > 8 or ad == "catisma" and asama == "GÖREV: DAL" and d.t - t0 > 25: return sat, pak, basl


def goruntuler(ad, sat):
    """Saniyede 5 kamera karesi ve modelin bulduğu çerçeveler (yalnız 'son' ve 'catisma')."""
    import cv2, numpy as np, tespit
    from goruntu import Kamera
    y = CIKTI / "kareler" / ad; anahtar = json.dumps([s["durum"] for s in sat])
    if not (y / "rota.json").exists() or (y / "rota.json").read_text() != anahtar:
        y.mkdir(parents=True, exist_ok=True); model, b = tespit.Model(), {}
        with Kamera(sahne=SAHNE3D) as k:
            for i in range(0, len(sat), 2):
                jpg, _ = k.cek({**sat[i]["durum"], "t": sat[i]["t"]}, 1); (y / f"{i:04d}.jpg").write_bytes(jpg)
                b[i] = model.bul(cv2.imdecode(np.frombuffer(jpg, np.uint8), 1)) if sat[i]["kk"]["mod"].startswith("GÖREV") else []
        (y / "bulunan.json").write_text(json.dumps(b)); (y / "rota.json").write_text(anahtar)
    return y, {int(k): v for k, v in json.loads((y / "bulunan.json").read_text()).items()}


def dk(t): return f"{int(t // 60)}:{int(t % 60):02d}"


if __name__ == "__main__":
    for ad in [a for a in sys.argv[1:] if a[0] != "-"] or ("ilk", "catisma", "son"):
        sat, pak, b = sur(ad); CIKTI.mkdir(parents=True, exist_ok=True); (CIKTI / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in sat), encoding="utf-8")
        if ad == "catisma": print(f"catisma: hedef {DERIN} m, araç {sat[-1]['durum']['z']:.1f} m, 25 saniyedir {sat[-1]['kk']['mod']}".replace(".", ","))
        else: print(f"görev tamam: {dk(b[-1][1])}   sınır: 5:00   " + ("SÜRE AŞILDI" if b[-1][1] > 300 else "sınırın içinde"))
        if "--kare" in sys.argv: y, k = goruntuler(ad, sat); g = [i / 10 for i, v in k.items() if v]; print("  kare", len(k), "obje", g[:1], g[-1:])
