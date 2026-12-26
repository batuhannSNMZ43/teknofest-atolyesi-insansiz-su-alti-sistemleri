"""Su altı aracının basit fizik modeli (simülasyon).

Eksenler: x, y yatay düzlem (metre); z derinlik, aşağı pozitif (0 = yüzey).
yaw: burnun baktığı yön, derece (0 = +x, saat yönünde artar; sağa dönüş pozitif).
"""
import math
from dataclasses import dataclass, field, replace

G = 9.81


@dataclass
class Durum:
    t: float = 0.0
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0
    yaw_hizi: float = 0.0


@dataclass
class AracParam:
    kutle: float = 18.0              # kg
    hacim: float = 0.0178            # m³ (deniz suyunda ≈ 18,25 kg kaldırma)
    surukleme: tuple = (40.0, 60.0, 30.0)  # N/(m/s): ileri, yan, dikey
    itici_max: float = 40.0          # N, tek eksendeki en büyük itiş
    su_yogunlugu: float = 1025.0     # kg/m³
    donus_max: float = 90.0          # derece/sn, donus=1 iken
    donus_tepki: float = 0.5         # sn, dönüş hızının oturma süresi
    dip: float = None                # m, deniz tabanı (None: dipsiz)


def adim(d: Durum, p: AracParam, itki: dict, dt: float = 0.02, akinti=(0.0, 0.0)) -> Durum:
    """Bir zaman adımı ilerletir. itki: {"ileri", "yan", "donus", "dikey"} her biri −1..1 (yan + = sağa, dikey +1 = dalış)."""
    ileri = max(-1.0, min(1.0, itki.get("ileri", 0.0)))
    yana = max(-1.0, min(1.0, itki.get("yan", 0.0)))
    donus = max(-1.0, min(1.0, itki.get("donus", 0.0)))
    dikey = max(-1.0, min(1.0, itki.get("dikey", 0.0)))

    # dönüş: birinci dereceden tepki
    yaw_hizi = d.yaw_hizi + (donus * p.donus_max - d.yaw_hizi) * dt / p.donus_tepki
    yaw = (d.yaw + yaw_hizi * dt) % 360.0
    yaw_r = math.radians(yaw)

    # yatay: suya göre hız, gövde eksenlerinde sürükleme
    ux, uy = d.vx - akinti[0], d.vy - akinti[1]
    on = ux * math.cos(yaw_r) + uy * math.sin(yaw_r)      # ileri bileşen
    yan = -ux * math.sin(yaw_r) + uy * math.cos(yaw_r)    # yan bileşen
    on += (ileri * p.itici_max - p.surukleme[0] * on) / p.kutle * dt
    yan += (yana * p.itici_max - p.surukleme[1] * yan) / p.kutle * dt
    vx = on * math.cos(yaw_r) - yan * math.sin(yaw_r) + akinti[0]
    vy = on * math.sin(yaw_r) + yan * math.cos(yaw_r) + akinti[1]

    # dikey: ağırlık − kaldırma + itici − sürükleme (aşağı pozitif)
    net = (p.kutle - p.su_yogunlugu * p.hacim) * G + dikey * p.itici_max - p.surukleme[2] * d.vz
    vz = d.vz + net / p.kutle * dt
    z = d.z + vz * dt
    if z <= 0.0:  # yüzeyden yukarı çıkamaz
        z, vz = 0.0, max(0.0, vz)
    if p.dip is not None and z >= p.dip:  # tabana oturur, kumda kayamaz
        z, vz = p.dip, min(0.0, vz)
        vx, vy = vx * 0.9, vy * 0.9

    return replace(d, t=d.t + dt, x=d.x + vx * dt, y=d.y + vy * dt, z=z,
                   yaw=yaw, vx=vx, vy=vy, vz=vz, yaw_hizi=yaw_hizi)
