"""Ders 13, önceki derslerin parçalarını birleştirir."""
import sys
from pathlib import Path
KOK = Path(__file__).resolve().parents[3]
sys.path.append(str(KOK / "kod" / "etap1" / "ders12"))
import yollar  # noqa: E402,F401
CIKTI = KOK / "build" / "ders13"
