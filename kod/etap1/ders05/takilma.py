"""Geçen dersin meydan okuması: ipe takılan araç. Eski ve düzeltilmiş PID aynı denemede karşılaştırılır.

Kullanım:  python takilma.py          Çıktı: build/ders05/egri_<ad>.json, sim_takildi_<ad>.jsonl
"""
import importlib.util, json, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
sys.path.append(str(KOK / "kod" / "etap1" / "ders04"))


def _yukle(ad, yol):
    spec = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


_bizim = sys.modules.pop("kerteriz", None)
ESKI = _yukle("kerteriz", KOK / "kod" / "etap1" / "ders04" / "kerteriz.py")
sys.modules["kerteriz"] = ESKI                        # donus.py, Ders 4'ün dosyasını kullanır
import donus  # noqa: E402
YENI = _yukle("kerteriz_yeni", Path(__file__).resolve().parent / "kerteriz.py")
sys.modules.pop("kerteriz")
if _bizim:
    sys.modules["kerteriz"] = _bizim
CIKTI = KOK / "build" / "ders05"


def dene(ad, bas=None):
    sinif = ESKI.PID if "eski" in ad else YENI.PID
    sahne = "pid_kablo" if "kablo" in ad else "takildi"
    _, bas0, hedef, kablo, sure = donus.DENEME[sahne]
    eski_cikti, yedek = donus.CIKTI, donus.DENEME[sahne]
    donus.CIKTI, donus.DENEME[sahne] = CIKTI, (lambda: sinif(donus.KP, donus.KI, donus.KD), bas0, hedef, kablo, sure)
    try:
        return donus.dene(f"takildi_{ad}", sahne, bas=bas)
    finally:
        donus.CIKTI, donus.DENEME[sahne] = eski_cikti, yedek


if __name__ == "__main__":
    for ad, yazi in (("eski", "Eski kod"), ("yeni", "Yeni kod")):
        s = dene(ad)
        print(f"{yazi}: hedefi aşma {s['asma']:.1f}°, kalan hata {abs(s['kalan']):.1f}°")
