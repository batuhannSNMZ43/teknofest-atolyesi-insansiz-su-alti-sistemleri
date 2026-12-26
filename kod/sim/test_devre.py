import json
from pathlib import Path

import pytest

KLASOR = Path(__file__).parent


@pytest.fixture(params=["devre.json", "devre_irtifa.json", "devre_iticiler.json"])
def D(request):
    return json.loads((KLASOR / request.param).read_text(encoding="utf-8"))


def test_kablo_uclari_tanimli(D):
    PIN = {f'{k["id"]}.{p["ad"]}' for k in D["kartlar"] for p in k["pinler"]}
    eksik = [(c["id"], u) for c in D["kablolar"] for u in (c["a"], c["b"]) if u not in PIN]
    assert not eksik


def test_uart_capraz(D):
    for c in D["kablolar"]:
        if c["tur"] == "uart":
            a, b = c["a"].upper(), c["b"].upper()
            assert ("TX" in a and "RX" in b) or ("RX" in a and "TX" in b), c["id"]


def test_toprak_ortak(D):
    veri = {"uart", "i2c", "pwm"}
    ciftler = {frozenset((c["a"].split(".")[0], c["b"].split(".")[0])) for c in D["kablolar"] if c["tur"] in veri}
    toprak = {frozenset((c["a"].split(".")[0], c["b"].split(".")[0])) for c in D["kablolar"] if c["tur"] == "toprak"}
    assert ciftler <= toprak


def test_her_kartin_kaynagi_var(D):
    assert all(k.get("kaynak") for k in D["kartlar"])
