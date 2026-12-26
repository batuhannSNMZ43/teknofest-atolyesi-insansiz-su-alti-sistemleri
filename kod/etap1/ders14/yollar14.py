"""Ders 14, önceki derslerin parçalarını tek görevde birleştirir."""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
for a in ("ders10", "ders08", "ders01"):
    y = str(KOK / "kod" / "etap1" / a)
    if y not in sys.path: sys.path.append(y)
if str(KOK / "kod" / "sim") not in sys.path: sys.path.append(str(KOK / "kod" / "sim"))
CIKTI = KOK / "build" / "ders14"
