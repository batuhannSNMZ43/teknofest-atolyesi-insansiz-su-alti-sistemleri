"""Önceki derslerin kodu: paket (ders 2), kamera ve model (ders 10), harita ve görev düğmeleri (ders 11)."""
import sys
from pathlib import Path
KOK = Path(__file__).resolve().parents[3]
for a in ("ders11", "ders10", "ders02"):
    y = str(KOK / "kod" / "etap1" / a)
    if y not in sys.path: sys.path.append(y)
CIKTI = KOK / "build" / "ders12"
