"""Döngüdeki donanım denemesi: simülasyondaki yön, emülatördeki STM32'ye verilir; iki komut yan yana basılır."""
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders04")]
import donus  # noqa: E402
from derle import derle  # noqa: E402
from renode import calistir_kerteriz  # noqa: E402

SANIYE = [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]

if __name__ == "__main__":
    donus.dene("pid_kablo")
    girdi = json.loads((donus.CIKTI / "girdi_pid_kablo.json").read_text(encoding="utf-8"))[:220]
    kart = [int(v) / 1000 for v in calistir_kerteriz(derle("kerteriz"), girdi).uart.split()]
    print("süre     yön     bilgisayar   kart")
    for s in SANIYE:
        k = round(s / donus.DT)
        print(f"{s:.1f} sn {girdi[k]['yon'] % 360:6.1f}°   {girdi[k]['komut']:7.2f}   {kart[k]:7.2f}")
    print(f"En büyük fark: {max(abs(a['komut'] - b) for a, b in zip(girdi, kart)):.3f}  ({len(kart)} adım)")
