"""Suda: matris doğruysa araç yengeç gibi kayar; tek itici tersse döner."""
import kayma


def test_saga_kayar_burnu_donmez():
    s = kayma.DENEME["saga"]("test_saga")
    assert 2.6 < s["saga"] < 3.4
    assert abs(s["ileri"]) < 0.05 and abs(s["donus"]) < 1


def test_tek_ters_itici_araci_dondurur():
    s = kayma.DENEME["ters"]("test_ters")
    assert abs(s["donus"]) > 90


def test_kirpmak_yoldan_saptirir_olceklemek_saptirmaz():
    assert kayma.DENEME["kirp"]("test_kirp")["en_yakin"] > 0.6
    assert kayma.DENEME["olcekle"]("test_olcekle")["en_yakin"] < 0.2


def test_bir_itici_bozulunca_hala_yana_gidebilir():
    """Meydan okuma: arka sağ durdu; ön sol ve arka sol tek başına, yarım güçle kaydırır (ön sağ da durur)."""
    s = kayma.DENEME["uc_itici"]("test_uc")
    assert s["saga"] > 1.5 and abs(s["ileri"]) < 0.05 and abs(s["donus"]) < 1
