"""Aracın beyni: görevi baştan sona kendisi yürütür.

Kaptan yalnızca algılayıcıları görür: derinlik, irtifa, yön, hız, kamera ve (yüzeydeyken) GPS.
Gerçek yerini ve objenin yerini bilmez. Simülasyondaki de gerçek araçtaki de aynı koddur;
değişen yalnızca Olcum'u dolduran ve itki sözlüğünü motorlara veren taraftır.
"""
import math
from dataclasses import dataclass, field
from statistics import median

import yollar14  # noqa: F401
from konum import AkintiliHesap, GpsBekle
from tespit import KAMERA_ACISI, Kararli, haritaya

SEYIR, DURUS = 4.5, 2.0          # seyir derinliği (m), objeye en çok bu kadar yaklaş (m)
KAMERA_YUKARI = 0.04             # kamera, aracın ortasından 4 cm yukarıda
MENZIL = 6.0                     # bundan uzaktaki çerçevelere güvenme (model bu uzaklığa kadar eğitildi)
YETER_BAKIS = 15                 # objenin yerini kaç ölçümle kesinleştiririz


@dataclass
class Olcum:
    """Bir andaki bütün algılayıcı değerleri."""
    t: float                     # saniye
    derinlik: float              # basınç algılayıcısı, m
    irtifa: float                # sonar, m
    yon: float                   # pusula, derece
    hiz: float                   # suya göre ileri hız, m/s
    gps: tuple = None            # (x, y, uydu, hdop); yalnızca yüzeyde ve saniyede bir gelir
    kutular: list = None         # model çıktısı [([x, y, en, boy], güven)]; kare yoksa None
    kare: tuple = (640, 360)     # görüntünün eni ve boyu


def aci_farki(a, b):
    return (a - b + 180) % 360 - 180


def sinirla(v, u=1.0):
    return max(-u, min(u, v))


def arama_yolu(merkez, yari, aralik=3.5):
    """Bölgeyi çim biçer gibi tarayan noktalar."""
    (x, y), noktalar, sagdan = merkez, [], False
    kac = math.ceil(2 * yari / aralik)
    for i in range(kac):
        serit = y - yari + (i + 0.5) * 2 * yari / kac
        uclar = [(x - yari, serit), (x + yari, serit)]
        noktalar += uclar[::-1] if sagdan else uclar
        sagdan = not sagdan
    return noktalar


@dataclass
class Kaptan:
    merkez: tuple                # aranacak bölgenin ortası
    yari: float = 5.0            # bölgenin yarı eni
    durum: str = "GPS"
    olaylar: list = field(default_factory=list)

    def __post_init__(self):
        self.hesap, self.basla, self.obje = None, None, None
        self.yol, self.no = arama_yolu(self.merkez, self.yari), 0
        self.bekle, self.kararli = GpsBekle(), Kararli()
        self.goreli, self.son_gorus, self.bakislar = None, -99.0, []
        self.son_t, self.yuzey_sn, self.cikis, self.sonra = None, 0.0, 0, "ARA"

    # ---------------------------------------------------------------- her adımda çağrılır
    def adim(self, o: Olcum):
        """Ölçümü alır, motor komutlarını döndürür (her biri -1 ile 1 arasında)."""
        dt = 0.0 if self.son_t is None else o.t - self.son_t
        self.son_t = o.t
        if self.hesap:
            self.hesap.adim(o.hiz, o.yon, dt)            # GPS yokken yerini kendisi hesaplar
        if o.derinlik < 0.06:
            self.yuzey_sn += dt
        if o.kutular is not None:
            self.bak(o)
        return getattr(self, "_" + self.ISLER[self.durum])(o)

    ISLER = {"GPS": "gps", "AKINTI": "akinti", "ARA": "ara", "YAKLAŞ": "yaklas", "ÇIK": "cik", "DÖN": "don", "BİTTİ": "dur"}

    def gec(self, durum, o, olay):
        self.durum = durum
        self.olaylar.append((round(o.t, 1), durum, olay))

    # ---------------------------------------------------------------- görme
    def bak(self, o):
        """Çerçeveleri araca göre (ileri, sağ) metreye çevirir; uzaktakileri ve suda asılı duranları (balık!) eler."""
        w, h = o.kare
        menzil = MENZIL + 2 if self.durum == "YAKLAŞ" else MENZIL     # yaklaşırken sınırda gidip gelmesin
        adaylar = []
        for (x, y, en, boy), guven in o.kutular:
            yer = haritaya(x + en / 2, y + boy / 2, w, h, 0, 0, 0, o.irtifa + KAMERA_YUKARI)
            if yer and yer[0] < menzil:                  # yer None ise çerçeve ufkun üstündedir
                adaylar.append((guven, yer, x + en / 2 - w / 2))
        if not self.kararli.ekle(bool(adaylar)) or not adaylar:
            return
        _, self.goreli, yana = max(adaylar)
        f = h / 2 / math.tan(math.radians(KAMERA_ACISI / 2))
        self.sapma = math.degrees(math.atan2(yana, f))
        self.son_gorus = o.t
        if self.durum == "YAKLAŞ" and self.goreli[0] < DURUS + 0.7:
            a, (ileri, sag) = math.radians(o.yon), self.goreli
            self.bakislar.append((self.hesap.x + ileri * math.cos(a) - sag * math.sin(a),
                                  self.hesap.y + ileri * math.sin(a) + sag * math.cos(a)))

    # ---------------------------------------------------------------- hareket
    def git(self, o, hedef, derinlik=SEYIR):
        """Noktaya doğru git. Akıntıyı biliyorsa burnunu ona göre çevirir. Döner: komutlar, kalan uzaklık."""
        dx, dy = hedef[0] - self.hesap.x, hedef[1] - self.hesap.y
        uzak = math.hypot(dx, dy)
        hiz = min(0.6, 0.2 + 0.2 * uzak)
        return self.sur_yone(o, hiz * dx / max(uzak, 0.01), hiz * dy / max(uzak, 0.01), derinlik), uzak

    def yerinde_dur(self, o, yer, derinlik):
        """Akıntıya kapılmadan aynı noktanın üstünde kal."""
        return self.sur_yone(o, sinirla(0.3 * (yer[0] - self.hesap.x), 0.4), sinirla(0.3 * (yer[1] - self.hesap.y), 0.4), derinlik)

    def sur_yone(self, o, vx, vy, derinlik):
        """Yere göre istenen hızı (kuzey, doğu) motor komutuna çevirir; bilinen akıntıyı çıkarır."""
        vx, vy = vx - self.hesap.akx, vy - self.hesap.aky
        fark = aci_farki(math.degrees(math.atan2(vy, vx)), o.yon)
        ileri = math.hypot(vx, vy) if abs(fark) < 25 and o.derinlik > derinlik - 1.0 else 0.0
        return dict(ileri=min(0.7, ileri), donus=sinirla(fark / 45), derinlik=derinlik)

    # ---------------------------------------------------------------- görevin aşamaları
    def _gps(self, o):
        yer = self.bekle.ekle(*o.gps) if o.gps else None
        if yer:
            self.hesap, self.basla, self.bekle = AkintiliHesap(*yer), yer, GpsBekle()
            self.gec("AKINTI", o, "Yerimi buldum. Akıntıyı ölçmek için motorlar kapalı bekliyorum")
        return dict(ileri=0.0, donus=0.0, derinlik=0.0)

    def _akinti(self, o):
        yer = self.bekle.ekle(*o.gps) if o.gps and self.hesap.sure > 6 else None
        if yer:
            self.hesap.duzelt(*yer)                      # motorsuz sürüklendiyse, aradaki fark akıntıdır
            self.bekle = GpsBekle()
            self.gec("ARA", o, f"Akıntı saniyede {100 * math.hypot(self.hesap.akx, self.hesap.aky):.0f} santim. Aramaya başlıyorum")
        return dict(ileri=0.0, donus=0.0, derinlik=0.0)

    def _ara(self, o):
        if o.t - self.son_gorus < 0.3:
            self.gec("YAKLAŞ", o, "Objeyi gördüm, yaklaşıyorum")
            return self._yaklas(o)
        komut, uzak = self.git(o, self.yol[self.no])
        if uzak < 0.6:
            self.no += 1
            if self.no == len(self.yol):
                self.cikisa_gec(o, "DÖN", "Bölge bitti, obje yok")
        return komut

    def _yaklas(self, o):
        kayip = o.t - self.son_gorus
        if len(self.bakislar) >= YETER_BAKIS:
            self.obje = tuple(median(b[i] for b in self.bakislar) for i in (0, 1))
            self.cikisa_gec(o, "DÖN", "Objenin yeri belli, GPS için yüzeye çıkıyorum")
        elif kayip > 5:
            self.bakislar = []
            self.gec("ARA", o, "Objeyi kaybettim, aramaya dönüyorum")
        if kayip > 0.5:
            return dict(ileri=0.0, donus=0.0, derinlik=SEYIR)
        ileri = sinirla(0.35 * (self.goreli[0] - DURUS), 0.35)
        return dict(ileri=ileri if abs(self.sapma) < 20 else 0.0, donus=sinirla(self.sapma / 45), derinlik=SEYIR)

    def cikisa_gec(self, o, sonra, olay):
        self.bekle, self.sonra, self.cikis = GpsBekle(), sonra, self.cikis + 1
        self.burasi = (self.hesap.x, self.hesap.y)
        self.gec("ÇIK", o, olay)

    def _cik(self, o):
        yer = self.bekle.ekle(*o.gps) if o.gps else None
        if yer:
            kayma = (yer[0] - self.hesap.x, yer[1] - self.hesap.y)
            self.hesap.duzelt(*yer)
            if self.sonra == "BİTTİ":
                self.gec("BİTTİ", o, "Görev tamam")
            else:
                if self.obje:                            # yer hesabı ne kadar kaydıysa, objenin yeri de o kadar kaymıştır
                    self.obje = (self.obje[0] + kayma[0], self.obje[1] + kayma[1])
                self.gec(self.sonra, o, f"Hesabım {100 * math.hypot(*kayma):.0f} santim kaymış, düzelttim. Eve dönüyorum")
        return self.yerinde_dur(o, self.burasi, 0.0)

    def _don(self, o):
        komut, uzak = self.git(o, self.basla)
        if uzak < 0.6:
            self.cikisa_gec(o, "BİTTİ", "Başladığım yerdeyim, yüzeye çıkıyorum")
        return komut

    def _dur(self, o):
        return dict(ileri=0.0, donus=0.0, derinlik=0.0)
