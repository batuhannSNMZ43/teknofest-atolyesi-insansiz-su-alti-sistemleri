import json
import pytest
import ilk_dalis as D


def _son(ad):
    D.SENARYO[ad]()
    return [json.loads(s) for s in (D.CIKTI / f"sim_{ad}.jsonl").read_text(encoding="utf-8").splitlines()]


def test_agir_arac_dibe_oturur():
    assert _son("batar")[-1]["durum"]["z"] == pytest.approx(D.DIP)


def test_hafif_arac_yuzeyde_kalir():
    assert _son("yuzer")[-1]["durum"]["z"] == 0.0


def test_isik_kapali_kalirsa_hic_acilmaz():
    assert not any(s["isik"] for s in _son("karanlik"))


def test_ayni_tohum_ayni_kayit():
    assert _son("aydinlik") == _son("aydinlik")


def test_rota_butun_noktalara_varir():
    kayit = _son("rota")
    olaylar = [s.get("olay", "") for s in kayit]
    assert sum("varıldı" in o for o in olaylar) == 3
    assert sum("yüzeye çıkıldı" in o for o in olaylar) == 3   # iki karede ve varışta
    assert kayit[-1]["durum"]["z"] < 0.05
    assert kayit[-1]["t"] < 600                               # görev süresinde biter
