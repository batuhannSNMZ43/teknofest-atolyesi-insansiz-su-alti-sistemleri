"""Kendi modelini eğit: resimlerini ve etiketlerini veri/ klasörüne koy, veri.yaml'da sınıf adlarını yaz, çalıştır.

    python egit.py                                   (veri.yaml ile, 60 tur)
    python egit.py --tur 100 --boy 640 --ad gemi     sonuç: modeller/gemi.onnx ve modeller/gemi.pt
"""
import argparse, shutil
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
RESIM = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def denetle(veri_yaml):
    """Eğitime başlamadan önce sık yapılan hataları bulur. Döner: hata listesi."""
    import yaml
    v = yaml.safe_load(Path(veri_yaml).read_text(encoding="utf-8")); kok = Path(v.get("path") or "."); kok = kok if kok.is_absolute() else Path(veri_yaml).parent / kok
    adlar = v["names"]; adlar = list(adlar.values()) if isinstance(adlar, dict) else adlar; hata = []
    for bolum in ("train", "val"):
        g = kok / v[bolum]; e = Path(*["labels" if p == "images" else p for p in g.parts])
        resimler = [p for p in g.glob("*") if p.suffix.lower() in RESIM] if g.exists() else []
        if not resimler: hata.append(f"{g}: hiç resim yok"); continue
        etiketsiz = [p.name for p in resimler if not (e / f"{p.stem}.txt").exists()]
        if len(etiketsiz) == len(resimler): hata.append(f"{e}: hiç etiket yok")
        elif etiketsiz: print(f"not: {bolum} içinde {len(etiketsiz)} resmin etiket dosyası yok, 'nesne yok' sayılacak")
        for p in resimler:
            t = e / f"{p.stem}.txt"
            for i, s in enumerate(t.read_text(encoding="utf-8").splitlines() if t.exists() else [], 1):
                a = s.split()
                if not a: continue
                try: sinif, sayi = int(a[0]), [float(q) for q in a[1:]]
                except ValueError: hata.append(f"{t.name}, satır {i}: sayı olmayan bir şey var"); continue
                if not 0 <= sinif < len(adlar): hata.append(f"{t.name}, satır {i}: sınıf {sinif} ama veri.yaml'da {len(adlar)} ad var")
                if len(sayi) != 4 or not all(0 <= q <= 1 for q in sayi): hata.append(f"{t.name}, satır {i}: dört sayı olmalı, hepsi 0 ile 1 arasında")
    return hata


def main():
    a = argparse.ArgumentParser(description="YOLO modeli eğitir ve ONNX'e çevirir")
    a.add_argument("--veri", default=KLASOR / "veri.yaml"); a.add_argument("--temel", default="yolov8n.pt", help="başlangıç modeli; ilk seferde internetten iner")
    a.add_argument("--tur", type=int, default=60); a.add_argument("--boy", type=int, default=640); a.add_argument("--yigin", type=int, default=16, help="bellek yetmezse küçült: 8, 4")
    a.add_argument("--ad", default="benim_modelim"); a = a.parse_args()
    hata = denetle(a.veri)
    if hata: raise SystemExit("Önce bunları düzelt:\n  " + "\n  ".join(hata[:20]))
    import yaml
    from ultralytics import YOLO
    v = yaml.safe_load(Path(a.veri).read_text(encoding="utf-8")); kok = Path(v.get("path") or ".")
    v["path"] = (kok if kok.is_absolute() else Path(a.veri).resolve().parent / kok).as_posix()      # YOLO göreli yolu başka yerde arar
    tam = KLASOR / "egitim" / f"{a.ad}.yaml"; tam.parent.mkdir(exist_ok=True); tam.write_text(yaml.safe_dump(v, allow_unicode=True), encoding="utf-8")
    m = YOLO(str(a.temel)); m.train(data=str(tam), epochs=a.tur, imgsz=a.boy, batch=a.yigin, project=str(KLASOR / "egitim"), name=a.ad, exist_ok=True, workers=2)
    en_iyi = Path(m.trainer.best); hedef = KLASOR / "modeller"; hedef.mkdir(exist_ok=True)
    shutil.copy(en_iyi, hedef / f"{a.ad}.pt"); shutil.copy(YOLO(str(en_iyi)).export(format="onnx", imgsz=a.boy, simplify=False, opset=12), hedef / f"{a.ad}.onnx")
    o = m.metrics.box; print(f"\nmAP50: {o.map50:.2f}   mAP50-95: {o.map:.2f}\nHazır: modeller/{a.ad}.onnx\nDenemek için: python tespit_et.py --model modeller/{a.ad}.onnx --kaynak 0")


if __name__ == "__main__":
    main()
