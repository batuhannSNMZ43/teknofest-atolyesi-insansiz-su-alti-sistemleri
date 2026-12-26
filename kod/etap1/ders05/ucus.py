"""Ders 5 denemeleri (simülasyon): araç dipten sabit yükseklikte uçar, sonarı saniyede 10 kez okur.

Kullanım:  python ucus.py ham | suzulmus | derinlik | irtifa | pd | pid | balik
Çıktı: build/ders05/sim_<ad>.jsonl (video), egri_<ad>.json (grafik), girdi_<ad>.json (STM32 testi)
"""
import json, math, sys
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(KOK / "kod" / "sim"), str(KOK / "kod" / "etap1" / "ders01")]
from arac import Durum, adim  # noqa: E402
from ilk_dalis import DIP, derinlik_tut, hiz_tut, kutle_farki, yon_tut  # noqa: E402
from irtifa import IrtifaPID, SonarFiltre  # noqa: E402

CIKTI = KOK / "build" / "ders05"
DT, SONAR = 0.02, 5                        # fizik 50 Hz; sonar her 5 adımda bir: saniyede 10 ölçüm
HAFIF = -1.0                               # araç, ittiği sudan 1 kg hafif: motor durursa yüzeye çıkar
ITIS = 80.0                                # N, iki dikey iticinin toplam itişi
KP, KI, KD = 0.7, 0.35, 0.4
TEPE = dict(x=19.0, y=12.0, yukseklik=2.6, en=2.2, boy=6.0)      # sahne3d.tepeler ile aynı
HEDEF = 2.0


def dip(x, y, tepe=TEPE):
    """Deniz tabanının derinliği; tepe None ise düz zemin."""
    if tepe is None:
        return DIP
    return DIP - tepe["yukseklik"] * math.exp(-((x - tepe["x"]) / tepe["en"]) ** 2 / 2 - ((y - tepe["y"]) / tepe["boy"]) ** 2 / 2)


class Sonar:
    """Dibe bakan sonar: küçük titreme ve arada bir yanlış yankı (kabarcık, yosun); yanlış yankı bir ya da iki ölçüm sürer."""
    def __init__(self, tohum, yanlis=0.0):
        self.r, self.yanlis, self.kalan, self.ara = np.random.default_rng(tohum), yanlis, 0, 8

    def oku(self, gercek, engel=False):
        v = gercek + self.r.normal(0, 0.02)
        self.ara -= 1
        if self.kalan == 0 and self.ara <= 0 and self.r.random() < self.yanlis:
            self.kalan, self.ara = int(self.r.integers(1, 3)), 8        # iki yanlış yankı arasında en az 8 ölçüm
        if self.kalan:
            self.kalan -= 1
            v = gercek * self.r.uniform(0.15, 0.30)
        if engel:
            v = 0.40
        return round(max(0.0, float(v)), 3)


def uc(ad, d, sure, kontrol, yanlis=0.0, filtre=None, tepe=None, ileri=0.0, tohum=5, balik=0, kg=HAFIF, hedef=HEDEF, mod=None):
    """Ortak uçuş döngüsü. kontrol(d, irtifa): yukarı komutu; irtifa: kontrolün gördüğü (süzülmüş ya da ham) değer."""
    p, sonar = kutle_farki(kg), Sonar(tohum, yanlis)
    p.itici_max = ITIS
    satir, egri, ham, girdi, komut, gorulen, carpti, n = [], [], [], [], 0.0, None, False, round(sure / DT)
    for i in range(n + 1):
        taban = dip(d.x, d.y, tepe)
        gercek = taban - d.z
        if i % SONAR == 0:
            k = i // SONAR
            olcum = sonar.oku(gercek, engel=balik and 40 <= k < 40 + balik)
            gorulen = filtre.ekle(olcum) if filtre else olcum
            komut = kontrol(d, gorulen)
            ham.append([round(d.t, 2), olcum]); girdi.append({"olcum": olcum, "komut": komut})
        olay = None
        if tepe and not carpti and gercek < 0.16:       # gövdenin altı tabana değdi
            carpti, olay = True, "Araç tabana çarptı"
        if i % 2 == 0 or olay:
            satir.append({"t": round(d.t, 2), "durum": {a: round(getattr(d, a), 3) for a in ("x", "y", "z", "yaw", "pitch", "roll")},
                          "sensor": {"derinlik_m": round(d.z, 3), "irtifa_m": ham[-1][1], "yon_derece": round(d.yaw, 1)},
                          "itki": {"dikey": round(komut, 3), "ileri": ileri}, "isik": 1,
                          "kk": {"derinlik_m": round(d.z, 3), "irtifa_m": ham[-1][1], "suzulmus_m": round(gorulen, 3), "hedef_m": hedef,
                                 "yon_derece": round(d.yaw, 1), "mod": "ÇARPTI" if carpti else mod or "OTO İRTİFA" if filtre else "DENEME",
                                 "hatali": ["irtifa"] if abs(ham[-1][1] - gercek) > 0.3 else []},
                          **({"olay": olay} if olay else {})})
            egri.append([round(d.t, 2), round(gercek, 3), round(d.z, 3), round(d.x, 3)])
        if carpti:
            break
        p.dip = taban
        d = adim(d, p, {"dikey": -komut, "donus": yon_tut(0.0, d), "ileri": hiz_tut(ileri, d) if ileri else 0.0}, DT)
    CIKTI.mkdir(parents=True, exist_ok=True)
    for tur, veri in (("egri", egri), ("ham", ham), ("girdi", girdi)):
        (CIKTI / f"{tur}_{ad}.json").write_text(json.dumps(veri), encoding="utf-8")
    h = [g for t, g, *_ in egri if t > 2]
    sonuc = {"oynama": max(h, default=0) - min(h, default=0), "kalan": sum(h[-50:]) / max(1, len(h[-50:])) - hedef, "carpti": carpti,
             "en_yakin": min(g for _, g, *_ in egri), "en_uzak": max(g for _, g, *_ in egri), "sure": egri[-1][0]}
    sonuc["ozet"] = (f"Araç {sonuc['sure']:.1f}. saniyede tabana çarptı" if carpti else
                     f"İrtifa: en az {min(h):.2f} m, en çok {max(h):.2f} m, sonda {hedef + sonuc['kalan']:.2f} m")
    satir[-1].setdefault("olay", sonuc["ozet"])
    (CIKTI / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s) + "\n" for s in satir), encoding="utf-8")
    return sonuc


def pid(ki=KI, kd=KD, hedef=HEDEF, dengede=False):
    k = IrtifaPID(KP, ki, kd)
    if dengede:                                   # araç denemeye dengede başlar: I, hafifliği zaten karşılıyor
        k.toplam = HAFIF * 9.81 / ITIS / ki
    return lambda d, irtifa: k.hesapla(hedef, irtifa)


def duz(ad, filtreli, balik=0, sure=14.0):
    """Düz zeminde 2 m irtifa tutma. İlk sürüm yalnız hataya bakar (P); "balik" denemesi son sürümle uçar."""
    k = pid(dengede=True) if balik else pid(0.0, 0.0)
    d = Durum(x=2.0, y=12.0, z=DIP - HEDEF - (0.0 if balik else -HAFIF * 9.81 / ITIS / KP))
    return uc(ad, d, sure, k, yanlis=0.0 if balik else 0.25, filtre=SonarFiltre() if filtreli else None, balik=balik)


def tepe_gec(ad, mod, hiz=0.5):
    """Tepeye doğru düz gider. derinlik: 4 m derinliği korur; irtifa: dipten 2 m yukarıda kalır."""
    d = Durum(x=12.0, y=12.0, z=DIP - HEDEF)
    if mod == "derinlik":
        return uc(ad, d, 40.0, lambda d, _: -derinlik_tut(4.0, d), tepe=TEPE, ileri=hiz, filtre=SonarFiltre(), kg=0.0, mod="DERİNLİK TUT")
    return uc(ad, d, 28.0, pid(dengede=True), tepe=TEPE, ileri=hiz, filtre=SonarFiltre(), yanlis=0.10)


def basamak(ad, ki=KI, sure=14.0):
    """1 metreden 2 metreye çıkış: hafif araçta hangi terim ne yapıyor?"""
    return uc(ad, Durum(x=2.0, y=12.0, z=DIP - 1.0), sure, pid(ki), filtre=SonarFiltre())


DENEME = {
    "ham": lambda: duz("ham", False), "suzulmus": lambda: duz("suzulmus", True),
    "derinlik": lambda: tepe_gec("derinlik", "derinlik"), "irtifa": lambda: tepe_gec("irtifa", "irtifa"),
    "pd": lambda: basamak("pd", 0.0), "pid": lambda: basamak("pid"), "balik": lambda: duz("balik", True, balik=3),
}

if __name__ == "__main__":
    for ad in sys.argv[1:] or DENEME:
        print(f"{ad}: {DENEME[ad]()['ozet']}")
