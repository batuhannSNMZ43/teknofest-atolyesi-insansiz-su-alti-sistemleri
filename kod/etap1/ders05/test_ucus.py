"""Simülasyondaki uçuşlar: hata gerçekten oluyor mu, çözüm gerçekten çözüyor mu?"""
import ucus


def test_ham_sonar_araci_ziplatir_filtre_sakinlestirir():
    ham = ucus.duz("test_ham", filtreli=False)
    suz = ucus.duz("test_suz", filtreli=True)
    assert ham["oynama"] > 0.35 and suz["oynama"] < 0.12


def test_derinlik_tutan_arac_tepeye_carpar():
    assert ucus.tepe_gec("test_derinlik", "derinlik")["carpti"]


def test_irtifa_tutan_arac_tepeyi_asar():
    s = ucus.tepe_gec("test_irtifa", "irtifa")
    assert not s["carpti"]
    assert 1.4 < s["en_yakin"] and s["en_uzak"] < 2.7


def test_hafif_arac_pd_ile_yukarida_kalir_pid_oturur():
    pd = ucus.basamak("test_pd", ki=0.0)
    pid = ucus.basamak("test_pid")
    assert pd["kalan"] > 0.12 and abs(pid["kalan"]) < 0.04


def test_balik_surusu_medyani_aldatir():
    """Meydan okuma: beş ölçümün üçü yanlışsa medyan da yanlış olur (Ders 7'de düzeltilecek)."""
    assert ucus.duz("test_balik", filtreli=True, balik=3)["oynama"] > 0.2 > ucus.duz("test_balik2", filtreli=True, balik=2)["oynama"]
