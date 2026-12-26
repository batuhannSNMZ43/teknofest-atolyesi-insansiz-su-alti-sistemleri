"""Bütün testleri çalıştırır: python testler.py [--hizli]      --hizli: emülatör ve kamera gerektirenleri atlar"""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KOK = Path(__file__).resolve().parent
E1 = KOK / "kod" / "etap1"
KAMERALI, hizli = {"ders10"}, "--hizli" in sys.argv


def kos(yol, *dosya):
    b = time.time(); r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *dosya], cwd=yol, capture_output=True, text=True, encoding="utf-8", errors="replace", env=os.environ | {"PYTHONUTF8": "1", "QT_QPA_PLATFORM": "offscreen"})
    ozet = next((s for s in reversed(r.stdout.splitlines()) if " in " in s), r.stderr[-300:]); print(f"{'geçti' if not r.returncode else 'KALDI'}  {yol.relative_to(KOK).as_posix():22} {' '.join(dosya):24} {ozet}   ({time.time() - b:.0f} sn)", flush=True)
    if r.returncode: print(r.stdout[-3000:])
    return r.returncode


isler = [(d,) for d in [KOK / "kod" / "sim", KOK / "kod" / "yolo", *sorted(E1.glob("ders*"))] if not (hizli and d.name in KAMERALI)]
isler.append((E1 / "firmware", "test_semalar.py"))
with ThreadPoolExecutor(3) as h: kod = list(h.map(lambda i: kos(*i), isler))
if not hizli:                                                      # emülatörler sırayla çalışır
    kod += [kos(E1 / "firmware", f.name) for f in sorted((E1 / "firmware").glob("test_*.py")) if f.name != "test_semalar.py"]
print("\nHEPSİ GEÇTİ" if not any(kod) else f"\n{sum(map(bool, kod))} grup kaldı"); sys.exit(any(kod))
