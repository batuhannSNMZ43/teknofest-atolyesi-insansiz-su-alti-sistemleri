"""Manyetometre modeli (simülasyon): Dünya'nın yatay alanı ile aracın kendi alanının toplamını ölçer.

Gövde eksenleri: x burun yönünde, y sağda. yon: 0 = kuzey, saat yönünde artar. Birim: mikrotesla (µT)."""
import math

import numpy as np

YATAY_ALAN = 25.0        # Türkiye'de Dünya'nın yatay manyetik alanı, yaklaşık


class Manyetometre:
    def __init__(self, kayma=(0.0, 0.0), tohum=0, gurultu=0.25):
        self.kayma, self.gurultu, self.rng = kayma, gurultu, np.random.default_rng(tohum)

    def oku(self, yon):
        a, r = math.radians(yon), self.rng
        x = YATAY_ALAN * math.cos(a) + self.kayma[0] + r.normal(0, self.gurultu)
        y = -YATAY_ALAN * math.sin(a) + self.kayma[1] + r.normal(0, self.gurultu)
        return round(float(x), 2), round(float(y), 2)
