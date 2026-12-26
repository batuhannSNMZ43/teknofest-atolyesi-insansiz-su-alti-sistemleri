"""Ders 8 denemeleri (simülasyon): araç nerede olduğunu kendi hesaplar, yalnız yüzeyde GPS alır.

Kullanım:  python kaybol.py [senaryo ...]      Çıktı: build/ders08/sim_<ad>.jsonl
  agir      sudan 1 kg ağır araç: bekçi motorları keser (geçen dersin sorusu)
  radyan    yön dereceyle verilir ama cos/sin radyan bekler      duz       aynı yol, düzeltilmiş kod
  kor       bütün rota, hiç GPS yok                              ilk       karede yüzeye çıkar, ilk GPS ölçümüne güvenir
  akinti    sabirli + her düzeltmeden akıntıyı da öğrenir
  sabirli   uydu ve hassasiyet yetince beş ölçümün ortalaması
"""
import json, math, random, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import BAS, DIP, KARELER, derinlik_tut, kutle_farki, yon_tut  # noqa: E402
import konum  # noqa: E402

CIKTI = KOK / "build" / "ders08"
DT = 0.02
VARIS = (7.5, 6.5)
DURAK = [("Kare 1", KARELER["Kare 1"]), ("Kare 2", KARELER["Kare 2"]), ("Varış", VARIS)]
GUC, DERIN = 0.6, 3.0                 # ileri itiş oranı, seyir derinliği (m)
HAFIF = -1.0                          # araç sudan 1 kg hafif
AKINTI = (-0.05, 0.07)                # m/s: aracın haberi yok
HIZ_HATASI, PUSULA_HATASI = 1.03, 2.0 # havuzda ölçülen hız yüzde 3 fazla; pusula 2 derece kaymış
KAYNAK = (Path(__file__).resolve().parent / "konum.py").read_text(encoding="utf-8")
HATALI_SATIR = ("aci = math.radians(yon)", "aci = yon")


def hatali_hesap():
    """konum.py'nin derece/radyan hatası olan hali; ekranda gösterilen kodun aynısı çalışır."""
    assert KAYNAK.count(HATALI_SATIR[0]) == 1
    ad = {}
    exec(compile(KAYNAK.replace(*HATALI_SATIR), "konum_hatali.py", "exec"), ad)
    return ad["OluHesap"]


def gps(ts, d, r):
    """Yüzeye çıkalı ts saniye olmuş alıcının ölçümü (model): önce hiç, sonra kaba, sonra iyi. (x, y, uydu, hdop) ya da None."""
    if ts < 1.5:
        return None
    hdop = 0.9 + 5.5 * math.exp(-(ts - 1.5) / 1.6)
    hata = 0.5 + 0.22 * hdop ** 2
    return d.x + hata * 0.8 + r.gauss(0, 0.2), d.y + hata * 0.6 + r.gauss(0, 0.2), int(min(11, 4 + (ts - 1.5) * 1.6)), round(hdop, 1)


def sur(ad, cikti=CIKTI):
    r, p = random.Random(8), kutle_farki(HAFIF)
    d = Durum(x=BAS[0], y=BAS[1], z=0.3, yaw=74.0)
    hesap = (hatali_hesap() if ad == "radyan" else konum.AkintiliHesap if ad == "akinti" else konum.OluHesap)(*BAS)
    sat, i, hiz_t, yol, cikis, yuzey_sn, n, ts0, bekle, duzelt = [], 0, 0.0, 0.0, 0, 0.0, 0, None, None, []
    olay, son_gps = "Dalış başladı", None
    while True:
        durak, hedef = DURAK[min(n, 2)]
        uzak = math.dist((hesap.x, hesap.y), hedef)
        yuzeyde = d.z < 0.06
        yon_olculen = d.yaw + PUSULA_HATASI + r.gauss(0, 0.3)
        kerteriz = math.degrees(math.atan2(hedef[1] - hesap.y, hedef[0] - hesap.x)) if ad != "radyan" else 74.0
        fark = (kerteriz - yon_olculen + 180) % 360 - 180
        cikiyor = ts0 is not None
        if not cikiyor and n < 3 and uzak < 0.4 and ad != "radyan":        # araç "vardım" sanıyor
            olay = f"Hesaba göre {durak}: varıldı"
            if ad in ("ilk", "sabirli", "akinti"):
                ts0, bekle, cikis = -1.0, konum.GpsBekle(), cikis + 1
            else:
                n += 1
        if cikiyor and yuzeyde:
            if ts0 < 0: ts0 = d.t
            yuzey_sn += DT
            if i % 50 == 0:                                                  # GPS saniyede bir ölçüm verir
                o = son_gps = gps(d.t - ts0, d, r)
                yeni = None if o is None else (o[:2] if ad == "ilk" else bekle.ekle(*o))
                if yeni:
                    once = math.dist((hesap.x, hesap.y), (d.x, d.y))
                    if ad == "akinti": hesap.duzelt(*yeni)
                    else: hesap.x, hesap.y = yeni
                    duzelt.append((durak, once, math.dist(yeni, (d.x, d.y)), d.t - ts0))
                    olay, ts0, n, son_gps = "Konum GPS ile düzeltildi", None, n + 1, None
        cikiyor = ts0 is not None
        bitti = n >= 3
        ileri = 0.0 if cikiyor or bitti or abs(fark) > 25 or d.z < 1.0 else GUC
        itki = {"ileri": ileri, "donus": 0.0 if cikiyor or bitti else yon_tut(d.yaw + fark, d) if ad != "radyan" else yon_tut(74.0, d),
                "dikey": 0.0 if cikiyor or bitti else max(-1, min(1, derinlik_tut(DERIN, d) - HAFIF * 9.81 / p.itici_max))}
        hata = math.dist((hesap.x, hesap.y), (d.x, d.y))
        if i % 2 == 0 or olay:
            sat.append({"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")},
                        "tahmin": {"x": round(hesap.x, 3), "y": round(hesap.y, 3), "z": round(d.z, 3), "yaw": round(d.yaw, 2)},
                        "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": round(yon_olculen % 360, 1)},
                        "itki": {k: round(v, 3) for k, v in itki.items()}, "isik": 1,
                        "kk": {"derinlik_m": round(d.z, 3), "yon_derece": round(yon_olculen % 360, 1), "konum_hata_m": round(hata, 2), "yol_m": round(yol, 1),
                               "hiz_ms": round(hiz_t, 2), "uzaklik_m": round(uzak, 1), "cikis": f"{cikis} / 5", "yuzey_sn": round(yuzey_sn, 1),
                               "uydu": son_gps[2] if son_gps else 0, "hdop": son_gps[3] if son_gps else None, "motor": [round(ileri, 2)] * 4,
                               "mod": "BİTTİ" if bitti else ("GPS BEKLİYOR" if yuzeyde else "YÜZEYE ÇIKIYOR") if cikiyor else durak.upper().replace("I", "I"),
                               "hatali": ["konumhata"] if hata > 4 else []},
                        **({"olay": olay} if olay else {})})
        olay = None
        if bitti and (d.z < 0.06 or d.t > 400) or ad == "radyan" and yol > 20 or ad == "duz" and n >= 1 or d.t > 400:
            break
        # aracın kendi hesabı: iticiye verilen güçten hız, pusuladan yön
        hiz_t += (ileri * p.itici_max - p.surukleme[0] * hiz_t) / p.kutle * DT
        hesap.adim(hiz_t * HIZ_HATASI, yon_olculen, DT)
        eski = (d.x, d.y)
        d = adim(d, p, itki, DT, akinti=AKINTI if d.t > 0.5 else (0.0, 0.0))
        yol += math.dist(eski, (d.x, d.y)); i += 1
    yaz(ad, sat, cikti)
    varis = {s["olay"].split(":")[0].replace("Hesaba göre ", ""): s["kk"]["konum_hata_m"] for s in sat if "Hesaba" in s.get("olay", "")}
    return {"sure": sat[-1]["t"], "son_hata": sat[-1]["kk"]["konum_hata_m"], "varis_hata": varis, "duzelt": duzelt, "cikis": cikis, "yuzey_sn": yuzey_sn, "yol": yol}


def agir(cikti=CIKTI, kg=1.0, sure=26.0):
    p, d, sat, olay, dipte = kutle_farki(kg), Durum(x=10.0, y=12.0, z=2.2, yaw=0.0), [], None, None
    p.dip = DIP - 0.32                                                       # kızaklar kuma değince
    i = 0
    while d.t < sure:
        kesik = d.t >= 3.0
        if kesik and not any("kesti" in s.get("olay", "") for s in sat): olay = "Bekçi motorları kesti"
        if dipte is None and d.z >= p.dip - 1e-3: dipte, olay = d.t, "Araç dibe oturdu"
        itki = {"ileri": 0.0 if kesik else 0.6, "donus": 0.0, "dikey": 0.0 if kesik else derinlik_tut(2.2, d) - kg * 9.81 / p.itici_max}
        if i % 2 == 0 or olay:
            sat.append({"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")},
                        "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "yon_derece": 0.0}, "itki": {k: round(v, 3) for k, v in itki.items()},
                        "isik": 1, "gorsel": {"led": {"jetson": not kesik, "alarm": kesik}},
                        "kk": {"derinlik_m": round(d.z, 3), "irtifa_m": round(DIP - d.z, 3), "son_komut_s": round(max(0.0, d.t - 2.5), 1), "hiz_ms": round(math.hypot(d.vx, d.vy), 2),
                               "motor": [round(itki["ileri"], 2)] * 4, "mod": "DİPTE" if dipte else "MOTORLAR KESİK" if kesik else "GÖREVDE", "hatali": ["mod"] if kesik else []},
                        **({"olay": olay} if olay else {})})
        olay = None; d = adim(d, p, itki, DT); i += 1
    yaz("agir", sat, cikti)
    return {"dipte": dipte, "sonra": dipte - 3.0 if dipte else None}


def yaz(ad, sat, cikti):
    cikti = Path(cikti); cikti.mkdir(parents=True, exist_ok=True)
    (cikti / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in sat), encoding="utf-8")


def ozet(ad, s):
    if ad == "agir": return f"motorlar kesildikten {s['sonra']:.0f} saniye sonra dipte"
    if ad == "radyan": return f"{s['yol']:.0f} m gitti, konum hatası {s['son_hata']:.1f} m"
    if ad == "duz": return f"{s['yol']:.0f} m gitti, konum hatası {s['varis_hata']['Kare 1']:.1f} m"
    if ad == "kor": return "konum hatası " + ", ".join(f"{k} {v:.1f} m" for k, v in s["varis_hata"].items())
    return f"{s['cikis']} çıkış, yüzeyde {s['yuzey_sn']:.0f} sn; düzeltme " + ", ".join(f"{a:.1f} -> {b:.1f} m" for _, a, b, _ in s["duzelt"])


SENARYO = ("agir", "radyan", "duz", "kor", "ilk", "sabirli", "akinti")
if __name__ == "__main__":
    for ad in sys.argv[1:] or SENARYO:
        s = agir() if ad == "agir" else sur(ad)
        print(f"{ad}: {ozet(ad, s)}" if len(sys.argv) != 2 else ozet(ad, s))
