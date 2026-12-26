"""İnternetsiz harita: temsilî koyun resmi (kıyı, iskele, derinlik çizgileri). 20 piksel = 1 metre."""
import cv2, numpy as np

KUZEY, DOGU, OLCEK = (-24, 64), (-30, 100), 20       # resmin kapsadığı yer, metre


def ciz():
    h, w = (KUZEY[1] - KUZEY[0]) * OLCEK, (DOGU[1] - DOGU[0]) * OLCEK
    k = (KUZEY[1] - np.arange(h) / OLCEK)[:, None]; d = (DOGU[0] + np.arange(w) / OLCEK)[None, :]
    kiyi = 1.6 * np.sin(d / 7.0) + 1.1 * np.sin(d / 3.1 + 1) - 2.6
    der = np.clip((k - kiyi) * 0.42 + 0.8 * np.sin(d / 11 + k / 9) + 0.5 * np.sin(k / 5 - d / 14), 0, 14)
    kara = (k < kiyi)
    r = np.zeros((h, w, 3), np.float32); o = np.clip(der / 13, 0, 1)[..., None] ** 0.7
    r[:] = np.array([204, 176, 118]) * (1 - o) + np.array([110, 62, 22]) * o                    # BGR: sığ -> derin
    for s in (1, 2, 4, 6, 8, 10, 12):                                                             # derinlik çizgileri
        g = np.abs(der - s) / (np.abs(np.gradient(der, axis=0)) + np.abs(np.gradient(der, axis=1)) + 1e-6)
        r[(g < 0.9) & ~kara] += 26
    r[np.broadcast_to(kara, r.shape[:2])] = (150, 196, 216)
    ic = np.broadcast_to(k < kiyi - 3.0 + 0.4 * np.sin(d * 1.7), r.shape[:2]); r[ic] = (92, 132, 108)
    r = cv2.GaussianBlur(np.clip(r, 0, 255).astype(np.uint8), (5, 5), 0)
    px = lambda kk, dd: (int((dd - DOGU[0]) * OLCEK), int((KUZEY[1] - kk) * OLCEK))  # noqa: E731
    cv2.rectangle(r, px(1.4, -0.9), px(-5, 0.9), (70, 104, 140), -1); cv2.rectangle(r, px(1.4, -0.9), px(-5, 0.9), (44, 68, 96), 3)
    for a in np.arange(-4.6, 1.4, 0.6): cv2.line(r, px(a, -0.9), px(a, 0.9), (50, 78, 110), 2)
    return r


if __name__ == "__main__":
    from pathlib import Path
    y = Path(__file__).resolve().parents[3] / "build" / "ders11" / "harita.png"; y.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(".png", ciz())[1].tofile(str(y)); print(y)
