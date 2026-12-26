"""Küçük bir YOLO ağını sıfırdan eğitir ve ONNX'e çevirir (hazır ağırlık indirilmez)."""
import os, shutil, sys
os.environ.update(YOLO_OFFLINE="True", YOLO_AUTOINSTALL="False")
from ultralytics import YOLO

from veri_uret import KOK, VERI

if __name__ == "__main__":
    tur = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    model = YOLO("yolov8n.yaml")
    model.train(data=str(VERI / "veri.yaml"), epochs=tur, imgsz=416, batch=16, amp=False, workers=2, cache=True, plots=False, project=str(KOK / "build" / "ders10"), name="egitim", exist_ok=True, seed=1, patience=0, close_mosaic=10)
    onnx = YOLO(str(KOK / "build" / "ders10" / "egitim" / "weights" / "best.pt")).export(format="onnx", imgsz=416, simplify=False, opset=12)
    shutil.copy(onnx, KOK / "kod" / "yolo" / "modeller" / "obje.onnx"); print("bitti")
