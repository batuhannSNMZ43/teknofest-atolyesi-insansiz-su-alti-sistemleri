"""Nesne tespiti: kendi YOLO modelinle resim, video, klasör ya da canlı kamera üzerinde çalışır.

    python tespit_et.py --kaynak resim.jpg
    python tespit_et.py --kaynak 0                                  (bilgisayarın kamerası, çıkış: Q)
    python tespit_et.py --model modeller/benim_modelim.onnx --kaynak video.mp4 --kaydet

KENDİ MODELİNİ KULLAN: dosyayı modeller/ klasörüne koy, aşağıdaki MODEL satırını değiştir. .onnx ve .pt çalışır.
.onnx için yalnızca onnxruntime yeterlidir; .pt için ultralytics de gerekir.
"""
import argparse, ast, time
from pathlib import Path

import cv2
import numpy as np

KLASOR = Path(__file__).resolve().parent

# ------------------------------------------------ BURAYI DEĞİŞTİR
MODEL = KLASOR / "modeller" / "obje.onnx"     # <- kendi modelinin adı
GUVEN = 0.5                                   # bundan düşük güvenle bulunanlar sayılmaz (0 ile 1 arası)
SINIFLAR = None                               # yalnızca bazı sınıfları istiyorsan: ["obje"]   hepsi: None
EKRAN_KARTI = False                           # onnxruntime-gpu ve CUDA kuruluysa True yap (Jetson'da hızlandırır)
# ------------------------------------------------

RENKLER = [(138, 224, 70), (71, 181, 255), (255, 176, 92), (108, 92, 255), (230, 120, 220), (60, 220, 240)]


class Tespit:
    """t = Tespit("model.onnx");  t.bul(kare) -> [(sınıf adı, güven, (x, y, en, boy)), ...]  (piksel)"""

    def __init__(self, yol=MODEL, guven=GUVEN, siniflar=SINIFLAR):
        yol = Path(yol)
        if not yol.exists():
            raise SystemExit(f"Model bulunamadı: {yol}\nEğittiğin dosyayı bu yola koy ya da --model ile yerini söyle.")
        self.guven, self.siniflar, self.pt = guven, siniflar, None
        if yol.suffix == ".pt":
            from ultralytics import YOLO
            self.pt = YOLO(str(yol)); self.adlar = self.pt.names
        else:
            import onnxruntime as ort
            self.ag = ort.InferenceSession(str(yol), providers=["CUDAExecutionProvider"] * EKRAN_KARTI + ["CPUExecutionProvider"])
            giris, bilgi = self.ag.get_inputs()[0], self.ag.get_modelmeta().custom_metadata_map
            self.giris, olcu = giris.name, giris.shape[2:]
            self.boy = olcu if all(isinstance(v, int) for v in olcu) else ast.literal_eval(bilgi.get("imgsz", "[640, 640]"))
            self.adlar = ast.literal_eval(bilgi.get("names", "{}"))      # sınıf adları modelin içinde yazar
        bilinmeyen = set(siniflar or []) - set(self.adlar.values())
        if bilinmeyen:
            raise SystemExit(f"Modelde böyle bir sınıf yok: {', '.join(bilinmeyen)}\nModeldeki sınıflar: {', '.join(self.adlar.values())}")

    def bul(self, kare):
        bulunan = self._pt(kare) if self.pt else self._onnx(kare)
        return [b for b in bulunan if not self.siniflar or b[0] in self.siniflar]

    def _pt(self, kare):
        k = self.pt.predict(kare, conf=self.guven, verbose=False)[0].boxes
        return [(self.adlar[int(s)], float(g), (float(a), float(b), float(c - a), float(d - b))) for (a, b, c, d), g, s in zip(k.xyxy.cpu(), k.conf.cpu(), k.cls.cpu())]

    def _onnx(self, kare):
        h, w = kare.shape[:2]; H, W = self.boy
        o = min(H / h, W / w); ye, yb = round(w * o), round(h * o); sol, ust = (W - ye) // 2, (H - yb) // 2
        tuval = np.full((H, W, 3), 114, np.uint8)                        # oranı bozmadan küçült, kalanı gri doldur
        tuval[ust:ust + yb, sol:sol + ye] = cv2.resize(kare, (ye, yb))
        x = tuval[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
        c = self.ag.run(None, {self.giris: x})[0][0]
        if c.shape[-1] == 6 and c.shape[0] <= 300:                       # çerçeveleri kendisi ayıklayan yeni modeller
            c = c[c[:, 4] > self.guven]; kutu = np.column_stack([c[:, 0], c[:, 1], c[:, 2] - c[:, 0], c[:, 3] - c[:, 1]]); guven, sinif = c[:, 4], c[:, 5].astype(int); kalan = range(len(c))
        else:                                                            # YOLOv8 ve YOLO11: (4 + sınıf sayısı) x aday
            c = c.T; sinif = c[:, 4:].argmax(1); guven = c[:, 4:].max(1); iyi = guven > self.guven
            c, sinif, guven = c[iyi], sinif[iyi], guven[iyi]
            kutu = np.column_stack([c[:, 0] - c[:, 2] / 2, c[:, 1] - c[:, 3] / 2, c[:, 2], c[:, 3]])
            kalan = np.array(cv2.dnn.NMSBoxesBatched(kutu.tolist(), guven.tolist(), sinif.tolist(), self.guven, 0.45)).flatten() if len(c) else []
        return [(self.adlar.get(int(sinif[i]), str(sinif[i])), float(guven[i]), (float((kutu[i][0] - sol) / o), float((kutu[i][1] - ust) / o), float(kutu[i][2] / o), float(kutu[i][3] / o))) for i in kalan]


def ciz(kare, bulunan, adlar=()):
    sira = list(adlar.values()) if isinstance(adlar, dict) else list(adlar)
    for ad, guven, (x, y, en, boy) in bulunan:
        renk = RENKLER[(sira.index(ad) if ad in sira else 0) % len(RENKLER)]
        p, q = (int(x), int(y)), (int(x + en), int(y + boy)); cv2.rectangle(kare, p, q, renk, 2)
        yazi = f"{ad} {guven:.0%}"; (tw, th), _ = cv2.getTextSize(yazi, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        ust = max(p[1], th + 10); cv2.rectangle(kare, (p[0], ust - th - 10), (p[0] + tw + 8, ust), renk, -1)
        cv2.putText(kare, yazi, (p[0] + 4, ust - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (20, 20, 20), 2, cv2.LINE_AA)
    return kare


RESIM = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def oku(yol): return cv2.imdecode(np.fromfile(str(yol), np.uint8), cv2.IMREAD_COLOR)      # Türkçe harfli yollar da açılır


def yaz(yol, kare): cv2.imencode(yol.suffix, kare)[1].tofile(str(yol))


def main():
    a = argparse.ArgumentParser(description="YOLO modeliyle nesne tespiti")
    a.add_argument("--model", default=MODEL); a.add_argument("--kaynak", required=True, help="resim, klasör, video ya da kamera numarası (0)")
    a.add_argument("--guven", type=float, default=GUVEN); a.add_argument("--kaydet", action="store_true", help="çizilmiş hali sonuc/ klasörüne yaz")
    a.add_argument("--goster", action="store_true", help="resimleri pencerede aç"); a = a.parse_args()
    t, cikti = Tespit(a.model, a.guven), KLASOR / "sonuc"
    if a.kaydet: cikti.mkdir(exist_ok=True)

    yol = Path(a.kaynak)
    if yol.is_dir() or yol.suffix.lower() in RESIM:
        resimler = sorted(p for p in yol.iterdir() if p.suffix.lower() in RESIM) if yol.is_dir() else [yol]
        for p in resimler:
            kare = oku(p) if p.exists() else None
            if kare is None: print(f"{p.name}: açılamadı"); continue
            b = t.bul(kare); print(f"{p.name}: " + (", ".join(f"{ad} %{100 * g:.0f}" for ad, g, _ in b) or "bir şey bulunamadı"))
            if a.kaydet: yaz(cikti / p.name, ciz(kare, b, t.adlar))
            if a.goster: cv2.imshow("tespit", ciz(kare, b, t.adlar)); cv2.waitKey(0)
        return

    canli = a.kaynak.isdigit(); v = cv2.VideoCapture(int(a.kaynak) if canli else a.kaynak)
    if not v.isOpened(): raise SystemExit(f"Kaynak açılamadı: {a.kaynak}")
    yazici, n, bas = None, 0, time.perf_counter()
    while True:
        var, kare = v.read()
        if not var: break
        kare, n = ciz(kare, t.bul(kare), t.adlar), n + 1
        if a.kaydet:
            yazici = yazici or cv2.VideoWriter(str(cikti / "video.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), v.get(cv2.CAP_PROP_FPS) or 25, kare.shape[1::-1])
            yazici.write(kare)
        if canli or a.goster:
            cv2.putText(kare, f"{n / (time.perf_counter() - bas):.0f} kare/sn", (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2); cv2.imshow("tespit (cikis: Q)", kare)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27): break
    if yazici: yazici.release()
    print(f"{n} kare işlendi, saniyede {n / max(time.perf_counter() - bas, 1e-6):.0f} kare")


if __name__ == "__main__":
    main()
