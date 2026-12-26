"""Dört komutu emülatördeki STM32'ye verir; altı iticinin darbe genişliğini karttan okuyup basar."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from derle import derle  # noqa: E402
from renode import calistir_iticiler  # noqa: E402

KOMUT = {"dur": (0, 0, 0, 0), "ileri": (0.6, 0, 0, 0), "sağa kay": (0, 0.6, 0, 0), "sağa dön": (0, 0, 0.6, 0),
         "yüksel": (0, 0, 0, 0.6), "ileri + sağ": (1.0, 0.4, 0, 0)}

if __name__ == "__main__":
    _, *darbe = calistir_iticiler(derle("iticiler"), list(KOMUT.values()))
    print("             ön    ön    arka  arka")
    print("komut        sol   sağ   sol   sağ   dikey")
    for ad, d in zip(KOMUT, darbe):
        print(f"{ad:11}", *[f"{v:5}" for v in d[:5]])
