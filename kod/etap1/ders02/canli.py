"""Ders 2 · Tam zincir (simülasyon):
araç simülatörü → sensör değerleri → STM32 (Renode, gerçek derlenmiş program) → UART baytları → kablo (bağlantı ve
parazit) → Jetson'daki çözücü → kıyıdaki komuta kontrol ekranı.

Kullanım:  python canli.py            (bütün senaryolar)
Çıktı:     build/ders02/sim_<ad>.jsonl  ve  sim_<ad>.txt
"""
import hashlib, json, math, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
for yol in (KOK / "kod" / "sim", KOK / "kod" / "etap1" / "ders01", KOK / "kod" / "etap1" / "firmware", Path(__file__).parent):
    sys.path.insert(0, str(yol))
from arac import Durum, adim  # noqa: E402
from ilk_dalis import kutle_farki, derinlik_tut, yon_tut, hiz_tut, OBJE  # noqa: E402
from derle import derle  # noqa: E402
from renode import calistir_hil  # noqa: E402
from telemetri import coz, PAKET_BOYU  # noqa: E402
from kablo import parazit, coz_crcsiz, ulasir  # noqa: E402

CIKTI = KOK / "build" / "ders02"
DEVRE = json.loads((KOK / "kod" / "sim" / "devre.json").read_text(encoding="utf-8"))
STM_TX, JET_RX = "stm.PA2 · USART2_TX", "jet.pin 10 · UART1_RXD"
TX_TX = {"u_tx": {"b": STM_TX}, "u_rx": {"a": JET_RX, "b": "stm.PA3 · USART2_RX"}}
PAKET_SN, ACILIS_SN = 0.05, 0.25         # 20 Hz; emülatördeki kart ilk paketi ~0,25 sn sonra gönderir
SURE = 16.0
PARAZIT, PARAZIT_TOHUM = 0.0004, 107       # her 2500 baytta bir bit; tohumlu, hep aynı


class Kayitci:
    """Simülasyon kaydı: build/ders02/sim_<ad>.jsonl (video bunu oynatır) ve .txt (terminal çıktısı)."""
    def __init__(self):
        self.satirlar, self.terminal = [], []

    def bitir(self, ad):
        CIKTI.mkdir(parents=True, exist_ok=True)
        (CIKTI / f"sim_{ad}.jsonl").write_text("".join(json.dumps(s) + "\n" for s in self.satirlar), encoding="utf-8")
        (CIKTI / f"sim_{ad}.txt").write_text("\n".join(self.terminal) + "\n", encoding="utf-8")
        for satir in self.terminal:
            print(satir)


def arac_yolu(sure=SURE, tohum=2):
    """Nötr araç dalar ve objeye ilerler: her 20 ms'lik adımın durumu, sensörü ve itkisi."""
    from sensorler import Sensorler
    p, s = kutle_farki(0.0), Sensorler(tohum, dip_derinligi=6.0)
    hedef_yaw = math.degrees(math.atan2(OBJE[1] - 15.8, OBJE[0] - 25.0))
    d, out = Durum(x=25.0, y=15.8, z=0.3, yaw=hedef_yaw), []
    while d.t < sure:
        uzak = math.dist((d.x, d.y), OBJE)
        itki = {"dikey": derinlik_tut(3.1, d), "ileri": hiz_tut(0.25, d) if uzak > 2.2 and d.z > 2.5 else 0.0,
                "donus": yon_tut(hedef_yaw, d)}
        d = adim(d, p, itki)
        out.append((d, s.oku(d, 3.0 * abs(itki["ileri"])), itki))
    return out


def sensor_adimlari(yol):
    """Kartın belleğine her 50 ms'de yazılacak sensör değerleri (gerçek kartta sürücüler okur)."""
    adimlar, hedef = [], 0.0
    for d, sn, _ in yol:
        if d.t + 1e-9 < hedef:
            continue
        adimlar.append({"x": d.x, "y": d.y, "irtifa": sn["irtifa_m"], "derinlik": sn["derinlik_m"],
                        "yon": sn["yon_derece"] % 360, "pil_mv": 15800, "durum": 2, "bayrak": 1})
        hedef += PAKET_SN
    return adimlar


def kart_baytlari(adimlar):
    """STM32 programını derler, Renode'da adımlarla çalıştırır; UART'tan çıkan ham baytlar (önbellekli)."""
    elf = derle("telemetri")
    anahtar = hashlib.sha1(elf.read_bytes() + json.dumps(adimlar).encode()).hexdigest()[:16]
    onbellek = CIKTI / f"uart_{anahtar}.bin"
    if not onbellek.exists():
        CIKTI.mkdir(parents=True, exist_ok=True)
        onbellek.write_bytes(calistir_hil(elf, adimlar, adim_sn=PAKET_SN).uart_bayt)
    return onbellek.read_bytes()


def senaryo(ad, crc_kontrol, gurultu, degistir=None):
    yol = arac_yolu()
    ham = kart_baytlari(sensor_adimlari(yol))
    gelen = ham if ulasir(DEVRE, STM_TX, JET_RX, degistir) else b""
    if gurultu:
        gelen, _ = parazit(gelen, PARAZIT, PARAZIT_TOHUM)
    # paket k, kartın açılışından sonra k. 50 ms'de çıkar
    paketler = []
    for k in range(len(gelen) // PAKET_BOYU):
        dilim = gelen[k * PAKET_BOYU:(k + 1) * PAKET_BOYU]
        t = ACILIS_SN + (k + 1) * PAKET_SN
        paketler.append((t, k + 1, (coz if crc_kontrol else coz_crcsiz)(dilim)))
    kayit = Kayitci()
    kayit.terminal.append(f"Jetson: {len(gelen)} bayt alındı" if gelen else "Jetson: 0 bayt alındı")
    son, alinan, atilan, j, maks, gercek_maks = {}, 0, 0, 0, None, 0.0
    for i, (d, sn, itki) in enumerate(yol):
        olay = None
        while j < len(paketler) and paketler[j][0] <= d.t:
            _, no, p = paketler[j]
            if p is None:
                atilan += 1
                olay = f"Paket {no}: CRC tutmadı, atıldı" if crc_kontrol else None
            else:
                alinan += 1
                son = p
                maks = p["derinlik"] if maks is None else max(maks, p["derinlik"])
            j += 1
        gercek_maks = max(gercek_maks, sn["derinlik_m"])
        if i % 2 and not olay:      # kayıt 25 Hz; olay anları hep yazılır
            continue
        kk = {"paket": alinan, "atilan": atilan}
        if son:
            kk.update(derinlik_m=son["derinlik"], yon_derece=son["yon"], irtifa_m=son["irtifa"], maks_derinlik_m=maks)
            kk["hatali"] = [a for a, deger, gercek, fark in (("derinlik", son["derinlik"], sn["derinlik_m"], 1.0),
                                                             ("yon", son["yon"], sn["yon_derece"] % 360, 20.0),
                                                             ("maks", maks, gercek_maks, 1.0))
                            if abs((deger - gercek + 180) % 360 - 180 if a == "yon" else deger - gercek) > fark]
        if olay:
            kayit.terminal.append(f"[{d.t:6.2f} sn] {olay}")
        kayit.satirlar.append({"t": round(d.t, 2), "durum": {k: round(getattr(d, k), 3) for k in ("x", "y", "z", "yaw", "pitch", "roll")},
                               "sensor": sn, "itki": {k: round(v, 3) for k, v in itki.items()}, "isik": 1, "kk": kk,
                               **({"olay": olay} if olay else {})})
    kayit.bitir(ad)
    return paketler


SENARYO = {
    "tx_tx": lambda: senaryo("tx_tx", True, False, TX_TX),
    "crcsiz": lambda: senaryo("crcsiz", False, True),
    "crcli": lambda: senaryo("crcli", True, True),
}

if __name__ == "__main__":
    for ad in sys.argv[1:] or SENARYO:
        print(f"--- {ad}")
        SENARYO[ad]()
