"""Kaybolma denemeleri: ekranda söylenen sayılar buradan gelir."""
import pytest
from kaybol import agir, sur


def test_agir_arac_dibe_oturur(tmp_path):
    assert 9 < agir(tmp_path)["sonra"] < 13


def test_radyan_hatasi_yirmi_metrede_on_metreden_fazla_saptirir(tmp_path):
    assert sur("radyan", tmp_path)["son_hata"] > 10
    assert sur("duz", tmp_path)["varis_hata"]["Kare 1"] < 3


def test_gps_olmadan_hata_birikir(tmp_path):
    h = list(sur("kor", tmp_path)["varis_hata"].values())
    assert h[0] < h[1] < h[2] and h[2] > 8


def test_ilk_olcum_hatayi_buyutur(tmp_path):
    _, once, sonra, _ = sur("ilk", tmp_path)["duzelt"][0]
    assert sonra > once


@pytest.mark.parametrize("ad", ["sabirli", "akinti"])
def test_sabirli_duzeltme_butceye_sigar(ad, tmp_path):
    s = sur(ad, tmp_path)
    assert all(b < 2 and b < 2 for _, a, b, _ in s["duzelt"]) and s["cikis"] <= 5 and s["yuzey_sn"] <= 60


def test_akintiyi_ogrenince_varis_hatasi_kuculur(tmp_path):
    assert sur("akinti", tmp_path)["varis_hata"]["Varış"] < 0.5 * sur("sabirli", tmp_path)["varis_hata"]["Varış"]
