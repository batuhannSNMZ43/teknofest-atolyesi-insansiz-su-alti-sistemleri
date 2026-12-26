import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sim"))
from manyetik import Manyetometre  # noqa: E402


@pytest.fixture
def tam_tur():
    """Araç yerinde döner, sensör her 3 derecede bir okur."""
    return lambda kayma, son=360: [Manyetometre(kayma, tohum=1).oku(yon) for yon in range(0, son, 3)]
