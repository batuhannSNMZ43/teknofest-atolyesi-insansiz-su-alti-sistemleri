"""Geçen dersin sorusu: İzmir'de 0,0001 derece boylam farkı kaç metre?"""
import yollar  # noqa: F401
from harita import BOYLAM0, ENLEM0, mesafe
print(f"{mesafe((ENLEM0, BOYLAM0), (ENLEM0, BOYLAM0 + 0.0001)):.1f} metre")
