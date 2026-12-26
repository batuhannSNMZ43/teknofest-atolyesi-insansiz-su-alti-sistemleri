"""STM32 programını derler (make yerine; Windows'ta ek kurulum gerekmesin).

    python derle.py arac            ->  arac/arac.elf
    python derle.py arac --kart     ->  arac/arac_kart.bin   gerçek karta atılacak dosya
"""
import re, subprocess, sys, tempfile
from pathlib import Path

from araclar import bul

BAYRAK = ["-mcpu=cortex-m4", "-mthumb", "-O2", "-ffreestanding", "-fno-tree-loop-distribute-patterns", "-nostdlib", "-Wall"]
KOK = Path(__file__).resolve().parent


def derle(ad, degis=None, cikti=None):
    """degis: {eski: yeni} kaynakta yapılacak değişiklik (aynı programın başka bir sürümü için), cikti: .elf adı."""
    klasor = KOK / ad
    elf = klasor / f"{cikti or ad}.elf"
    with tempfile.TemporaryDirectory() as gecici:
        kaynak = sorted(klasor.glob("*.c"))
        if degis:
            kaynak = [_degistir(k, degis, Path(gecici)) for k in kaynak]
        if not (klasor / "baslangic.c").exists():       # birleşik program kendi vektör tablosunu getirir
            kaynak.append(KOK / "ortak" / "baslangic.c")
        komut = [str(bul("arm-none-eabi-gcc")), *BAYRAK, "-I", str(klasor), "-T", str(KOK / "ortak" / "stm32f4.ld"), *map(str, kaynak),
                 "-lm", "-lc", "-lgcc", "-o", str(elf)]
        r = subprocess.run(komut, capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr)
    return elf


def karta(ad):
    """Gerçek kart için derler. Kart 16 MHz'lik iç saatle çalışır; bazı ders programlarında yazan 72 MHz emülatörün saatidir."""
    metin = (KOK / ad / "main.c").read_text(encoding="utf-8")
    satir = re.search(r"(?m)^#define SAAT_HZ\s+72000000u?.*$", metin)
    elf = derle(ad, {satir[0]: "#define SAAT_HZ 16000000u"} if satir else None, f"{ad}_kart")
    gcc = bul("arm-none-eabi-gcc"); subprocess.run([str(gcc.with_name(gcc.name.replace("gcc", "objcopy"))), "-O", "binary", str(elf), str(elf.with_suffix(".bin"))], check=True)
    return elf.with_suffix(".bin")


def _degistir(yol, degis, hedef):
    metin = yol.read_text(encoding="utf-8")
    for eski, yeni in degis.items():
        if metin.count(eski) != 1:
            raise ValueError(f"{yol.name}: {eski!r} {metin.count(eski)} kez geçiyor")
        metin = metin.replace(eski, yeni)
    (hedef / yol.name).write_text(metin, encoding="utf-8")
    return hedef / yol.name


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    print(karta(sys.argv[1]) if "--kart" in sys.argv else derle(sys.argv[1]))
