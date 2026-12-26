"""jetson.py'nin testleri: seri hattın ucunda kartın ve aracın Python'daki benzeri var."""
import math, random, sys, types

import pytest

import jetson
from ilk_dalis import kutle_farki
from kaptan import Kaptan
from kaybol import AKINTI, HAFIF, PUSULA_HATASI, gps
from tam_gorev import BASLA, DIP, DT, Durum, MERKEZ, adim
from telemetri import paketle
from test_tam_gorev import GeoGoz

IYI = jetson.PUSULA_IYI | jetson.DERINLIK_IYI | jetson.SONAR_IYI


def paket(t=0.0, **ek):
    return dict(sira=1, zaman_ms=int(t * 1000), x=0.0, y=0.0, irtifa=3.0, derinlik=3.0, yon=0.0, pil_mv=15000, durum=1, bayrak=IYI) | ek


class SahteSeri:
    """Kart gibi davranır: saniyede 16 paket yollar, gelen $K satırını sağlamasını denetleyip uygular."""
    son = None

    def __init__(self, *a, **k):
        self.d, self.r, self.i, self.yuzey, self.kontrol, self.kesik, self.yazilan = Durum(x=BASLA[0], y=BASLA[1], z=0.0, yaw=20.0), random.Random(3), 0, None, [0.0] * 4, 0, []
        self.p, self.ilk, self.goz, self.kopru = kutle_farki(HAFIF), None, GeoGoz((31.4, 19.3)), None; SahteSeri.son = self

    def write(self, veri):
        s = veri.decode(); self.yazilan.append(s); govde, hh = s[1:-1].split("*"); t = 0
        for c in govde.encode(): t ^= c
        assert s[0] == "$" and s[-1] == "\r" and int(hh, 16) == t
        self.kontrol = [int(v) / 100 for v in govde.split(",")[1:]]

    def read(self, n):
        il, _, don, hz = self.kontrol; d = self.d
        for _ in range(3):
            k = 0.0 if hz <= 0 else max(-1, min(1, 0.8 * (hz - d.z) - 0.6 * d.vz + 0.245))
            d = adim(d, self.p, dict(ileri=il, yan=0.0, donus=don, dikey=k), DT, AKINTI)
        self.d, self.i = d, self.i + 1; x = y = 0.0; b = IYI
        self.yuzey = (d.t if self.yuzey is None else self.yuzey) if d.z < 0.06 else None
        if self.yuzey is not None and self.i % 16 == 0:
            o = gps(d.t - self.yuzey, d, self.r)
            if o and o[2] >= 7 and o[3] <= 1.5: self.ilk = self.ilk or o[:2]; x, y, b = o[0] - self.ilk[0], o[1] - self.ilk[1], b | jetson.GPS_IYI | jetson.GPS_YENI
        if self.kopru and d.z > 3.5 and self.i % 3 == 0: self.kopru.goruntu(self.goz(d), self.goz.kare)
        p = paketle(paket(d.t, sira=self.i & 0xFFFF, x=x, y=y, irtifa=max(0, DIP - d.z), derinlik=max(0, d.z), yon=(d.yaw + PUSULA_HATASI) % 360, bayrak=b))
        ham, self.kesik = getattr(self, "artik", b"") + p, 0; n = self.r.randint(5, len(ham)); self.artik = ham[n:]; return ham[:n]      # hat paketleri rastgele yerden böler


def calistir(monkeypatch, *ek, cevap="evet"):
    monkeypatch.setitem(sys.modules, "serial", types.SimpleNamespace(Serial=SahteSeri)); monkeypatch.setattr("builtins.input", lambda *_: cevap)
    monkeypatch.setattr(jetson, "kamera_isi", lambda kopru, *_: setattr(SahteSeri.son, "kopru", kopru))
    monkeypatch.setattr(sys, "argv", ["jetson.py", "--port", "COM5", "--merkez", str(MERKEZ[0] - BASLA[0]), str(MERKEZ[1] - BASLA[1]), *ek]); jetson.main(); return SahteSeri.son


def test_jetson_programi_gorevi_bastan_sona_yapar(monkeypatch, capsys):
    s = calistir(monkeypatch); cikti = capsys.readouterr().out
    assert "Objeyi gördüm" in cikti and "BİTTİ" in cikti
    assert math.dist((s.d.x, s.d.y), BASLA) < 3 and s.yazilan[-3:] == [jetson.satir(0, 0, 0, 0)] * 3


def test_onay_verilmezse_motor_donmez(monkeypatch): assert calistir(monkeypatch, cevap="hayır").yazilan == []


@pytest.mark.parametrize("bayrak", [IYI | jetson.SU_VAR, IYI & ~jetson.PUSULA_IYI, IYI & ~jetson.DERINLIK_IYI, 0])
def test_su_girince_ya_da_algilayici_susunca_motorlari_birakir(bayrak):
    assert jetson.Kopru(Kaptan((10, 0))).paket(paket(bayrak=bayrak)) == jetson.satir(0, 0, 0, 0)


def test_satir_kartin_bekledigi_bicimde(): assert jetson.satir(0.6, 0, -0.12, 4.5) == "$K,60,0,-12,450*62\r"
