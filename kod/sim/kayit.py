"""Simülasyon kaydı: her satır bir zaman adımı (JSON Lines). Video bu kayıttan çizilir."""
import bisect
import json
from pathlib import Path


def yaz(yol, satirlar):
    Path(yol).write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")


def oku(yol):
    return [json.loads(l) for l in Path(yol).read_text(encoding="utf-8").splitlines() if l.strip()]


def ornekle(satirlar, t):
    """t anındaki satır: t'den önceki en yakın satır; sınır dışında ilk ya da son satır."""
    zamanlar = [s["t"] for s in satirlar]
    i = bisect.bisect_right(zamanlar, t) - 1
    return satirlar[max(0, min(i, len(satirlar) - 1))]
