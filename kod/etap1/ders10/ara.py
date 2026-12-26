"""Ders 10 denemeleri (simülasyon): araç, ikinci karede objeyi arar; bulucular aracın kamerasının gördüğü karelerde çalışır.

Kullanım:  python ara.py <inis | renk | beyaz | model | kararli>      Çıktı: build/ders10/sim_<ad>.jsonl
"""
import json, math, statistics, sys
from pathlib import Path

import cv2

from goruntu import DIP, KOK, OBJE, Kamera, durum
sys.path[:0] = [str(KOK / "kod" / "etap1" / a) for a in ("ders09", "ders08", "ders01")] + [str(KOK / "kod" / "sim")]
from arac import Durum, adim  # noqa: E402
from gorev_sur import satir, yaz  # noqa: E402
from ilk_dalis import derinlik_tut, kutle_farki, yon_tut  # noqa: E402
from kaybol import HAFIF  # noqa: E402
from renk import kalan  # noqa: E402
import tespit  # noqa: E402
from olc import resim_oku  # noqa: E402

CIKTI = KOK / "build" / "ders10"
SUNGER, DT = [28.7, 18.0, 0.34], 0.02
KAMERA_YUKARI = 0.04                 # kamera, aracın ortasından 4 cm yukarıda
YOL = [(27.6, 16.4), (29.6, 18.0), (31.2, 19.2), (33.5, 20.2)]
YESIL, KIRMIZI, SARI = "#46e08a", "#ff5c6c", "#ffb547"


def rota():
    """Aracın arama turu: saniyede 10 satır."""
    p, d, sat, i, n = kutle_farki(HAFIF), Durum(x=26.2, y=15.2, z=4.5, yaw=42.0), [], 0, 0
    while n < len(YOL) and d.t < 60:
        hx, hy = YOL[n]
        if math.dist((d.x, d.y), (hx, hy)) < 0.35: n += 1; continue
        fark = (math.degrees(math.atan2(hy - d.y, hx - d.x)) - d.yaw + 180) % 360 - 180
        itki = {"ileri": 0.12, "donus": yon_tut(d.yaw + fark, d), "dikey": max(-1, min(1, derinlik_tut(4.5, d) - HAFIF * 9.81 / p.itici_max))}
        if i % 5 == 0:
            s = satir(d, None, itki, 1, {"hiz_ms": round(math.hypot(d.vx, d.vy), 2), "hdop": None}, None)
            s["gorsel"] = {"sabit": True, "sunger": SUNGER}; sat.append(s)
        d = adim(d, p, itki, DT); i += 1
    return sat


def kareler(sat):
    """Aracın kamerasının gördüğü kareler; bir kez çizilir, sonra diskten okunur."""
    k = CIKTI / "kareler"; im = json.dumps([s["durum"] for s in sat]); not_ = k / "rota.json"
    if not not_.exists() or not_.read_text() != im:
        k.mkdir(parents=True, exist_ok=True)
        gercek = []
        with Kamera() as kam:
            for i, s in enumerate(sat):
                jpg, kutu = kam.cek({**s["durum"], "t": s["t"]}, 1, s["gorsel"]); (k / f"{i:04d}.jpg").write_bytes(jpg); gercek.append(kutu)
        (k / "gercek.json").write_text(json.dumps(gercek)); not_.write_text(im)
    return [resim_oku(k / f"{i:04d}.jpg") for i in range(len(sat))], json.loads((k / "gercek.json").read_text())


def yarim(d, w=640, h=360):
    """Objenin en az bir köşesi karede mi? (Çok azı görünen objeye çerçeve yazılmaz; o kareler ölçüme girmez.)"""
    a, e, f = math.radians(d["yaw"]), math.radians(tespit.KAMERA_EGIM), h / 2 / math.tan(math.radians(tespit.KAMERA_ACISI / 2))
    for kx in (-0.4, 0.4):
        for ky in (-0.4, 0.4):
            dx, dy, asagi = OBJE[0] + kx - d["x"], OBJE[1] + ky - d["y"], DIP - d["z"] + KAMERA_YUKARI
            ileri, sag = dx * math.cos(a) + dy * math.sin(a) - 0.33, dy * math.cos(a) - dx * math.sin(a)
            derin = ileri * math.cos(e) + asagi * math.sin(e)
            if derin > 0.05 and abs(f * sag / derin) < w / 2 and abs(f * (asagi * math.cos(e) - ileri * math.sin(e)) / derin) < h / 2: return True
    return False


def cerceve(k, w, h, ad, g, renk): return [round(k[0] / w, 4), round(k[1] / h, 4), round(k[2] / w, 4), round(k[3] / h, 4), ad, g, renk]


def ara(ad, cikti=CIKTI):
    from olc import ortusme
    sat = rota(); kare, gercek = kareler(sat)
    model = tespit.Model() if ad in ("model", "kararli") else None
    kararli, son, yerler, bildirim, yanlis, dogru, gorulen = tespit.Kararli(), None, [], None, 0, 0, 0
    for i, (s, k, g) in enumerate(zip(sat, kare, gercek)):
        h, w = k.shape[:2]; g = g and [g[0] * w, g[1] * h, g[2] * w, g[3] * h]
        if i % 2 == 0:                                   # saniyede 5 kare işlenir
            if model: bul = model.bul(k)
            else: bul = [(q, None) for q in tespit.renkle_bul(k) if ad == "renk" or tespit.beyaz_var(k, q)]
            iyi = [q for q, _ in bul if g and ortusme(q, g) > 0.4]; gorulen += g is not None; dogru += bool(iyi); yanlis += 0 if g is None and yarim(s["durum"]) else len(bul) - len(iyi)
            tamam = kararli.ekle(bool(bul))
            if ad == "kararli" and bul and tamam:
                q = max(bul, key=lambda b: b[1])[0]; d = s["durum"]
                yer = tespit.haritaya(q[0] + q[2] / 2, q[1] + q[3] / 2, w, h, d["x"], d["y"], d["yaw"], DIP - d["z"] + KAMERA_YUKARI)
                if yer: yerler.append(yer)
                if bildirim is None: bildirim = s["t"]; s["olay"] = "Obje bulundu, kıyıya bildirildi"
            son = bul
        renk = YESIL if model and (ad == "model" or bildirim) else SARI if ad != "renk" else KIRMIZI
        s["kutular"] = [cerceve(q, w, h, "obje" if ad != "kararli" or bildirim else "obje?", gv, renk) for q, gv in son]
        s["kk"].update(kare=f"{sum(kararli.son)} / 5", mod="BULUNDU" if bildirim else "ARIYOR")
    yaz(ad, sat, cikti)
    s = dict(gorulen=gorulen, dogru=dogru, yanlis=yanlis, bildirim=bildirim)
    if yerler: s["yer"] = [statistics.median(a) for a in zip(*yerler)]; s["hata"] = math.dist(s["yer"], OBJE)
    return s


def inis(cikti=CIKTI):
    """Renk kartıyla iniş: levha kameranın 1,3 metre önünde asılı, ışık kapalı; dipte ışık açılır."""
    sat = []
    for i in range(261):
        t = i / 10; z = 0.5 + 4.5 * min(1, t / 18); isik = 0 if t < 21 else round(min(0.10, (t - 21) * 0.15), 3)
        s = satir(Durum(x=20, y=14, z=z, yaw=0, t=t), None, {"ileri": 0.0, "donus": 0.0, "dikey": 0.1}, isik, {"kirmizi": round(100 * kalan("kırmızı", z)), "yesil": round(100 * kalan("yeşil", z))}, "Işık açıldı" if i == 210 else None)
        s["gorsel"] = {"sabit": True, "obje": [21.7, 14.0, round(z + 0.12, 3), 0, 75]}; sat.append(s)
    yaz("inis", sat, cikti); return sat


def levha_rengi(sat, t):
    """Levhanın kırmızı şeridi, kameranın gördüğü haliyle (kırmızı, yeşil, mavi)."""
    s = min(sat, key=lambda q: abs(q["t"] - t))
    with Kamera() as k: jpg, g = k.cek({**s["durum"], "t": t}, s["isik"], s["gorsel"])
    import numpy as np
    im = cv2.imdecode(np.frombuffer(jpg, np.uint8), 1); h, w = im.shape[:2]
    x0, y0, x1, y1 = int(g[0] * w), int(g[1] * h), int((g[0] + g[2]) * w), int((g[1] + g[3]) * h); p = im[y0:y1, x0 + 8:x1 - 8].reshape(-1, 3).astype(float)
    p = p[p[:, 2] > 1.25 * p[:, 1]]; return [int(v) for v in np.median(p, axis=0)[::-1]] if len(p) else None


if __name__ == "__main__":
    ad = sys.argv[1]
    if ad == "inis":
        s = inis()
        for t, a in ((0, "yarım metre"), (18, "beş metre"), (25, "beş metre, ışık açık")): print(f"{a}: kırmızı şerit {levha_rengi(s, t)}")
    else:
        s = ara(ad); print(f"{s['gorulen']} karenin {s['dogru']} tanesinde buldu, {s['yanlis']} yanlış alarm")
        if s["bildirim"]: print(f"bildirildi: {s['bildirim']:.1f} sn, yer ({s['yer'][0]:.1f}, {s['yer'][1]:.1f}), hata {s['hata']:.2f} m")
