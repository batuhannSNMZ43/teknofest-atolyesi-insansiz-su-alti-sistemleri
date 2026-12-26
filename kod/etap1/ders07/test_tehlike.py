"""Ders 7: titreyen komut hattı, pil gerilimi ve su kaçağı."""
import pytest
import tehlike
from guvenlik import Pil, karar


def test_kisa_cokus_pili_zayif_saymaz():
    p = Pil(esik=13.2, sabir=3.0)
    assert not p.zayif(12.4, 5.0) and not p.zayif(12.6, 5.8)
    assert not p.zayif(13.5, 6.0)
    assert not p.zayif(12.9, 6.1) and not p.zayif(12.9, 9.0)
    assert p.zayif(12.9, 9.1)


def test_su_her_seyden_once_gelir():
    assert karar(kacak=True, pil_zayif=True, komut_var=False) == "YÜZEYE ÇIK"
    assert karar(False, True, False) == "MOTORLARI KES"
    assert karar(False, True, True) == "GÖREVİ BİTİR"
    assert karar(False, False, True) == "GÖREVE DEVAM"


@pytest.fixture(scope="module")
def s(tmp_path_factory):
    d = tmp_path_factory.mktemp("kayit")
    return {ad: tehlike.dene(ad, d) for ad in tehlike.YAZI}


def test_kisa_bekci_durup_durup_kalkar(s):
    assert s["kisa"]["kesinti"] >= 5 and s["uygun"]["kesinti"] == 0
    assert s["kisa"]["yol"] < s["uygun"]["yol"] - 1


def test_sensorsuz_arac_batar_sensorlu_arac_yuzeye_cikar(s):
    assert "dip" in s["kacak_yok"] and "yuzey" not in s["kacak_yok"]
    assert s["kacak"]["yuzey"] < 4 + s["kacak_yok"]["agir"]


def test_kalkis_cokusu_gorevi_yalniz_sabirsiz_kodda_bitirir(s):
    assert s["pil_ani"]["volt_en_az"] < 13.2
    assert "karar" in s["pil_ani"] and "karar" not in s["pil_sabir"]
