"""Dışarıdan kurulan iki aracı bulur: ARM derleyicisi ve Renode emülatörü. Bulunamazsa ne yapılacağını söyler."""
import os, shutil, socket, tempfile, time
from pathlib import Path

NEREDE = {
    "arm-none-eabi-gcc": ("ARM_GCC", "ARM derleyicisi (Arm GNU Toolchain)", ["armgcc/bin/arm-none-eabi-gcc.exe", "armgcc/bin/arm-none-eabi-gcc"]),
    "renode": ("RENODE", "Renode emülatörü", ["renode/renode.exe", "renode/renode"]),
}


def bul(ad):
    """Sırayla bakar: ortam değişkeni, PATH, araclar/ klasörleri."""
    degisken, uzun, yerler = NEREDE[ad]
    adaylar = [os.environ.get(degisken), shutil.which(ad)] + [k / y for k in (Path(__file__).resolve().parents[3] / "araclar", Path("D:/araclar"), Path("C:/araclar")) for y in yerler]
    for a in adaylar:
        if a and Path(a).is_file(): return Path(a)
    raise SystemExit(f"{uzun} bulunamadı. Kur ve PATH'e ekle ya da {degisken} ortam değişkenine programın tam yolunu yaz. Ayrıntı: README, Kurulum.")


def gecici_klasor():
    """Adında boşluk ya da Türkçe harf olmayan geçici klasör (Renode öbürlerini açamaz)."""
    sade = lambda y: y and y.isascii() and " " not in y  # noqa: E731
    yer = next((y for y in (tempfile.gettempdir(), os.environ.get("PUBLIC"), "/tmp") if sade(y) and Path(y).is_dir()), None)
    return tempfile.TemporaryDirectory(dir=yer)


class TekEmulator:
    """İki Renode aynı anda açılınca ortak dosyası yüzünden ikisi de kapanıyor; bu yüzden sırayla çalışırlar."""
    def __enter__(self):
        soylendi = False
        while True:
            self.s = socket.socket()
            try: self.s.bind(("127.0.0.1", 47613)); return self
            except OSError:
                self.s.close()
                if not soylendi: print("başka bir emülatör açık, bitmesini bekliyorum...", flush=True); soylendi = True
                time.sleep(0.5)

    def __exit__(self, *a): self.s.close()
