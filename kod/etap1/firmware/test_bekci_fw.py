"""Emülatördeki STM32: komut kesilince durur, donunca kendini yeniden başlatır, su görünce iticiyi keser."""
from kart_bekci import dene


def test_jetson_susunca_yarim_saniyede_durur():
    (_, a, d0), (_, b, d1), (t, c, d2) = dene("sus")
    assert (a, b, c) == ("acildi", "surus", "dur") and (d0, d1, d2) == (1500, 1740, 1500)
    assert 1590 <= t <= 1615                       # son komut 1100. ms'de geldi


def test_program_donunca_kart_yeniden_acilir():
    olay = [o for _, o, _ in dene("don")]
    assert olay == ["acildi", "surus", "acildi", "surus"]


def test_su_gelince_komut_surse_de_itici_durur():
    olay = dene("su")
    assert [o for _, o, _ in olay] == ["acildi", "surus", "su", "dur"] and olay[-1][2] == 1500
