"""Simülasyon denemeleri: sapmış pusula aracı yanlış yere götürür, kalibrasyon düzeltir."""
import math

import deneme


def test_masada_dogru_aracta_otuz_derece_sapar():
    assert abs(deneme.sapma(74, (0.0, 0.0))) < 0.01
    gercek = deneme.gercek_yon(74, deneme.KAYMA)           # ekranda 74 yazarken aracın baktığı yer
    assert 29 < (gercek - 74) < 31


def test_sapma_yone_gore_degisir():
    s = [deneme.sapma(y, deneme.KAYMA) for y in range(0, 360, 5)]
    assert min(s) < -25 and max(s) > 25 and min(abs(v) for v in s) < 3


def test_kalibrasyonsuz_kareyi_iskalar_kalibrasyonlu_bulur():
    once, sonra = deneme.seyir("test_once", None), deneme.seyir("test_sonra", deneme.kalibre_et()[0])
    assert once["en_yakin"] > 8 and sonra["en_yakin"] < 1.0
    assert once["ekran_hatasi"] < 3                         # ekrana bakan biri sapmayı göremez


def test_tur_tam_daire_cizer():
    kayma, olcum = deneme.kalibre_et()
    assert math.dist(kayma, deneme.KAYMA) < 0.7 and len(olcum) > 100
