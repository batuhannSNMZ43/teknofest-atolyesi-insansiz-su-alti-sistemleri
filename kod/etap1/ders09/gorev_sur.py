"""Ders 9 denemeleri (simülasyon): görev yöneticisi, önceki derslerin modelleriyle birlikte koşar.

Kullanım:  python gorev_sur.py [senaryo ...]      Çıktı: build/ders09/sim_<ad>.jsonl
  yuzde10  hız tahmini yüzde 10 fazla, araç 50 m gittiğini sanıyor (geçen dersin sorusu)
  kenar    kare merkezinden 2,5 m, kenara doğru       kose   2,5 m, köşeye doğru
  don      varış sınırı 15 cm: hedefin çevresinde döner   sure   "altı saniyede çıkarız" diyen görev
  iyi      ikisi de düzeltilmiş       takil    iticilere ip dolanır       tam      bütün görev
"""
import json, math, random, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01"), str(KOK / "kod" / "etap1" / "ders08")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import BAS, DIP, KARELER, derinlik_tut, kutle_farki, yon_tut  # noqa: E402
from kaybol import AKINTI, DERIN, DT, GUC, HAFIF, HIZ_HATASI, PUSULA_HATASI, VARIS, gps  # noqa: E402
from konum import AkintiliHesap, GpsBekle  # noqa: E402
import gorev  # noqa: E402

CIKTI = KOK / "build" / "ders09"
DURAKLAR = [("Kare 1", KARELER["Kare 1"], gorev.karede), ("Kare 2", KARELER["Kare 2"], gorev.karede), ("Varış", VARIS, gorev.yakinda)]
KAYNAK = (Path(__file__).resolve().parent / "gorev.py").read_text(encoding="utf-8")
CIKIS_SN = 17.0                                                          # yüzeye çıkış ve GPS beklemenin ortası
DAR = ("uzak < 0.5", "uzak < 0.15")                                       # hata 1: varış sınırı çok dar
SAAT = ('self.durum == "ÇIK" and derinlik < 0.1', 'self.durum == "ÇIK" and self.sure > 6')   # hata 2: sensör yerine saat


def surum(*degis):
    """gorev.py'nin değiştirilmiş hali; ekranda gösterilen hatalı kodun aynısı çalışır."""
    assert KAYNAK.count(degis[0]) == 1, degis[0]
    ad = {}
    exec(compile(KAYNAK.replace(*degis), "gorev_hatali.py", "exec"), ad)
    return ad["Gorev"]


def satir(d, hesap, itki, isik, kk, olay):
    return {"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")},
            **({"tahmin": {"x": round(hesap.x, 3), "y": round(hesap.y, 3), "z": round(d.z, 3), "yaw": round(d.yaw, 2)}} if hesap else {}),
            "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": round(d.yaw, 1)},
            "itki": {k: round(v, 3) for k, v in itki.items()}, "isik": isik,
            "kk": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": round(d.yaw, 1), "motor": [round(itki["ileri"], 2)] * 4, **kk},
            **({"olay": olay} if olay else {})}


def sur(ad, cikti=CIKTI, en_cok=420.0):
    r, p = random.Random(9), kutle_farki(HAFIF)
    d, hesap = Durum(x=BAS[0], y=BAS[1], z=0.3, yaw=74.0), None
    hesap = AkintiliHesap(*gps(20.0, d, r)[:2])                             # başlangıç noktası da GPS ile ölçülür
    g = (surum(*DAR) if ad == "don" else surum(*SAAT) if ad == "sure" else gorev.Gorev)(DURAKLAR)
    g.sure = 0.0
    if ad in ("don", "sure", "iyi"):                                              # yalnız ilk kare; kısa kayıt
        d = Durum(x=9.5, y=17.3, z=3.0, yaw=74.0); hesap = AkintiliHesap(9.5, 17.3); g.durum = "GİT"
    akinti = (0.0, 0.0) if ad in ("don", "sure", "iyi") else AKINTI
    sat, i, hiz_t, cikis, yuzey_sn, ts0, bekle, olay, son, ziyaret, girdi, donus = [], 0, 0.0, 0, 0.0, None, None, "Görev başladı", None, [], set(), 0.0
    while d.t < en_cok and g.durum != "BİTTİ":
        no, eski = g.no, g.durum
        nisan = lambda h: (h[0] - hesap.akx * CIKIS_SN, h[1] - hesap.aky * CIKIS_SN)  # noqa: E731  çıkarken akıntı bunu kapatır
        g.duraklar = [(a, nisan(h) if eski in ("DAL", "GİT") else h, f) for a, h, f in DURAKLAR]
        durak, hedef, _ = DURAKLAR[no]
        yon = d.yaw + PUSULA_HATASI + r.gauss(0, 0.3)
        if ad in ("don", "sure", "iyi"):                                            # konum şamandıradan, saniyede bir gelir; iki haber arası bilinmez
            yon = d.yaw
            if i % 50 == 0: hesap.x, hesap.y = d.x, d.y
        gps_iyi = False
        if eski == "BAK":
            yuzey_sn += DT
            if i % 50 == 0:
                o = son = gps(d.t - ts0, d, r) if d.z < 0.1 else None
                yeni = bekle.ekle(*o) if o else None
                if yeni:
                    gps_iyi = True
                    if ad == "tam": hesap.duzelt(*yeni)
        g.sure += DT
        g.adim(hesap.x, hesap.y, d.z, gps_iyi or ad == "sure" and eski == "BAK" and g.sure > 1.0)
        if g.durum != eski:
            g.sure = 0.0
            if g.durum == "BAK": ts0, bekle, cikis = d.t, GpsBekle(), cikis + 1; olay = f"{durak}: yüzeyde"
            if eski == "BAK":
                son = None; oldu = g.no > no
                gercek = (gorev.karede if no < 2 else gorev.yakinda)(d.x, d.y, hedef)
                ziyaret.append(dict(durak=durak, sayildi=oldu, gercek=gercek and d.z < 0.1, derinlik=d.z, fark=(round(d.x - hedef[0], 2), round(d.y - hedef[1], 2)), hata=math.dist((hesap.x, hesap.y), (d.x, d.y)), t=d.t))
                olay = f"{durak}: tamam" if oldu else f"{durak}: dışarıda, yeniden dene"
        ad2, merkez, _ = DURAKLAR[min(g.no, 2)]; hedef = nisan(merkez)
        if g.durum == "GİT" and g.no < 2 and g.no not in girdi and gorev.karede(hesap.x, hesap.y, merkez): girdi.add(g.no); olay = f"{ad2} içindeyim"
        kerteriz = math.degrees(math.atan2(hedef[1] - hesap.y, hedef[0] - hesap.x))
        fark, uzak = (kerteriz - yon + 180) % 360 - 180, math.dist((hesap.x, hesap.y), hedef)
        git = g.durum == "GİT"
        guc = GUC if ad == "don" else min(GUC, 0.25 + 0.2 * uzak)            # yaklaşınca yavaşla
        itki = {"ileri": guc if git and (abs(fark) < 25 or ad == "don") else 0.0, "donus": yon_tut(d.yaw + fark, d) if git else 0.0,
                "dikey": max(-1, min(1, derinlik_tut(DERIN, d) - HAFIF * 9.81 / p.itici_max)) if g.durum in ("DAL", "GİT") else 0.0}
        donus += abs(d.yaw_hizi) * DT
        if i % 2 == 0 or olay:
            sat.append(satir(d, hesap, itki, 1, {"adim": g.durum, "durak": g.no, "tekrar": bool(ziyaret and not ziyaret[-1]["sayildi"]), "uzaklik_m": round(uzak, 1), "cikis": f"{cikis} / 5", "yuzey_sn": round(yuzey_sn, 1),
                                                "konum_hata_m": round(math.dist((hesap.x, hesap.y), (d.x, d.y)), 2), "uydu": son[2] if son else 0, "hdop": son[3] if son else None,
                                                "hiz_ms": round(math.hypot(d.vx, d.vy), 2), "mod": ad2.upper()}, olay))
        olay = None
        if ad == "don" and d.t > 40 or ad in ("sure", "iyi") and g.no and d.t > ziyaret[0]["t"] + 6: break
        hiz_t += (itki["ileri"] * p.itici_max - p.surukleme[0] * hiz_t) / p.kutle * DT
        if ad not in ("don", "sure", "iyi"): hesap.adim(hiz_t * HIZ_HATASI, yon, DT)
        d = adim(d, p, itki, DT, akinti=akinti if d.t > 0.5 else (0.0, 0.0)); i += 1
    if g.durum == "BİTTİ":
        for _ in range(100):
            d = adim(d, p, {}, DT, akinti=akinti); hesap.adim(0, d.yaw, DT)
            sat.append(satir(d, hesap, itki, 1, {**sat[-1]["kk"], "adim": "BİTTİ", "durak": 3, "derinlik_m": 0.0, "mod": "GÖREV TAMAM"}, "Görev tamam" if _ == 0 else None))
    yaz(ad, sat, cikti)
    return dict(ziyaret=ziyaret, cikis=cikis, yuzey_sn=yuzey_sn, sure=d.t, bitti=g.durum == "BİTTİ", tur=donus / 360)


def takil(cikti=CIKTI):
    """İkinci kareye giderken iticilere ip dolanır: araç yerinde kalır. Süre dolunca görev biter, araç kendiliğinden yüzer."""
    p, d, sat, sure, iptal, i, olay = kutle_farki(HAFIF), Durum(x=16.0, y=24.6, z=3.0, yaw=-20.0), [], 0.0, None, 0, None
    hedef = KARELER["Kare 2"]
    while iptal is None or d.t < iptal + 14:
        ip = d.t > 8.0
        if abs(d.t - 8.02) < 1e-6: olay = "İticilere ip dolandı"
        if iptal is None:
            sure += DT
            if gorev.takildi("GİT", sure): iptal, olay = d.t, "Süre doldu: görev iptal, yüzeye çık"
        surus = iptal is None
        guc = GUC if surus else 0.0
        itki = {"ileri": guc, "donus": 0.0, "dikey": max(-1, min(1, derinlik_tut(DERIN, d) - HAFIF * 9.81 / p.itici_max)) if surus else 0.0}
        if i % 2 == 0 or olay:
            k = satir(d, None, itki, 1, {"adim": "GİT" if surus else "İPTAL", "durak": 1, "uzaklik_m": round(math.dist((d.x, d.y), hedef), 1), "sure_sn": round(sure, 0), "hiz_ms": round(math.hypot(d.vx, d.vy), 2),
                                         "mod": "GÖREVDE" if surus else "GÖREV İPTAL", "hatali": [] if surus and not ip else ["mod"] if not surus else ["hiz"]}, olay)
            if ip: k["kk"]["motor"] = [0.0] * 4
            sat.append(k)
        olay = None
        d = adim(d, p, {**itki, "ileri": 0.0 if ip else guc}, DT); i += 1
    yaz("takil", sat, cikti)
    return dict(iptal=iptal, uzak=sat[-1]["kk"]["uzaklik_m"], derinlik=d.z)


def cikis(ad, cikti=CIKTI):
    """Kare 1'in merkezinden 2,5 m uzakta yüzeye çıkış: kenara ya da köşeye doğru."""
    mx, my = KARELER["Kare 1"]
    dx, dy = (0.0, -2.5) if ad == "kenar" else (-2.5 / math.sqrt(2), -2.5 / math.sqrt(2))
    p, d, sat = kutle_farki(HAFIF), Durum(x=mx + dx, y=my + dy, z=3.0, yaw=74.0), []
    ic = gorev.karede(d.x, d.y, (mx, my))
    for i in range(int(14 / DT)):
        if i % 2 == 0:
            sat.append(satir(d, None, {"ileri": 0.0, "donus": 0.0, "dikey": 0.0}, 1, {"uzaklik_m": 2.5, "mod": ("KAREDE" if ic else "DIŞARIDA") if d.z < 0.05 else "ÇIKIYOR", "hatali": ["mod"] if d.z < 0.05 and not ic else []}, None))
        d = adim(d, p, {}, DT)
    yaz(ad, sat, cikti)
    return ic


def yuzde10(sandigi=50.0):
    gercek = sandigi / 1.10
    return gercek, sandigi - gercek


def yaz(ad, sat, cikti):
    cikti = Path(cikti); cikti.mkdir(parents=True, exist_ok=True)
    (cikti / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in sat), encoding="utf-8")


def ozet(ad):
    if ad == "yuzde10": g, h = yuzde10(); return f"sandığı 50.0 m, gerçekte {g:.1f} m, hata {h:.1f} m"
    if ad in ("kenar", "kose"): return "merkeze 2.5 m, " + ("karenin içinde" if cikis(ad) else "karenin dışında")
    if ad == "takil": s = takil(); return f"{s['iptal']:.0f} saniyede varamadı, görev iptal, araç yüzeyde"
    s = sur(ad)
    if ad == "don": return f"40 saniyede {s['tur']:.0f} tur döndü, varamadı"
    if ad == "iyi": return f"yüzeyde, derinlik {s['ziyaret'][0]['derinlik']:.1f} m, Kare 1 sayıldı"
    if ad == "sure": return f"'yüzeydeyim' dedi, derinlik {s['ziyaret'][0]['derinlik']:.1f} m"
    return f"görev {s['sure'] / 60:.1f} dakikada bitti, {s['cikis']} çıkış, yüzeyde {s['yuzey_sn']:.0f} sn"


if __name__ == "__main__":
    adlar = sys.argv[1:] or ("yuzde10", "kenar", "kose", "don", "sure", "iyi", "takil", "tam")
    for ad in adlar:
        print((f"{ad}: " if len(adlar) > 1 else "") + ozet(ad))
