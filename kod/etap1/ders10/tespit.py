import math
from pathlib import Path

import cv2
import numpy as np


def renk_duzelt(kare):
    """Kırmızıyı ortalamaya çek, sonra parlaklığı bölge bölge aç (CLAHE)."""
    b, g, r = [k.astype(np.float32) for k in cv2.split(kare)]
    r = np.clip(r * min(2.5, g.mean() / max(r.mean(), 1)), 0, 255)
    kare = cv2.merge([b, g, r]).astype(np.uint8)
    l, a, bb = cv2.split(cv2.cvtColor(kare, cv2.COLOR_BGR2LAB))
    l = cv2.createCLAHE(2.0, (8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge([l, a, bb]), cv2.COLOR_LAB2BGR)


def kirmizi_maske(kare):
    hsv = cv2.cvtColor(kare, cv2.COLOR_BGR2HSV)
    alt = cv2.inRange(hsv, (0, 110, 60), (14, 255, 255))
    ust = cv2.inRange(hsv, (165, 110, 60), (180, 255, 255))
    return alt | ust


def renkle_bul(kare):
    maske = cv2.morphologyEx(kirmizi_maske(kare), cv2.MORPH_CLOSE, np.ones((15, 15)))
    sekiller, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    buyuk = [s for s in sekiller if cv2.contourArea(s) > 400]
    return [cv2.boundingRect(s) for s in buyuk]


def beyaz_var(kare, kutu):
    x, y, en, boy = kutu
    hsv = cv2.cvtColor(kare[y:y + boy, x:x + en], cv2.COLOR_BGR2HSV)
    beyaz = (hsv[..., 1] < 70) & (hsv[..., 2] > 130)
    return beyaz.mean() > 0.15


MODEL = Path(__file__).resolve().parents[2] / "yolo" / "modeller" / "obje.onnx"


class Model:
    """Eğittiğimiz ağ: bilgisayarda eğitildi, ONNX olarak Jetson'a taşınır."""
    def __init__(self, yol=MODEL, boy=416):
        import onnxruntime as ort
        self.ag, self.boy = ort.InferenceSession(str(yol), providers=["CPUExecutionProvider"]), boy

    def bul(self, kare, esik=0.5):
        h, w = kare.shape[:2]
        o = self.boy / max(h, w)
        kucuk = cv2.resize(kare, (round(w * o), round(h * o)))
        ust, sol = (self.boy - kucuk.shape[0]) // 2, (self.boy - kucuk.shape[1]) // 2
        tuval = np.full((self.boy, self.boy, 3), 114, np.uint8)
        tuval[ust:ust + kucuk.shape[0], sol:sol + kucuk.shape[1]] = kucuk
        giris = tuval[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
        cikti = self.ag.run(None, {self.ag.get_inputs()[0].name: giris})[0][0].T
        cikti = cikti[cikti[:, 4] > esik]
        kutular = [[(x - en / 2 - sol) / o, (y - boy / 2 - ust) / o, en / o, boy / o] for x, y, en, boy, _ in cikti]
        kalan = cv2.dnn.NMSBoxes(kutular, cikti[:, 4].tolist(), esik, 0.45) if kutular else []
        return [(kutular[i], float(cikti[i, 4])) for i in np.array(kalan).flatten()]


class Kararli:
    """Son beş karenin en az üçünde görmeden 'buldum' deme."""
    def __init__(self, gereken=3, pencere=5):
        self.gereken, self.pencere, self.son = gereken, pencere, []

    def ekle(self, goruldu):
        self.son = (self.son + [goruldu])[-self.pencere:]
        return sum(self.son) >= self.gereken


KAMERA_ACISI, KAMERA_EGIM = 62, 18.2      # dikey görüş açısı ve aşağı bakış, derece


def haritaya(px, py, w, h, x, y, yon, irtifa):
    """Görüntüdeki noktayı, dipteki yerine çevirir. Dip düz kabul edilir."""
    f = h / 2 / math.tan(math.radians(KAMERA_ACISI / 2))
    asagi = math.atan2(py - h / 2, f)
    egim = math.radians(KAMERA_EGIM) + asagi
    if egim < math.radians(3):
        return None                         # ufka yakın: uzaklık bilinemez
    ileri = irtifa / math.tan(egim)
    sag = math.hypot(ileri, irtifa) * (px - w / 2) / math.hypot(f, py - h / 2)
    ileri += 0.33                           # kamera, aracın ortasından 33 cm önde
    a = math.radians(yon)
    return x + ileri * math.cos(a) - sag * math.sin(a), y + ileri * math.sin(a) + sag * math.cos(a)
