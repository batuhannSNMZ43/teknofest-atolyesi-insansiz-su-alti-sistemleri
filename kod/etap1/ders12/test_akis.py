"""Canlı veri: gerçek soketle okuma, iz, kare bildirimi, kamera; ekranın düzgün ve hatalı sürümleri."""
import json, math, socket, sys
import pytest
import yollar
from akis import Alici, Iz, Kamera, KareBekcisi
from surus import KARELER, SURUS, Surus
from telemetri import paketle, coz


def _p(x=1.0, y=2.0, durum=1): return dict(sira=1, zaman_ms=5, x=x, y=y, irtifa=2.0, derinlik=4.0, yon=90.0, pil_mv=15800, durum=durum, bayrak=1)


@pytest.fixture
def hat():
    al, ver = (socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(2)); al.bind(("127.0.0.1", 0)); yield al, lambda b: ver.sendto(b, al.getsockname()); al.close(); ver.close()


def test_paket_yokken_beklemez(hat):
    assert Alici(hat[0]).oku() == []


def test_birikenlerin_hepsini_okur_bozugu_atar(hat):
    a = Alici(hat[0]); b = bytearray(paketle(_p())); b[12] ^= 1
    for q in (paketle(_p(1)), bytes(b), paketle(_p(3))): hat[1](q)
    import time; time.sleep(0.05); assert [t["x"] for t in a.oku()] == [1, 3] and a.oku() == []


def test_iz_varista_durur():
    i = Iz(); i.ekle(0, 0); i.ekle(1, 1); i.bitir(); i.ekle(9, 9); assert i.noktalar == [(0, 0), (1, 1)] and i.varis == (1, 1)


def test_kareye_bir_kez_girer_kenarda_titremez():
    b = KareBekcisi([(0, 0)]); assert [b.bak(x, 0) for x in (3, 1.9, 2.1, 1.9, 0)] == [None, "1. kareye girdi", None, None, None]
    assert b.bak(2.6, 0) is None and b.bak(1, 0) == "1. kareye girdi"


def test_kamera_yalniz_en_yeniyi_verir():
    k = Kamera(); [k.geldi(i) for i in range(5)]; assert k.al() == 4 and k.al() is None


def test_surus_iki_kareye_girer_ve_varir():
    sat, pak = SURUS["gorev"](); assert sat[-1]["kk"]["mod"] == "GÖREV TAMAM" and all(coz(p) for p in pak)
    for kx, ky in KARELER: assert any(max(abs(s["durum"]["x"] - kx), abs(s["durum"]["y"] - ky)) < 1.5 for s in sat)


def test_ekran_paketi_gosterir_ve_basilan_dugmeyi_yollar(hat, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    from ekran import Ekran, harita
    import time
    giden = []; e = Ekran(hat[0], giden.append, KARELER); e.rota = [harita.dereceye(i, i) for i in range(3)]; e.baslat.click(); assert giden[0]["tur"] == "BAŞLAT"
    hat[1](paketle(_p(12, 26))); time.sleep(0.05); e.tik(1.0)
    assert e.der.text() == "4,0 m" and e.durum.text() == "GÖREVDE" and "1. kareye girdi" in [e.olay.item(i).text() for i in range(e.olay.count())]
    e.tik(4.0); assert e.veri.text() == "VERİ YOK · 3 sn"; e.iptal.click(); assert giden[-1] == {"tur": "İPTAL"}
