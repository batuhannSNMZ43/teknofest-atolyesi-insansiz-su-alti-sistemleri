"""Videoda gösterilmeyen ek testler (meydan okumanın cevabı burada)."""
import struct

from telemetri import DUZEN

SANIYEDE_PAKET = 20


def test_meydan_okuma_sira_kac_dakikada_doner():
    sira_bayt = struct.calcsize("<H")
    donus_sn = 2 ** (8 * sira_bayt) / SANIYEDE_PAKET
    assert donus_sn == 3276.8          # yaklaşık 54,6 dakika
    assert donus_sn > (3 + 10) * 60     # hazırlık + görev içinde dönmez


def test_kablodaki_bit_hizi():
    assert (struct.calcsize(DUZEN) + 2) * 8 * SANIYEDE_PAKET == 4480


def test_enlem_float32_adimi_kirk_santim():
    import numpy as np
    adim_derece = float(np.spacing(np.float32(38.4)))
    assert 0.4 < adim_derece * 111_320 < 0.45  # İzmir enlemi
