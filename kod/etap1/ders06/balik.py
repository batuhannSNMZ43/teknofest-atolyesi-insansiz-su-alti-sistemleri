"""Ders 6: geçen dersin balığı (üç yanlış ölçüm arka arkaya), eski ve yeni filtreyle. Çıktı: build/ders05/egri_balik_<ad>.json"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "ders05")]
import irtifa  # noqa: E402
import ucus  # noqa: E402
from sonar import SonarFiltre  # noqa: E402

FILTRE = {"eski": irtifa.SonarFiltre, "yeni": SonarFiltre}


def dene(ad, filtre):
    d = ucus.Durum(x=2.0, y=12.0, z=ucus.DIP - ucus.HEDEF)
    return ucus.uc(ad, d, 12.0, ucus.pid(dengede=True), filtre=FILTRE[filtre](), balik=3)["oynama"]


def tepe(ad):
    d = ucus.Durum(x=12.0, y=12.0, z=ucus.DIP - ucus.HEDEF)
    return ucus.uc(ad, d, 28.0, ucus.pid(dengede=True), tepe=ucus.TEPE, ileri=0.5, filtre=SonarFiltre(), yanlis=0.10)


if __name__ == "__main__":
    for ad in FILTRE:
        print(f"{ad.capitalize()} filtre: araç {100 * dene('balik_' + ad, ad):.0f} cm oynadı")
