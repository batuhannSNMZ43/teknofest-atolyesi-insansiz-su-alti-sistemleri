"""Harita hesabı, görev düğmeleri, komuta ekranı ve araçla birlikte çalışma."""
import math, os, sys
from pathlib import Path
import pytest
import harita
from gorev import Gorev
from arac_gorev import Arac


def test_enlem_boylam_metre():
    assert harita.mesafe((38.4, 27.0), (38.4003, 27.0)) == pytest.approx(33.4, abs=0.05)
    assert harita.mesafe((38.4, 27.0), (38.4, 27.0003)) == pytest.approx(26.2, abs=0.05)
    assert harita.mesafe((38.4, 27.0), (38.4, 27.0001)) == pytest.approx(8.7, abs=0.05)
    assert harita.metreye(*harita.dereceye(18, 28)) == pytest.approx((18, 28), abs=1e-6)


def test_kucuk_sahada_duz_hesap_kure_hesabina_uyar():
    r = 111_320 * 180 / math.pi; a, b = (38.4, 27.0), (38.4015, 27.0012)
    f = [math.radians(v) for v in (*a, *b)]
    h = math.sin((f[2] - f[0]) / 2) ** 2 + math.cos(f[0]) * math.cos(f[2]) * math.sin((f[3] - f[1]) / 2) ** 2
    assert harita.mesafe(a, b) == pytest.approx(2 * r * math.asin(math.sqrt(h)), abs=0.05)


def test_kuzey_ekranda_yukarida_ve_gidis_donus_ayni():
    g = harita.Gorunum(46, -9, 14)
    assert g.piksele(20, 0)[1] < g.piksele(10, 0)[1] and g.metreden(*g.piksele(18, 28)) == pytest.approx((18, 28))


def test_ters_yazilan_koordinat_reddedilir():
    assert harita.nokta_oku("38.40016, 27.00032") == (38.40016, 27.00032)
    for kotu in ("27.00032, 38.40016", "38.41, 27.0", "elma"):
        with pytest.raises(ValueError): harita.nokta_oku(kotu)


def test_durum_aracin_cevabiyla_degisir():
    giden = []; g = Gorev(giden.append)
    with pytest.raises(ValueError): g.baslat([(0, 0), (1, 1)])
    assert giden == [] and g.durum == "HAZIR"
    g.baslat([(0, 0), (1, 1), (2, 2)]); assert g.durum == "CEVAP BEKLENİYOR"
    g.cevap({"durum": "GÖREVDE"}); assert g.durum == "GÖREVDE"


def _kos(rota, iptal=None):
    a = Arac(); a.al({"tur": "BAŞLAT", "rota": rota}); gecti = set()
    while a.d.t < 200 and a.durum == "GÖREVDE":
        a.ilerle(); gecti |= {i for i, n in enumerate(rota) if math.dist(n, (a.d.x, a.d.y)) < 1}
        if iptal and a.d.t > iptal: a.al({"tur": "İPTAL"})
    for _ in range(900): a.ilerle()
    return a, gecti


def test_arac_butun_noktalardan_gecer():
    a, gecti = _kos([(18, 5), (28, 18), (18, 28)])
    assert a.durum == "GÖREV TAMAM" and gecti == {0, 1, 2}


def test_iptal_motorlari_keser_ve_arac_yuzer():
    a, _ = _kos([(18, 5), (28, 18), (18, 28)], iptal=30)
    assert a.durum == "İPTAL EDİLDİ" and a.itki == {"ileri": 0, "donus": 0, "dikey": 0} and a.d.z < 0.05


def test_kosinus_unutulursa_arac_yedi_bucuk_metre_sapar():
    enlem, boylam = harita.dereceye(18, 28)
    assert (boylam - harita.BOYLAM0) * harita.DERECE - 28 == pytest.approx(7.7, abs=0.1)


def test_gecen_dersin_sorusu():
    from cevap import bildirir
    assert [bildirir(*k) for k in ((5, 0.4), (10, 0.4), (5, 0.8))] == [(2, False), (4, True), (4, True)]


def test_ekran_tikla_yaz_baslat():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    from komuta import Ekran
    giden = []; e = Ekran(giden.append); e.resize(930, 800)
    e.basla(); assert "3 nokta" in e.uyari.text() and giden == []
    e.tikla(18, 5); e.tikla(28, 18); e.giris.setText("27.0, 38.4"); e.yazili_ekle()
    assert len(e.rota) == 2 and "dışında" in e.uyari.text()
    e.giris.setText("38.40016, 27.00032"); e.yazili_ekle(); e.baslat.click()
    assert len(giden) == 1 and giden[0]["rota"][0] == pytest.approx((18, 5)) and e.durum.text() == "CEVAP BEKLENİYOR" and not e.baslat.isEnabled()
    e.cevap({"durum": "GÖREVDE"}); e.iptal.click(); assert giden[-1] == {"tur": "İPTAL"}
