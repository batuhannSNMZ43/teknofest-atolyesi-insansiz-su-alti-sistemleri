"""Döngüdeki donanım denemesi: sonar satırları emülatördeki STM32'ye seri hattan gider; iki komut yan yana basılır."""
import json, sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders05")]
import ucus  # noqa: E402
from derle import derle  # noqa: E402
from irtifa import IrtifaPID, SonarFiltre  # noqa: E402
from renode import calistir_irtifa  # noqa: E402

if __name__ == "__main__":
    ucus.DENEME["irtifa"]()
    adim = json.loads((ucus.CIKTI / "girdi_irtifa.json").read_text(encoding="utf-8"))[:200]
    filtre, pid = SonarFiltre(), IrtifaPID(ucus.KP, ucus.KI, ucus.KD)      # kart gibi: ikisi de sıfırdan başlar
    for a in adim:
        a["komut"] = pid.hesapla(ucus.HEDEF, filtre.ekle(a["olcum"]))
    kart = [int(v) / 1000 for v in calistir_irtifa(derle("irtifa"), [a["olcum"] for a in adim]).uart.split()]
    yanlis = next(i for i, a in enumerate(adim) if i > 5 and a["olcum"] < 1)
    print("sonar satırı   bilgisayar    kart")
    for i in range(yanlis - 2, yanlis + 4):
        print(f"R{round(adim[i]['olcum'] * 1000):<12} {adim[i]['komut']:9.2f} {kart[i]:8.2f}")
    print(f"En büyük fark: {max(abs(a['komut'] - k) for a, k in zip(adim, kart)):.3f}  ({len(kart)} ölçüm)")
