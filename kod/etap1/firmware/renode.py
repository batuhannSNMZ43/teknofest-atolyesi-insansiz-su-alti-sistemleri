"""Renode'da STM32F4 Discovery kartını başlatır, programı yükler, UART çıktısını ve yazmaçları döndürür."""
import re, shutil, subprocess
from dataclasses import dataclass, field
from pathlib import Path

from araclar import TekEmulator, bul, gecici_klasor



def _baslat(resc, sure=180):
    """Betiği emülatörde çalıştırır, bitmesini bekler. Renode boşluklu ve Türkçe harfli yolları açamaz; program önce sade adlı geçici klasöre kopyalanır."""
    d, betik = resc.parent, resc.read_text(encoding="utf-8")
    elf = re.search(r'sysbus LoadELF @([^"\n]+)', betik)[1]; shutil.copyfile(elf, d / "program.elf")
    resc.write_text(betik.replace(elf, (d / "program.elf").as_posix()), encoding="utf-8")
    with TekEmulator():
        return subprocess.run([str(bul("renode")), "--disable-gui", "--console", "--plain", str(resc)], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=sure)


@dataclass
class Sonuc:
    uart: str
    uart_bayt: bytes = b""
    yazmac: dict = field(default_factory=dict)
    cikti: str = ""


def calistir(elf, sure="0.1", oku=(), uart="usart2"):
    with gecici_klasor() as d:
        cikis = Path(d) / "uart.txt"
        betik = [
            'mach create "stm32"',
            "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl",
            f"sysbus LoadELF @{Path(elf).as_posix()}",
            f"sysbus.{uart} CreateFileBackend @{cikis.as_posix()} true",
            f'emulation RunFor "{sure}"',
            *[f'echo "YAZMAC {a:#010x}"\nsysbus ReadDoubleWord {a:#010x}' for a in oku],
            "quit",
        ]
        resc = Path(d) / "calistir.resc"
        resc.write_text("\n".join(betik) + "\n", encoding="utf-8")
        r = _baslat(resc)
        cikti = r.stdout + r.stderr
        yazmac = {}
        for a in oku:
            m = re.search(rf"YAZMAC {a:#010x}\s+(0x[0-9A-Fa-f]+)", cikti)
            if m: yazmac[a] = int(m.group(1), 16)
        ham = cikis.read_bytes() if cikis.exists() else b""
        return Sonuc(ham.decode("utf-8", errors="replace"), ham, yazmac, cikti)


SENSOR_ADRES = 0x2001C000
SENSOR_ALAN = [("x", "f"), ("y", "f"), ("irtifa", "f"), ("derinlik", "f"), ("yon", "f"),
               ("pil_mv", "I"), ("durum", "I"), ("bayrak", "I")]


def calistir_hil(elf, adimlar, adim_sn=0.05, uart="usart2"):
    """Döngüdeki donanım (HIL): her adımda simülatörün sensör değerlerini kartın belleğine yazar,
    kartı adim_sn kadar çalıştırır. adimlar: [{"x", "y", "irtifa", "derinlik", "yon", "pil_mv", "durum", "bayrak"}, ...]"""
    import struct
    with gecici_klasor() as d:
        cikis = Path(d) / "uart.bin"
        betik = ['mach create "stm32"',
                 "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl",
                 f"sysbus LoadELF @{Path(elf).as_posix()}",
                 f"sysbus.{uart} CreateFileBackend @{cikis.as_posix()} true"]
        for a in adimlar:
            for i, (ad, tur) in enumerate(SENSOR_ALAN):
                deger = struct.unpack("<I", struct.pack("<" + tur, a[ad]))[0]
                betik.append(f"sysbus WriteDoubleWord {SENSOR_ADRES + 4 * i:#010x} {deger:#010x}")
            betik.append(f'emulation RunFor "{adim_sn}"')
        betik.append("quit")
        resc = Path(d) / "hil.resc"
        resc.write_text("\n".join(betik) + "\n", encoding="utf-8")
        r = _baslat(resc, 600)
        ham = cikis.read_bytes() if cikis.exists() else b""
        return Sonuc(ham.decode("latin-1"), ham, {}, r.stdout + r.stderr)


GAUSS = 0.01 * (1 / 0.00014) / 8192   # µT -> modelin gauss'u: model 8192 sayım/gauss, veri sayfası 0,14 mgauss/sayım


def calistir_pusula(elf, alanlar, adim_sn=0.05, uart="usart2"):
    """Karta I2C hattından bir LSM9DS1 manyetometre modeli bağlar; her adımda alanı (µT) değiştirip kartı çalıştırır."""
    with gecici_klasor() as d:
        cikis, sensor = Path(d) / "uart.txt", Path(d) / "pusula.repl"
        sensor.write_text("pusula: Sensors.LSM9DS1_Magnetic @ i2c1 0x1e\n", encoding="utf-8")
        betik = ['mach create "stm32"',
                 "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl",
                 f"machine LoadPlatformDescription @{sensor.as_posix()}",
                 f"sysbus LoadELF @{Path(elf).as_posix()}",
                 f"sysbus.{uart} CreateFileBackend @{cikis.as_posix()} true"]
        betik.append('emulation RunFor "0.02"')        # açılış: ilk ölçüm ilk adımın içine düşsün
        for x, y in alanlar:
            betik += [f"sysbus.i2c1.pusula MagneticX {x * GAUSS:.6f}", f"sysbus.i2c1.pusula MagneticY {y * GAUSS:.6f}",
                      f'emulation RunFor "{adim_sn}"']
        resc = Path(d) / "pusula.resc"
        resc.write_text("\n".join(betik + ["quit"]) + "\n", encoding="utf-8")
        r = _baslat(resc)
        ham = cikis.read_bytes() if cikis.exists() else b""
        return Sonuc(ham.decode("utf-8", errors="replace"), ham, {}, r.stdout + r.stderr)


def calistir_kerteriz(elf, adimlar, adim_sn=0.02, oku=(), uart="usart2"):
    """Döngüdeki donanım: her 20 ms'de simülatörün hedef, yön ve dönüş hızını kartın belleğine yazar.
    adimlar: [{"hedef", "yon", "hiz"}, ...]; oku: sonda okunacak yazmaç adresleri."""
    import struct
    kelime = lambda v: struct.unpack("<I", struct.pack("<f", v))[0]  # noqa: E731
    with gecici_klasor() as d:
        cikis = Path(d) / "uart.txt"
        yaz = lambda a: [f"sysbus WriteDoubleWord {SENSOR_ADRES + 4 * i:#010x} {kelime(a[ad]):#010x}"  # noqa: E731
                         for i, ad in enumerate(("hedef", "yon", "hiz"))]
        betik = ['mach create "stm32"',
                 "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl",
                 f"sysbus LoadELF @{Path(elf).as_posix()}",
                 f"sysbus.{uart} CreateFileBackend @{cikis.as_posix()} true",
                 *yaz(adimlar[0]), 'emulation RunFor "0.01"']          # yazma anı, kartın okuma anlarının ortasına düşsün
        for a in adimlar:
            betik += yaz(a) + [f'emulation RunFor "{adim_sn}"']
        betik += [f'echo "YAZMAC {a:#010x}"\nsysbus ReadDoubleWord {a:#010x}' for a in oku] + ["quit"]
        resc = Path(d) / "kerteriz.resc"
        resc.write_text("\n".join(betik) + "\n", encoding="utf-8")
        r = _baslat(resc)
        cikti, yazmac = r.stdout + r.stderr, {}
        for a in oku:
            m = re.search(rf"YAZMAC {a:#010x}\s+(0x[0-9A-Fa-f]+)", cikti)
            if m: yazmac[a] = int(m.group(1), 16)
        ham = cikis.read_bytes() if cikis.exists() else b""
        return Sonuc(ham.decode("utf-8", errors="replace"), ham, yazmac, cikti)


def calistir_irtifa(elf, olcumler, adim_sn=0.1, oku=(), uart="usart2", sonar="usart3"):
    """Döngüdeki donanım: her ölçümü sonarın seri hattından (USART3) bayt bayt karta yollar. olcumler: metre listesi."""
    with gecici_klasor() as d:
        cikis = Path(d) / "uart.txt"
        betik = ['mach create "stm32"',
                 "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl",
                 f"sysbus LoadELF @{Path(elf).as_posix()}",
                 f"sysbus.{uart} CreateFileBackend @{cikis.as_posix()} true",
                 'emulation RunFor "0.01"']
        for m in olcumler:
            betik += [f"sysbus.{sonar} WriteChar {ord(c):#04x}" for c in f"R{round(m * 1000)}\r"]
            betik.append(f'emulation RunFor "{adim_sn}"')
        betik += [f'echo "YAZMAC {a:#010x}"\nsysbus ReadDoubleWord {a:#010x}' for a in oku] + ["quit"]
        resc = Path(d) / "irtifa.resc"
        resc.write_text("\n".join(betik) + "\n", encoding="utf-8")
        r = _baslat(resc)
        cikti, yazmac = r.stdout + r.stderr, {}
        for a in oku:
            m = re.search(rf"YAZMAC {a:#010x}\s+(0x[0-9A-Fa-f]+)", cikti)
            if m: yazmac[a] = int(m.group(1), 16)
        ham = cikis.read_bytes() if cikis.exists() else b""
        return Sonuc(ham.decode("utf-8", errors="replace"), ham, yazmac, cikti)


ITICI_YAZMAC = (0x40010034, 0x40010038, 0x4001003C, 0x40010040, 0x4000043C, 0x40000440)   # TIM1 CCR1-4, TIM3 CCR3-4


def calistir_iticiler(elf, komutlar, acilis=2.1, adim_sn=0.06):
    """Her (ileri, yan, dönüş, dikey) komutunu kartın belleğine yazar; altı iticinin darbe genişliğini (µs) okur.
    İlk satır: açılıştan hemen sonra, komut verilmişken okunan değerler (ESC bekleme süresi)."""
    import struct
    yaz = lambda k: [f"sysbus WriteDoubleWord {SENSOR_ADRES + 4 * i:#010x} {struct.unpack('<I', struct.pack('<f', v))[0]:#010x}"  # noqa: E731
                     for i, v in enumerate(k)]
    oku = lambda n: [f'echo "DARBE {n}.{i}"\nsysbus ReadDoubleWord {a:#010x}' for i, a in enumerate(ITICI_YAZMAC)]  # noqa: E731
    with gecici_klasor() as d:
        betik = ['mach create "stm32"', "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl",
                 f"sysbus LoadELF @{Path(elf).as_posix()}", *yaz(komutlar[0]), 'emulation RunFor "0.5"', *oku(0),
                 f'emulation RunFor "{acilis - 0.5}"']
        for n, k in enumerate(komutlar, 1):
            betik += yaz(k) + [f'emulation RunFor "{adim_sn}"'] + oku(n)
        resc = Path(d) / "iticiler.resc"
        resc.write_text("\n".join(betik + ["quit"]) + "\n", encoding="utf-8")
        r = _baslat(resc)
        cikti = r.stdout + r.stderr
        bul = {(int(a), int(b)): int(v, 16) for a, b, v in re.findall(r"DARBE (\d+)\.(\d)\s+(0x[0-9A-Fa-f]+)", cikti)}
        return [[bul[n, i] for i in range(6)] for n in range(len(komutlar) + 1)]


def calistir_bekci(elf, olaylar, sure, uart="usart2", hat="usart3"):
    """Jetson'dan gelen satırları (USART3) ve su sensörünü (PC0) zamanında karta verir; kartın yazdığı satırları döndürür.
    olaylar: [(an_sn, "G60\\r" | "X" | "su"), ...] zaman sırasıyla."""
    with gecici_klasor() as d:
        cikis = Path(d) / "uart.txt"
        betik = ['mach create "stm32"', "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl",
                 f'macro reset "sysbus LoadELF @{Path(elf).as_posix()}"', "runMacro $reset",
                 "sysbus.nvic Frequency 16000000",      # kart 16 MHz'lik iç saatle çalışır; emülatörün varsayılanı 72 MHz
                 f"sysbus.{uart} CreateFileBackend @{cikis.as_posix()} true"]
        t = 0.0
        for an, ne in olaylar:
            if an > t:
                betik.append(f'emulation RunFor "{an - t:.4f}"'); t = an
            betik += ["sysbus.gpioPortC OnGPIO 0 true"] if ne == "su" else [f"sysbus.{hat} WriteChar {ord(c):#04x}" for c in ne]
        betik += [f'emulation RunFor "{sure - t:.4f}"', "quit"]
        resc = Path(d) / "bekci.resc"
        resc.write_text("\n".join(betik) + "\n", encoding="utf-8")
        r = _baslat(resc)
        ham = cikis.read_bytes() if cikis.exists() else b""
        return Sonuc(ham.decode("utf-8", errors="replace"), ham, {}, r.stdout + r.stderr)
