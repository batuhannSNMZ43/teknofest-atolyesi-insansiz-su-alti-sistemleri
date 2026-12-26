import kayit
from arac import Durum
from sensorler import Sensorler


def test_ayni_tohum_ayni_okuma():
    d = Durum(z=3.0, yaw=40.0)
    a = [Sensorler(7).oku(d, 2.0) for _ in range(1)][0]
    s1, s2 = Sensorler(7), Sensorler(7)
    assert [s1.oku(d, 2.0) for _ in range(5)] == [s2.oku(d, 2.0) for _ in range(5)]
    assert set(a) >= {"derinlik_m", "irtifa_m", "yon_derece", "ivme", "donus_hizi"}


def test_pusula_motor_akimiyla_sapar():
    d = Durum(z=3.0, yaw=40.0)
    s = Sensorler(1); s.pusula_sapma = 2.0
    ort = sum(s.oku(d, 5.0)["yon_derece"] for _ in range(200)) / 200
    assert abs(ort - 50.0) < 0.5


def test_derinlik_ve_irtifa():
    s = Sensorler(3, dip_derinligi=8.0)
    o = [s.oku(Durum(z=3.0), 0.0) for _ in range(200)]
    assert abs(sum(x["derinlik_m"] for x in o) / 200 - 3.0) < 0.01
    irt = sorted(x["irtifa_m"] for x in o)
    assert abs(irt[100] - 5.0) < 0.05  # medyan: sıçramalar ortalamayı bozmasın


def test_ornekle_sinirlar(tmp_path):
    satirlar = [{"t": 0.0, "a": 1}, {"t": 1.0, "a": 2}, {"t": 2.0, "a": 3}]
    yol = tmp_path / "k.jsonl"
    kayit.yaz(yol, satirlar)
    s = kayit.oku(yol)
    assert s == satirlar
    assert kayit.ornekle(s, -1)["a"] == 1
    assert kayit.ornekle(s, 1.5)["a"] == 2
    assert kayit.ornekle(s, 1e9)["a"] == 3


def test_dipte_irtifa_eksi_olmaz():
    from arac import Durum
    s = Sensorler(3, dip_derinligi=6.0)
    assert min(s.oku(Durum(z=6.0), 0.0)["irtifa_m"] for _ in range(300)) >= 0.0
