"""Prova ekranı: ders 12'nin canlı ekranı + çekim süresi, aşama, kontrol listesi, boşluğu kesikli gösteren iz."""
import yollar13  # noqa: F401
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QLabel
import ekran
from ekran import KIRMIZI, SARI, YESIL, Harita
from birlesim import Iz, eksikler
from prova import ASAMA, dk


class Harita13(Harita):
    def paintEvent(self, o):
        super().paintEvent(o); e = self.e; g = e.Gorunum(e.ust_kuzey, e.sol_dogu, self.height() / e.boy_m); P = lambda n: QPointF(*g.piksele(*n))  # noqa: E731
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for a, b in zip(e.iz13.parcalar, e.iz13.parcalar[1:]): p.setPen(QPen(QColor(SARI), 5, Qt.PenStyle.DotLine)); p.drawLine(P(a[-1]), P(b[0]))
        for n in e.iz13.parcalar:
            y = QPainterPath(P(n[0])); [y.lineTo(P(q)) for q in n[1:]]; p.setPen(QPen(QColor(YESIL), 4)); p.drawPath(y)


class Ekran(ekran.Ekran):
    """liste: kontrol listesi gösterilecekse aracın durumu (dict) döndüren işlev."""
    def __init__(self, *a, sure=True, liste=None, **k):
        eski, ekran.Harita, ekran.DURUM = ekran.Harita, Harita13, ["GÖREVDE"] * len(ASAMA) if sure else ekran.DURUM
        super().__init__(*a, iz_ac=False, **k); ekran.Harita = eski
        self.iz13, self.sure, self.liste, self.asama, self.t0 = Iz(), sure, liste, None, 0.0
        self.saat = QLabel(""); self.veri.parent().layout().insertWidget(1, self.saat)

    def kare(self, k, simdi):
        """Objenin konumu, araç yaklaştıkça yenilenir: en büyük göründüğü kare geçerlidir."""
        once = self.alan; super().kare(k, simdi)
        if self.alan > once and self.paket:
            r = ekran.QPixmap(str(k["yol"])); (x, y, en, boy), _ = max(self.bul(k), key=lambda b: b[1]); p = self.paket
            yer = ekran.haritaya(x + en / 2, y + boy / 2, r.width(), r.height(), p["x"], p["y"], p["yon"], p["irtifa"] + 0.04)
            if yer: self.obje = yer; a, b = ekran.harita.dereceye(*yer); self.tyazi.setText(f"OBJE\n{a:.5f}\n{b:.5f}")

    def tik(self, simdi):
        super().tik(simdi); p = self.paket
        if p and (not self.iz13.parcalar or p["zaman_ms"] / 1000 > self.iz13.son_t): self.iz13.ekle(p["x"], p["y"], p["zaman_ms"] / 1000)
        if self.sure:
            t = simdi - self.t0; gec = t > 300; self.saat.setText(f"  ÇEKİM {dk(t)} / 5:00"); self.saat.setStyleSheet(f"font-size:22px;font-weight:800;color:{KIRMIZI if gec else '#ffffff'}")
            if p and ASAMA[p["durum"]] != self.asama: self.asama = ASAMA[p["durum"]]; self.bildir(f"{dk(t)}  {self.asama}")
            self.durum.setText(self.asama or ""); self.durum.setStyleSheet(f"font-size:24px;font-weight:800;color:{YESIL}")
        if self.liste:
            e = eksikler(self.liste(simdi)); self.olay.clear(); [self.olay.addItem(("✗  " if a in e else "✓  ") + a) for a in ("veri geliyor", "ışık açık", "pil dolu", "seyir izi açık", "ekran kaydı açık")]
            for i in range(5): self.olay.item(i).setForeground(QColor(KIRMIZI if self.olay.item(i).text()[0] == "✗" else YESIL))
            self.durum.setText("HAZIR DEĞİL" if e else "HAZIR"); self.durum.setStyleSheet(f"font-size:24px;font-weight:800;color:{KIRMIZI if e else YESIL}"); self.baslat.setEnabled(not e); self.iptal.setEnabled(False)
