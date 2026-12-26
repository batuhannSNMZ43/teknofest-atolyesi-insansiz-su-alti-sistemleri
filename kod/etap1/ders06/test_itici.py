import math

import pytest

from itici import YATAY, dagit, kirp, olcekle


def test_yengec_hangi_iticiler():
    assert dagit(0, 1, 0) == [1, -1, -1, 1]             # ön sol ve arka sağ ileri, diğer ikisi geri


def test_matris_gercek_yerlesimden_geliyor():
    """45 derece açılı iticilerin itiş yönü ve kolu, matristeki işaretleri vermeli (x ileri, y sağ, dönüş sağa artı)."""
    yer = {"ön sol": (0.25, -0.2), "ön sağ": (0.25, 0.2), "arka sol": (-0.25, -0.2), "arka sağ": (-0.25, 0.2)}
    aci = {"ön sol": 45, "ön sağ": -45, "arka sol": -45, "arka sağ": 45}
    for ad, (x, y) in yer.items():
        fx, fy = math.cos(math.radians(aci[ad])), math.sin(math.radians(aci[ad]))
        isaret = tuple(int(math.copysign(1, v)) for v in (fx, fy, x * fy - y * fx))
        assert isaret == YATAY[ad], ad


@pytest.mark.parametrize("komut", [(1, 0, 0), (0, 1, 0), (0, 0, 1), (0.3, -0.5, 0.2)])
def test_komut_geri_bulunur(komut):
    m = dagit(*komut)
    assert [sum(k[i] * v for k, v in zip(YATAY.values(), m)) / 4 for i in range(3)] == pytest.approx(komut)


def test_olceklemek_orani_korur_kirpmak_bozar():
    m = dagit(1.0, 0.4, 0)
    assert max(m) == pytest.approx(1.4)
    o, k = olcekle(m), kirp(m)
    assert max(o) == pytest.approx(1.0) and o[0] / o[1] == pytest.approx(m[0] / m[1])
    assert k[0] / k[1] != pytest.approx(m[0] / m[1])


def test_sinir_icindeki_komut_degismez():
    m = dagit(0.5, 0.2, 0.1)
    assert olcekle(m) == m == kirp(m)
