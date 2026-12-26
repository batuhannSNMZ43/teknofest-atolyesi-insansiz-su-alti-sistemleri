"""Kare testi, görev durumları, sıra ve bütün görevin simülasyonu."""
import json, math
import pytest
from gorev import Gorev, karede, yakinda
from gorev_sur import cikis, sur, takil, yuzde10
from sira_bul import yollar


def test_iki_bucuk_metre_yone_gore_degisir():
    k = 2.5 / math.sqrt(2)
    assert not karede(0, 2.5, (0, 0)) and karede(k, k, (0, 0))


def test_durumlar_sirayla_ilerler():
    g = Gorev([("Kare 1", (10, 0), karede), ("Varış", (0, 0), yakinda)])
    gorulen = []
    for olcum in [(0, 0, 0, False), (0, 0, 3, False), (9.8, 0, 3, False), (9.8, 0, 1.0, False), (9.8, 0, 0.05, False), (9.8, 0, 0.0, True)]:
        g.adim(*olcum); gorulen.append(g.durum)
    assert gorulen == ["DAL", "GİT", "ÇIK", "ÇIK", "BAK", "DAL"] and g.no == 1


def test_karenin_disindaysa_ayni_durak_yeniden_denenir():
    g = Gorev([("Kare 1", (10, 0), karede)]); g.durum = "BAK"
    g.adim(13, 0, 0, True)
    assert (g.no, g.durum) == (0, "DAL")


def test_dar_sinir_dondurur(tmp_path):
    s = sur("don", tmp_path)
    assert s["tur"] > 3 and s["cikis"] == 0


def test_saatle_cikis_su_altinda_kalir(tmp_path):
    z = sur("sure", tmp_path)["ziyaret"][0]
    assert z["sayildi"] and z["derinlik"] > 0.5 and not z["gercek"]
    z = sur("iyi", tmp_path)["ziyaret"][0]
    assert z["sayildi"] and z["gercek"]


def test_takilan_arac_goreve_son_verip_yuzer(tmp_path):
    s = takil(tmp_path)
    assert s["iptal"] == pytest.approx(90, abs=0.1) and s["uzak"] > 5 and s["derinlik"] < 0.05


def test_butun_gorev_kurallara_sigar(tmp_path):
    s = sur("tam", tmp_path)
    assert s["bitti"] and s["cikis"] <= 5 and s["yuzey_sn"] <= 60 and s["sure"] < 600
    assert [(z["durak"], z["sayildi"]) for z in s["ziyaret"]] == [("Kare 1", False), ("Kare 1", True), ("Kare 2", True), ("Varış", True)]
    assert all(z["gercek"] for z in s["ziyaret"] if z["sayildi"])          # kendi hesabı değil, gerçek yeri de içeride
    assert json.loads((tmp_path / "sim_tam.jsonl").read_text(encoding="utf-8").splitlines()[-1])["kk"]["mod"] == "GÖREV TAMAM"


def test_gecen_dersin_ve_bu_dersin_sorusu(tmp_path):
    assert yuzde10()[1] == pytest.approx(4.55, abs=0.01)
    assert (cikis("kenar", tmp_path), cikis("kose", tmp_path)) == (False, True)
    y = yollar((0, 0), {"Kare 1": (10, 30), "Kare 2": (25, 10)}, (0, 5))
    assert list(y)[0] == ("Kare 2", "Kare 1") and round(list(y.values())[1] - list(y.values())[0], 1) == 3.3
