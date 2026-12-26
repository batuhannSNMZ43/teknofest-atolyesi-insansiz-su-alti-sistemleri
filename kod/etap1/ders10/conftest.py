import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pytest


@pytest.fixture(scope="session")
def sinav():
    """Modelin hiç görmediği 200 görüntü; yoksa simülasyondan üretilir (bir dakika kadar sürer)."""
    from veri_uret import VERI, uret
    if len(list((VERI / "images" / "sinav").glob("*.jpg"))) < 200: uret("sinav", 200, 3)
    return VERI
