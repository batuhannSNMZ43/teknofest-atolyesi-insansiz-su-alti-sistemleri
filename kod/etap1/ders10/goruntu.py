"""Araç kamerasının gördüğü kareleri simülasyondan üretir (videodaki sahnenin aynısı).

Etiketler elle çizilmez: objenin yerini simülasyon bildiği için çerçeveyi de kendisi yazar.
"""
import base64, random, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
SAYFA = KOK / "kod" / "sim" / "kamera" / "kamera.html"
DIP, OBJE = 6.0, (31.4, 19.3)
SONME = [0.45, 0.12, 0.15]          # kıyı suyu modeli: kırmızı, yeşil, mavi (1/m)
SAHNE = dict(dip=6, itici="acili", kareler=[[12, 26], [31, 19]], tepeler=[], obje=list(OBJE), renkKaybi=SONME,
             bosluk=[[31.4, 19.3, 1.6], [31, 19, 2.2], [28.6, 18.2, 1.1]])


def tarayici(p):
    """Görüntüyü Chrome çizer; yoksa Edge, o da yoksa playwright'ın kendi tarayıcısı (playwright install chromium)."""
    ayar = ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"] if sys.platform == "win32" else ["--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]
    for kanal in ("chrome", "msedge", None):
        try: return p.chromium.launch(channel=kanal, args=ayar)
        except Exception as e: hata = e
    raise SystemExit(f"Tarayıcı açılamadı. Google Chrome kur ya da şunu çalıştır: playwright install chromium\n{str(hata)[:300]}")


class Kamera:
    """with Kamera() as k: jpg, kutu = k.cek(durum, isik=1, ek={...})"""
    def __init__(self, w=640, h=360, sahne=None): self.w, self.h, self.sahne = w, h, sahne or SAHNE

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.p = sync_playwright().start(); self.br = tarayici(self.p)
        self.pg = self.br.new_page(viewport=dict(width=1280, height=720))
        self.pg.goto(SAYFA.as_uri())
        self.pg.evaluate("([s, w, h]) => { const c = document.createElement('canvas'); document.body.appendChild(c); SAHNE3D2.kur(c, w, h, s); window.C = c; }", [self.sahne, self.w, self.h])
        return self

    def cek(self, durum, isik=1, ek=None, t=None, kutu=True):
        v = self.pg.evaluate("([d, i, t, ek]) => { SAHNE3D2.ciz(d, i, 'arac', null, null, t, Object.assign({sabit: true}, ek)); return [C.toDataURL('image/jpeg', 0.92), SAHNE3D2.objeKutu()]; }",
                             [durum, isik, durum.get("t", 0) if t is None else t, ek or {}])
        return base64.b64decode(v[0].split(",")[1]), v[1]

    def __exit__(self, *a): self.br.close(); self.p.stop()


def durum(x, y, z, yaw, pitch=0.0, roll=0.0, t=0.0):
    return dict(x=x, y=y, z=z, yaw=yaw, pitch=pitch, roll=roll, t=t)
