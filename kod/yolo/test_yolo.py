import numpy as np
import pytest

import egit
from tespit_et import KLASOR, Tespit


class SahteAg:
    """Çıktısını bizim yazdığımız ağ: çözme kodunu üç sınıfla sınar."""
    def __init__(self, cikti): self.cikti = cikti
    def run(self, *_): return [self.cikti[None]]


def hazir(cikti, siniflar=None):
    t = Tespit.__new__(Tespit); t.guven, t.siniflar, t.pt, t.giris, t.boy = 0.5, siniflar, None, "g", [640, 640]
    t.adlar, t.ag = {0: "gemi", 1: "insan", 2: "duba"}, SahteAg(np.array(cikti, np.float32)); return t


KARE = np.zeros((360, 1280, 3), np.uint8)            # 1280x360 -> 640x180, üstte 230 piksel dolgu
ADAY = [[320, 320, 100, 40, .1, .9, .0], [322, 321, 100, 40, .1, .8, .0], [100, 280, 50, 30, .0, .0, .7], [500, 300, 50, 30, .4, .1, .2]]


def test_cok_sinifli_model_ve_ayni_nesneye_tek_cerceve():
    b = hazir(np.array(ADAY).T).bul(KARE)
    assert [x[0] for x in b] == ["insan", "duba"] and b[0][2] == pytest.approx((540, 140, 200, 80))


def test_yalniz_istenen_sinif(): assert [x[0] for x in hazir(np.array(ADAY).T, ["duba"]).bul(KARE)] == ["duba"]


def test_yeni_model_bicimi():
    b = hazir([[270, 300, 370, 340, .9, 1], [0, 0, 5, 5, .1, 0]]).bul(KARE); assert len(b) == 1 and b[0][0] == "insan" and b[0][2] == pytest.approx((540, 140, 200, 80))


def test_bos_kare(): assert Tespit(KLASOR / "modeller" / "obje.onnx").bul(np.zeros((360, 640, 3), np.uint8)) == []


def test_olmayan_model_ve_sinif_acikca_soylenir():
    with pytest.raises(SystemExit, match="Model bulunamadı"): Tespit("yok.onnx")
    with pytest.raises(SystemExit, match="Modeldeki sınıflar: obje"): Tespit(KLASOR / "modeller" / "obje.onnx", siniflar=["kedi"])


def test_egitimden_once_veri_hatalari_bulunur(tmp_path):
    for b in ("egitim", "dogrulama"):
        for k in ("images", "labels"): (tmp_path / "veri" / b / k).mkdir(parents=True)
        (tmp_path / "veri" / b / "images" / "a.jpg").write_bytes(b"x")
    y = tmp_path / "veri.yaml"; y.write_text("path: veri\ntrain: egitim/images\nval: dogrulama/images\nnames: {0: gemi}\n", encoding="utf-8")
    assert all("hiç etiket yok" in h for h in egit.denetle(y)) and len(egit.denetle(y)) == 2
    (tmp_path / "veri/egitim/labels/a.txt").write_text("0 .5 .5 .2 .2\n"); (tmp_path / "veri/dogrulama/labels/a.txt").write_text("1 .5 .5 220 .2\n")
    h = egit.denetle(y); assert len(h) == 2 and "sınıf 1" in h[0] and "0 ile 1" in h[1]
    (tmp_path / "veri/dogrulama/labels/a.txt").write_text(""); assert egit.denetle(y) == []
