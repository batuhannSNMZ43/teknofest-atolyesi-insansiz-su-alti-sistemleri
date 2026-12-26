"""Komuta kontrol ekranı: harita, cetvel, rota, başlat ve iptal. İnternet gerekmez.   Kullanım: python komuta.py"""
import sys
from pathlib import Path
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout, QWidget)
import harita
import harita_ciz
from gorev import Gorev

RESIM = Path(__file__).resolve().parents[3] / "build" / "ders11" / "harita.png"
YESIL, SARI, KIRMIZI, MAVI = "#46e08a", "#ffb547", "#ff5c6c", "#8fd0ff"
STIL = """
QWidget{background:#0b1728;color:#e8f1fb;font-family:'Segoe UI';font-size:21px}
QFrame#ust{background:#0f2038;border-bottom:1px solid #26405f} QFrame#yan{background:#0f2038;border-left:1px solid #26405f}
QLabel{background:transparent} QLabel#ad{font-size:25px;font-weight:800} QLabel#sim{background:#3a2a08;color:#ffcf7a;border:1px solid #b98524;border-radius:8px;padding:3px 12px;font-size:18px;font-weight:800}
QLabel.bas{color:#9db6d3;font-size:16px;font-weight:700} QLabel.deger{font-size:34px;font-weight:800;font-family:Consolas}
QListWidget{background:#0a1626;border:1px solid #26405f;border-radius:10px;font-family:Consolas;font-size:19px;padding:6px} QListWidget::item{padding:3px 0}
QLineEdit{background:#0a1626;border:2px solid #35557c;border-radius:10px;padding:8px 10px;font-family:Consolas;font-size:19px}
QPushButton{border:none;border-radius:12px;font-size:25px;font-weight:800;padding:13px;color:#06130b}
QPushButton#baslat{background:#46e08a} QPushButton#baslat:disabled{background:#1f4a35;color:#7fa892} QPushButton#iptal{background:#ff5c6c;color:#20060a} QPushButton#iptal:disabled{background:#4a2630;color:#a07f86}
"""


class HaritaAlani(QWidget):
    def __init__(self, ekran):
        super().__init__(); self.e = ekran; self.setMouseTracking(True)
        if not RESIM.exists():
            import cv2; RESIM.parent.mkdir(parents=True, exist_ok=True); cv2.imencode(".png", harita_ciz.ciz())[1].tofile(str(RESIM))
        self.resim = QImage(str(RESIM))

    def gorunum(self):
        return self.e.Gorunum(self.e.ust_kuzey, self.e.sol_dogu, self.height() / self.e.boy_m)

    def mousePressEvent(self, o):
        self.e.tikla(*self.gorunum().metreden(o.position().x(), o.position().y()))

    def paintEvent(self, _):
        e, p, w, h = self.e, QPainter(self), self.width(), self.height()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        k, O = h / e.boy_m, harita_ciz.OLCEK
        p.drawImage(QRectF(0, 0, w, h), self.resim, QRectF((e.sol_dogu - harita_ciz.DOGU[0]) * O, (harita_ciz.KUZEY[1] - e.ust_kuzey) * O, w / k * O, h / k * O))
        g = self.gorunum(); P = lambda n: QPointF(*g.piksele(*n))  # noqa: E731
        yaz = lambda x, y, s, renk, boy=20: self.yazi(p, x, y, s, renk, boy)  # noqa: E731
        p.setPen(QPen(QColor(255, 255, 255, 26), 1))
        for m in range(-20, 101, 10):
            x, _y = g.piksele(0, m); p.drawLine(QPointF(x, 0), QPointF(x, h)); _x, y = g.piksele(m, 0); p.drawLine(QPointF(0, y), QPointF(w, y))
        yaz(g.piksele(-3.2, 1.6)[0], g.piksele(-3.2, 0)[1], "iskele", "#fff3d6", 18)
        if len(e.iz) > 1:
            y = QPainterPath(P(e.iz[0])); [y.lineTo(P(n)) for n in e.iz[1:]]; p.setPen(QPen(QColor(YESIL), 4)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(y)
        R = [harita_m(e, n) for n in e.rota]
        if R:
            p.setPen(QPen(QColor("white"), 3, Qt.PenStyle.DashLine)); [p.drawLine(P(a), P(b)) for a, b in zip(R, R[1:])]
            for i, n in enumerate(R):
                c = P(n); p.setPen(QPen(QColor("#1a1205"), 2)); p.setBrush(QColor(SARI)); p.drawEllipse(c, 17, 17); yaz(c.x() - 6, c.y() + 8, str(i + 1), "#1a1205", 21)
        for ad, n, renk in e.isaret:
            c = P(n); p.setPen(QPen(QColor(renk), 4)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(c, 13, 13); p.drawPoint(c); yaz(c.x() + 20, c.y() - 14, ad, renk, 21)
        for a, b, s in e.cetvel:
            A, B = P(a), P(b); p.setPen(QPen(QColor(MAVI), 5)); p.drawLine(A, B); p.setBrush(QColor(MAVI)); p.drawEllipse(A, 6, 6); p.drawEllipse(B, 6, 6)
            if s: yaz((A.x() + B.x()) / 2 + 14, (A.y() + B.y()) / 2 - 12, s, "#ffffff", 30)
        if e.tel:
            c = P((e.tel["kuzey"], e.tel["dogu"])); p.save(); p.translate(c); p.rotate(e.tel["yon"])
            p.setPen(QPen(QColor("#04150b"), 2)); p.setBrush(QColor(YESIL)); p.drawPolygon(QPolygonF([QPointF(0, -22), QPointF(14, 16), QPointF(0, 8), QPointF(-14, 16)])); p.restore()
        p.setPen(QPen(QColor("white"), 3)); p.drawLine(QPointF(w - 34, 58), QPointF(w - 34, 22)); p.setBrush(QColor("white")); p.drawPolygon(QPolygonF([QPointF(w - 34, 12), QPointF(w - 26, 30), QPointF(w - 42, 30)])); yaz(w - 41, 82, "K", "white", 21)
        p.setPen(QPen(QColor("white"), 3)); p.drawLine(QPointF(20, h - 22), QPointF(20 + 10 * k, h - 22)); yaz(24, h - 32, "10 m", "white", 19)

    @staticmethod
    def yazi(p, x, y, s, renk, boy):
        f = QFont("Segoe UI"); f.setPixelSize(boy); f.setWeight(QFont.Weight.Bold); y_ = QPainterPath(); y_.addText(QPointF(x, y), f, s)
        if renk not in ("#1a1205",): p.setPen(QPen(QColor(5, 14, 26, 210), 5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(y_)
        p.fillPath(y_, QColor(renk))


def harita_m(e, n):
    return e.metreye(*n)


class Ekran(QWidget):
    def __init__(self, gonder=lambda m: None, metreye=harita.metreye, Gorunum=harita.Gorunum, gorev=Gorev, simulasyon=True):
        super().__init__(); self.metreye, self.Gorunum = metreye, Gorunum
        self.ust_kuzey, self.sol_dogu, self.boy_m = 46.0, -9.0, 54.0
        self.rota, self.isaret, self.cetvel, self.iz, self.tel = [], [], [], [], None
        self.gorev = gorev(gonder); self.setStyleSheet(STIL); self.setWindowTitle("Komuta")
        ust = QFrame(objectName="ust"); u = QHBoxLayout(ust); u.setContentsMargins(18, 8, 18, 8); u.addWidget(QLabel("KOMUTA · ATÖLYE-1", objectName="ad")); u.addStretch()
        if simulasyon: u.addWidget(QLabel("SİMÜLASYON", objectName="sim"))
        yan = QFrame(objectName="yan"); yan.setFixedWidth(284); y = QVBoxLayout(yan); y.setContentsMargins(16, 14, 16, 16); y.setSpacing(8)
        self.liste, self.giris, self.uyari = QListWidget(), QLineEdit(placeholderText="enlem, boylam"), QLabel("")
        self.uyari.setWordWrap(True); self.uyari.setMinimumHeight(56); self.uyari.setStyleSheet("color:#ff8f9b;font-size:19px;font-weight:700")
        self.uzunluk, self.durum = self.etiket("deger"), self.etiket("deger"); self.durum.setStyleSheet("font-size:25px;font-family:'Segoe UI'"); self.durum.setWordWrap(True); self.durum.setMinimumHeight(68)
        self.baslat, self.iptal = QPushButton("BAŞLAT", objectName="baslat"), QPushButton("İPTAL", objectName="iptal")
        for ad, n in (("ROTA NOKTALARI", self.liste), ("NOKTA EKLE", self.giris), (None, self.uyari), ("ROTA UZUNLUĞU", self.uzunluk), ("ARACIN DURUMU", self.durum), (None, self.baslat), (None, self.iptal)):
            if ad: b = self.etiket("bas"); b.setText(ad); y.addWidget(b)
            y.addWidget(n, 1 if n is self.liste else 0)
        self.harita = HaritaAlani(self); o = QHBoxLayout(); o.setSpacing(0); o.addWidget(self.harita, 1); o.addWidget(yan)
        t = QVBoxLayout(self); t.setContentsMargins(0, 0, 0, 0); t.setSpacing(0); t.addWidget(ust); t.addLayout(o, 1)
        self.giris.returnPressed.connect(self.yazili_ekle); self.baslat.clicked.connect(self.basla); self.iptal.clicked.connect(self.dur); self.yenile()

    @staticmethod
    def etiket(sinif):
        e = QLabel(""); e.setProperty("class", sinif); return e

    def tikla(self, kuzey, dogu):
        self.rota.append(harita.dereceye(kuzey, dogu)); self.uyari.setText(""); self.yenile()

    def yazili_ekle(self):
        try:
            self.rota.append(harita.nokta_oku(self.giris.text())); self.giris.clear(); self.uyari.setText("")
        except ValueError as h:
            self.uyari.setText(str(h))
        self.yenile()

    def basla(self):
        try:
            self.gorev.baslat([self.metreye(*n) for n in self.rota]); self.uyari.setText("")
        except ValueError as h:
            self.uyari.setText(str(h))
        self.yenile()

    def dur(self):
        self.gorev.iptal(); self.yenile()

    def cevap(self, mesaj):
        self.gorev.cevap(mesaj); self.yenile()

    def telemetri(self, t):
        self.tel = t; n = (t["kuzey"], t["dogu"])
        if not self.iz or harita.dist(self.iz[-1], n) > 0.25: self.iz.append(n)
        self.harita.update()

    def yenile(self):
        self.liste.clear(); [self.liste.addItem(f"{i} {a:.5f} {b:.5f}") for i, (a, b) in enumerate(self.rota, 1)]
        self.uzunluk.setText(f"{sum(harita.dist(self.metreye(*a), self.metreye(*b)) for a, b in zip(self.rota, self.rota[1:])):.1f} m".replace(".", ","))
        d = self.gorev.durum; self.durum.setText(d)
        renk = {"GÖREVDE": YESIL, "GÖREV TAMAM": YESIL, "HAZIR": "#e8f1fb", "İPTAL EDİLDİ": KIRMIZI}.get(d, SARI)
        self.durum.setStyleSheet(f"font-size:25px;font-family:'Segoe UI';font-weight:800;color:{renk}")
        surer = d in ("GÖREVDE", "CEVAP BEKLENİYOR"); self.baslat.setEnabled(not surer); self.iptal.setEnabled(surer); self.harita.update()


if __name__ == "__main__":
    from PyQt6.QtCore import QTimer
    from arac_gorev import Arac
    app = QApplication(sys.argv); arac = Arac(); e = Ekran(arac.al); e.resize(1200, 800); e.show()

    def tik():
        for _ in range(10): arac.ilerle()                                 # 0,2 saniye
        while arac.giden: e.cevap(arac.giden.pop(0))
        e.telemetri(arac.telemetri())
    s = QTimer(); s.timeout.connect(tik); s.start(200)
    sys.exit(app.exec())
