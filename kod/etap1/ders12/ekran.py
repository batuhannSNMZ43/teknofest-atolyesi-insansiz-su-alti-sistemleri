"""Canlı komuta ekranı: konum ve seyir izi, göstergeler, kamera, tespit, bildirimler.   Kullanım: python ekran.py (simülasyon)"""
import sys
import yollar  # noqa: F401
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget
import harita
from komuta import KIRMIZI, SARI, STIL, YESIL, HaritaAlani
from gorev import Gorev
from tespit import Kararli, haritaya
from akis import Alici, Iz, Kamera, KareBekcisi

DURUM = ["HAZIR", "GÖREVDE", "GÖREV TAMAM", "İPTAL EDİLDİ"]
STIL12 = STIL + """
QListWidget#olay{font-family:'Segoe UI';font-size:20px;font-weight:600} QLabel#kamera{background:#050c16;border:1px solid #26405f;border-radius:10px;color:#58708f}
QLabel#tespit{background:#0a1626;border:1px solid #26405f;border-radius:10px;color:#58708f;font-size:18px} QPushButton{padding:9px;font-size:23px}
"""


class Harita(HaritaAlani):
    def paintEvent(self, o):
        e = self.e; iz, e.iz = e.iz, e.iz.noktalar if e.iz_ac else []; super().paintEvent(o); e.iz = iz; p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); g = e.Gorunum(e.ust_kuzey, e.sol_dogu, self.height() / e.boy_m)
        for no, (x, y) in enumerate(e.kareler, 1):
            a, b = QPointF(*g.piksele(x + 2, y - 2)), QPointF(*g.piksele(x - 2, y + 2)); p.setPen(QPen(QColor("white"), 3, Qt.PenStyle.DashLine)); p.setBrush(QColor(255, 255, 255, 60 if no in e.girilen else 18)); p.drawRect(QRectF(a, b))
            self.yazi(p, a.x() - 2, a.y() - 10, f"KARE {no}", "#ffffff", 20)
        if e.iz_ac and e.iz.varis:
            c = QPointF(*g.piksele(*e.iz.varis)); p.setPen(QPen(QColor("#1a1205"), 2)); p.setBrush(QColor(KIRMIZI)); p.drawPolygon(QPolygonF([c, c + QPointF(0, -42), c + QPointF(30, -31), c + QPointF(4, -20), c + QPointF(4, 0)])); self.yazi(p, c.x() - 26, c.y() + 26, "VARIŞ", "#ffffff", 20)
        if e.obje:
            c = QPointF(*g.piksele(*e.obje)); p.setPen(QPen(QColor("#1a1205"), 2)); p.setBrush(QColor(SARI)); p.drawPolygon(QPolygonF([c + QPointF(0, -17), c + QPointF(17, 0), c + QPointF(0, 17), c + QPointF(-17, 0)])); self.yazi(p, c.x() + 22, c.y() - 8, "OBJE", SARI, 22)


class Pusula(QWidget):
    yon = 0.0
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); w, h = self.width(), self.height(); r = min(w, h) / 2 - 4; p.translate(w / 2, h / 2)
        p.setPen(QPen(QColor("#35557c"), 3)); p.setBrush(QColor("#0a1626")); p.drawEllipse(QPointF(0, 0), r, r); HaritaAlani.yazi(p, -6, -r + 20, "K", "#9db6d3", 17)
        p.rotate(self.yon); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(YESIL)); p.drawPolygon(QPolygonF([QPointF(0, -r * .62), QPointF(r * .34, r * .5), QPointF(0, r * .25), QPointF(-r * .34, r * .5)]))


class Ekran(QWidget):
    def __init__(self, soket, gonder=lambda m: None, kareler=(), iz_ac=True, Alici=Alici, Bekci=KareBekcisi, Kam=Kamera, bul=lambda k: [], dip=6.0, buyuk=False):
        super().__init__(); self.alici, self.kamera, self.bekci, self.iz, self.kararli, self.bul, self.dip = Alici(soket), Kam(), Bekci(list(kareler)), Iz(), Kararli(), bul, dip
        self.kareler, self.iz_ac, self.tel, self.obje, self.girilen, self.son_t, self.paket = list(kareler), iz_ac, None, None, set(), None, None
        self.Gorunum, self.metreye = harita.Gorunum, harita.metreye; self.ust_kuzey, self.sol_dogu, self.boy_m = 41.0, -14.0 if buyuk else -3.0, 47.0
        self.rota, self.isaret, self.cetvel, self.gorev = [], [], [], Gorev(gonder); self.setStyleSheet(STIL12)
        ust = QFrame(objectName="ust"); u = QHBoxLayout(ust); u.setContentsMargins(18, 8, 18, 8); u.addWidget(QLabel("KOMUTA · ATÖLYE-1", objectName="ad")); u.addStretch(); self.veri = QLabel("VERİ BEKLENİYOR"); u.addWidget(self.veri); u.addSpacing(14); u.addWidget(QLabel("SİMÜLASYON", objectName="sim"))
        yan = QFrame(objectName="yan"); en = 620 if buyuk else 430; yan.setFixedWidth(en); y = QVBoxLayout(yan); y.setContentsMargins(12, 10, 12, 12); y.setSpacing(8)
        self.kam = QLabel("kamera", objectName="kamera"); self.kam.setAlignment(Qt.AlignmentFlag.AlignCenter); self.kam.setFixedSize(en - 25, round((en - 25) * 9 / 16)); y.addWidget(self.kam)
        s = QHBoxLayout(); s.setSpacing(10); self.der, self.irt, self.yon, self.pus = QLabel("-"), QLabel("-"), QLabel("-"), Pusula(); self.pus.setFixedSize(62, 62)
        for ad, n in (("DERİNLİK", self.der), ("DİPTEN", self.irt), ("YÖN", self.yon)):
            k = QVBoxLayout(); k.setSpacing(0); b = QLabel(ad); b.setProperty("class", "bas"); n.setProperty("class", "deger"); n.setStyleSheet("font-size:30px"); k.addWidget(b); k.addWidget(n); s.addLayout(k)
        s.addWidget(self.pus); y.addLayout(s)
        t = QHBoxLayout(); t.setSpacing(10); self.tresim, self.tyazi = QLabel("obje yok", objectName="tespit"), QLabel(""); self.tresim.setAlignment(Qt.AlignmentFlag.AlignCenter); self.tresim.setFixedSize(206, 116); self.tyazi.setStyleSheet(f"font-size:21px;font-weight:700;color:{SARI}"); t.addWidget(self.tresim); t.addWidget(self.tyazi, 1); y.addLayout(t)
        self.olay = QListWidget(objectName="olay"); self.olay.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); y.addWidget(self.olay, 1)
        self.durum = QLabel("HAZIR"); y.addWidget(self.durum); d = QHBoxLayout(); self.baslat, self.iptal = QPushButton("BAŞLAT", objectName="baslat"), QPushButton("İPTAL", objectName="iptal"); d.addWidget(self.baslat); d.addWidget(self.iptal); y.addLayout(d)
        self.harita = Harita(self); o = QHBoxLayout(); o.setSpacing(0); o.addWidget(self.harita, 1); o.addWidget(yan); v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0); v.addWidget(ust); v.addLayout(o, 1)
        self.baslat.clicked.connect(self.basla); self.iptal.clicked.connect(self.dur); self.durum_yaz()

    def basla(self): self.gorev.baslat([self.metreye(*n) for n in self.rota]); self.bildir("Başlat gönderildi"); self.durum_yaz()
    def dur(self): self.gorev.iptal(); self.bildir("İptal gönderildi"); self.durum_yaz()
    def bildir(self, s): self.olay.addItem(s); self.olay.scrollToBottom()

    def tik(self, simdi):
        """Saniyede beş kez: gelen paketleri al, ekranı yenile."""
        for p in self.alici.oku():
            self.paket, self.son_t = p, simdi; self.iz.ekle(p["x"], p["y"]); s = self.bekci.bak(p["x"], p["y"])
            if s: self.bildir(s); self.girilen.add(int(s[0]))
            d = DURUM[p["durum"]]
            if d == "GÖREV TAMAM" and self.gorev.durum != d: self.iz.bitir(); self.bildir("Varış noktası")
            if not (d == "HAZIR" and self.gorev.durum == "CEVAP BEKLENİYOR") and not (d == "GÖREVDE" and self.gorev.durum == "İPTAL İSTENDİ"): self.gorev.cevap({"durum": d})
        if self.paket: self.goster(self.paket, simdi - self.son_t)
        k = self.kamera.al()
        if k: self.kare(k, simdi)
        self.durum_yaz(); self.harita.update()

    def goster(self, p, yas):
        V = lambda v: f"{v:.1f} m".replace(".", ",")  # noqa: E731
        self.der.setText(V(p["derinlik"])); self.irt.setText(V(p["irtifa"])); self.yon.setText(f"{p['yon']:.0f}°"); self.pus.yon = p["yon"]; self.pus.update()
        self.tel = dict(kuzey=p["x"], dogu=p["y"], yon=p["yon"]); eski = yas > 1
        self.veri.setText(f"VERİ YOK · {yas:.0f} sn" if eski else "VERİ GELİYOR"); self.veri.setStyleSheet(f"font-size:20px;font-weight:800;color:{KIRMIZI if eski else YESIL}")

    def kare(self, k, simdi):
        r = QPixmap(str(k["yol"])); w, h = r.width(), r.height(); kutular = self.bul(k); q = QPainter(r)
        for (x, y, en, boy), _ in kutular: q.setPen(QPen(QColor(YESIL), 4)); q.drawRect(QRectF(x, y, en, boy))
        q.end(); g = r.scaled(self.kam.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation); yas = simdi - k["t"]; q = QPainter(g); q.setRenderHint(QPainter.RenderHint.Antialiasing)
        HaritaAlani.yazi(q, 12, g.height() - 14, f"{yas:.0f} sn önce" if yas > 1 else "canlı", KIRMIZI if yas > 1 else YESIL, 26); q.end(); self.kam.setPixmap(g)
        if self.kararli.ekle(bool(kutular)) and kutular and not self.obje and self.paket:
            (x, y, en, boy), _ = max(kutular, key=lambda b: b[1]); p = self.paket; yer = haritaya(x + en / 2, y + boy / 2, w, h, p["x"], p["y"], p["yon"], p["irtifa"] + 0.04)
            if yer: self.obje = yer; a, b = harita.dereceye(*yer); self.tyazi.setText(f"OBJE\n{a:.5f}\n{b:.5f}"); self.bildir("Obje bulundu")

        if self.obje and kutular:                       # en büyük göründüğü kareyi sakla
            (x, y, en, boy), _ = max(kutular, key=lambda b: b[1])
            if en * boy > self.alan and y + boy < h - 4:
                self.alan, gen = en * boy, min(w, max(150, en * 2.2)); yuk = gen * 9 / 16
                kes = r.copy(round(min(max(0, x + en / 2 - gen / 2), w - gen)), round(min(max(0, y + boy / 2 - yuk / 2), h - yuk)), round(gen), round(yuk))
                self.tresim.setPixmap(kes.scaled(self.tresim.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    alan = 0

    def durum_yaz(self):
        d = self.gorev.durum; renk = {"GÖREVDE": YESIL, "GÖREV TAMAM": YESIL, "HAZIR": "#e8f1fb", "İPTAL EDİLDİ": KIRMIZI}.get(d, SARI); self.durum.setText(d); self.durum.setStyleSheet(f"font-size:24px;font-weight:800;color:{renk}")
        surer = d in ("GÖREVDE", "CEVAP BEKLENİYOR"); self.baslat.setEnabled(d in ("HAZIR", "İPTAL EDİLDİ")); self.iptal.setEnabled(surer)


if __name__ == "__main__":
    import socket
    from PyQt6.QtCore import QTimer
    from surus import KARELER, ROTA, Surus
    app = QApplication(sys.argv); al = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); al.bind(("127.0.0.1", 0)); ver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); a = Surus(); n = [0]
    e = Ekran(al, lambda m: a.al({**m, "rota": ROTA}), KARELER, buyuk=True); e.rota = [harita.dereceye(x, y) for x, y, *_ in ROTA]; e.resize(1500, 800); e.show()

    def tik():
        for i in range(10):
            if i % 5 == 0: ver.sendto(a.paket(n[0]), al.getsockname()); n[0] += 1
            a.ilerle()
        e.tik(a.d.t)
    s = QTimer(); s.timeout.connect(tik); s.start(200); sys.exit(app.exec())
