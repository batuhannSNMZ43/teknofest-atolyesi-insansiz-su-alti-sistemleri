import math
import pytest
import birlesim, prova
from arac_gorev import DT, HAFIF, Durum, adim, kutle_farki
from birlesim import Dikey, Iz, eksikler
from hatalar13 import IKI_SURUCU
HAZIR = dict(veri_yasi=0.2, isik=1, pil_v=16.4, iz=True, kayit=True)


def oturdugu_derinlik(sinif):
    d, p, k = Durum(z=3.0), kutle_farki(HAFIF), sinif()
    k.sec("İRTİFA", 3.0); k.sec("DERİNLİK", 4.5)
    for _ in range(int(25 / DT)):
        d = adim(d, p, {"dikey": max(-1, min(1, k.komut(d, 6.0) - HAFIF * 9.81 / p.itici_max))}, DT)
    return d.z


def test_son_secilen_mod_gecerli():
    assert oturdugu_derinlik(Dikey) == pytest.approx(4.5, abs=0.1)


def test_iki_surucu_ortada_kalir():
    assert oturdugu_derinlik(prova.surum(IKI_SURUCU)["Dikey"]) == pytest.approx(3.75, abs=0.1)


def test_kapaliyken_komut_yok():
    assert Dikey().komut(Durum(z=3.0), 6.0) == 0


def test_eksik_yoksa_hazir():
    assert eksikler(HAZIR) == []


@pytest.mark.parametrize("degis, ad", [({"isik": 0}, "ışık açık"), ({"kayit": False}, "ekran kaydı açık"), ({"veri_yasi": 3}, "veri geliyor"), ({"pil_v": 14.8}, "pil dolu"), ({"iz": False}, "seyir izi açık")])
def test_eksigi_adiyla_soyler(degis, ad):
    assert eksikler({**HAZIR, **degis}) == [ad]


def test_iz_boslukta_ayrilir():
    iz = Iz()
    for t in (0, 0.2, 0.4, 3.4, 3.6): iz.ekle(t, 0, t)
    assert [len(p) for p in iz.parcalar] == [3, 2]


def test_ilk_prova_bes_dakikayi_asar_ikincisi_asmaz():
    ilk, son = (prova.sur(a)[2][-1] for a in ("ilk", "son"))
    assert ilk[0] == son[0] == "GÖREV TAMAM" and ilk[1] > 300 > son[1]
