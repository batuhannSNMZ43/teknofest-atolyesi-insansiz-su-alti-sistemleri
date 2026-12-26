"""Tam zincir: Renode'daki STM32 → kablo → Jetson çözücü. (İlk çalıştırma birkaç dakika sürer, sonra önbellekten.)"""
import json
import canli as C


def _kayit(ad):
    C.SENARYO[ad]()
    return [json.loads(s) for s in (C.CIKTI / f"sim_{ad}.jsonl").read_text(encoding="utf-8").splitlines()]


def test_tx_tx_hic_paket_yok():
    assert all(s["kk"]["paket"] == 0 for s in _kayit("tx_tx"))


def test_crcsiz_bozuk_derinligi_kiyiya_tasir():
    k = _kayit("crcsiz")
    assert max(s["kk"].get("derinlik_m", 0) for s in k) > 100
    assert k[-1]["kk"]["atilan"] == 0


def test_crcli_bozuklari_atar_dogrulari_gecirir():
    k = _kayit("crcli")
    assert max(s["kk"].get("derinlik_m", 0) for s in k) < 6
    assert k[-1]["kk"]["atilan"] >= 1
    assert k[-1]["kk"]["paket"] >= 250


def test_sensor_adimlari_elli_ms():
    yol = C.arac_yolu()
    assert abs(len(C.sensor_adimlari(yol)) - C.SURE / C.PAKET_SN) <= 1
