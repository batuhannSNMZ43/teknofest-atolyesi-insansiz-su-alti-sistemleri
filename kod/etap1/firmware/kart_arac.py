"""Birleşik programı (arac.elf) emülatördeki STM32'de adım adım çalıştırır: with Kart() as k: k.ilerle(0.05); k.oku()

Jetson, GPS ve sonar satırları gerçek kartta olduğu gibi seri hatlardan, pusula ve derinlik I2C hattından gider.
"""
import math, re, shutil, socket, subprocess, sys, time
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK.parent / "ders02")]
from araclar import TekEmulator, bul, gecici_klasor  # noqa: E402
from derle import derle  # noqa: E402
from renode import GAUSS  # noqa: E402


def imzala(govde):
    """'K,60,0,0,300' -> '$K,60,0,0,300*HH\\r' (HH: harflerin XOR'u)"""
    t = 0
    for c in govde.encode(): t ^= c
    return f"${govde}*{t:02X}\r"


def bos_kapi():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


class Kart:
    def __init__(self, elf=None): self.elf = elf or derle("arac")

    def __enter__(self):
        self.kilit = TekEmulator().__enter__(); self.gecici = gecici_klasor(); d = Path(self.gecici.name)
        kapi, hat = bos_kapi(), bos_kapi(); self.gunluk = open(d / "renode.txt", "w+", encoding="utf-8", errors="replace")
        self.p = subprocess.Popen([str(bul("renode")), "--disable-gui", "--plain", "-P", str(kapi)], cwd=d, stdin=subprocess.DEVNULL, stdout=self.gunluk, stderr=self.gunluk)
        for _ in range(200):
            try: self.s = socket.create_connection(("127.0.0.1", kapi), timeout=60); break
            except OSError: time.sleep(0.1)
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.no, self.kalan = 0, b""
        shutil.copyfile(self.elf, d / "program.elf"); shutil.copyfile(KOK / "arac" / "ms5837.cs", d / "ms5837.cs")      # Renode boşluklu yolu açamaz
        (d / "sensor.repl").write_text("pusula: Sensors.LSM9DS1_Magnetic @ i2c1 0x1e\n\nbasinc: Sensors.MS5837 @ i2c1 0x76\n\nkablolar: Sensors.Kablolar @ i2c1 0x01\n", encoding="utf-8")
        self.komut("logLevel 3", "include @ms5837.cs", 'mach create "arac"',
                   "machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl", "machine LoadPlatformDescription @sensor.repl",
                   "sysbus LoadELF @program.elf", "sysbus.nvic Frequency 16000000", f'emulation CreateServerSocketTerminal {hat} "kablo" false', "connector Connect sysbus.usart2 kablo")
        self.kablo = socket.create_connection(("127.0.0.1", hat), timeout=10); self.kablo.settimeout(0.002)
        self.komut(*self.yon(0), *self.derinlik(0))
        return self

    def __exit__(self, *a):
        try: self.s.sendall(b"quit\n"); self.p.wait(10)
        except Exception: self.p.kill()
        self.s.close(); self.kablo.close(); self.gunluk.close(); self.gecici.cleanup(); self.kilit.__exit__()

    def komut(self, *satirlar):
        """Emülatöre komut yollar, hepsi bitince ekrana yazdıklarını döndürür."""
        self.no += 1; im = f"BITTI{self.no}."
        self.s.sendall(("\n".join(satirlar) + f'\necho "{im}"\n').encode())
        ham = b""
        while not re.search(rb"(?m)^" + re.escape(im.encode()), ham.replace(b"\r", b"")): 
            try: v = self.s.recv(65536)
            except ConnectionError: v = b""
            if not v: self.gunluk.seek(0); raise RuntimeError("emülatör kapandı:\n" + self.gunluk.read()[-1500:])
            ham += v
        return ham.decode("utf-8", "replace")

    # Aşağıdakiler emülatör komutu üretir; adim() hepsini tek seferde yollar.
    @staticmethod
    def yon(derece, mt=25.0):
        a = math.radians(derece); return [f"sysbus.i2c1.pusula MagneticX {mt * math.cos(a) * GAUSS:.6f}", f"sysbus.i2c1.pusula MagneticY {-mt * math.sin(a) * GAUSS:.6f}"]

    @staticmethod
    def derinlik(m): return [f"sysbus.i2c1.basinc Paskal {101325 + 1025 * 9.81 * m:.1f}"]

    @staticmethod
    def hat(uart, satir): return [f'sysbus.i2c1.kablolar Yolla "{uart}" "{satir.encode().hex()}"']

    def jetson(self, satir): return self.hat("usart2", satir)

    def gps(self, satir): return self.hat("usart3", satir + "\r")

    def sonar(self, m): return self.hat("uart4", f"R{round(m * 1000)}\r")

    @staticmethod
    def su(var): return [f"sysbus.gpioPortC OnGPIO 1 {'true' if var else 'false'}"]

    def adim(self, sn, *komutlar):
        """Komutları uygular, kartı sn saniye çalıştırır. Döner: altı ESC darbesi (mikrosaniye): ön sol, ön sağ, arka sol, arka sağ, dikey 1, dikey 2"""
        c = self.komut(*sum(komutlar, []), f'emulation RunFor "{sn:.4f}"', "sysbus.i2c1.kablolar Darbeler")
        return [int(v) for v in re.search(r"DARBE:([\d;]+)", c)[1].split(";")[:6]]

    def oku(self):
        """Son okumadan beri kartın Jetson'a yolladığı telemetri paketleri."""
        from telemetri import BASLIK, PAKET_BOYU, akistan_ayikla
        try:
            while True: self.kalan += self.kablo.recv(4096)
        except (TimeoutError, socket.timeout): pass
        p = akistan_ayikla(self.kalan); i = self.kalan.rfind(BASLIK)
        self.kalan = self.kalan[i:] if i >= 0 and len(self.kalan) - i < PAKET_BOYU else self.kalan[-1:] if self.kalan[-1:] == BASLIK[:1] else b""
        return p


def gga(x, y, uydu=10, hdop=0.9, enlem0=40.0, boylam0=29.0):
    """Başlangıca göre metre cinsinden yerden, GPS alıcısının yolladığı GGA satırını üretir."""
    e, b = enlem0 + x / 111320, boylam0 + y / (111320 * math.cos(math.radians(enlem0)))
    dd = lambda v, n: f"{int(v):0{n}d}{(v - int(v)) * 60:08.5f}"  # noqa: E731
    return imzala(f"GPGGA,120000,{dd(e, 2)},N,{dd(b, 3)},E,1,{uydu:02d},{hdop:.1f},0.0,M,0.0,M,,")[:-1]
