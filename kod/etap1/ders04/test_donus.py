"""Dönme modeli üzerinde: her terim söz verdiği işi yapıyor mu?"""
import pytest

import donus


def test_duz_cikarma_uzun_yoldan_doner():
    assert donus.dene("test_uzun", "uzun")["donulen"] > 320
    assert abs(donus.dene("test_kisa", "kisa")["donulen"]) < 40


def test_p_tek_basina_hedefi_asar():
    assert donus.dene("test_p", "p")["asma"] > 12


def test_d_asmayi_keser():
    assert donus.dene("test_pd", "pd")["asma"] < 3


def test_kablo_cekince_pd_hatada_kalir_pid_sifirlar():
    s = donus.dene("test_pd_kablo", "pd_kablo")
    assert 4 < abs(s["kalan"]) < 9
    s = donus.dene("test_pid_kablo", "pid_kablo")
    assert abs(s["kalan"]) < 1 and s["asma"] < 5


def test_hep_biriken_i_hedefin_otesine_savurur():
    assert donus.dene("test_savrulma", "pid_hep")["asma"] > 25


def test_takilinca_i_buyur_ve_arac_firlar():
    assert donus.dene("test_takildi", "takildi")["asma"] > 15


@pytest.mark.parametrize("bas", range(0, 360, 45))
def test_pid_nereden_baslarsa_baslasin_oturur(bas):
    s = donus.dene("test_bas", "pid_kablo", bas=bas)
    assert abs(s["kalan"]) < 1 and s["oturma"] < 8
