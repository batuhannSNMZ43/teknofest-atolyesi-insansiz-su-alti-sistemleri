"""Aracın sensörleri (simülasyon): gerçekçi gürültü, sonar sıçraması, motor akımından etkilenen pusula."""
import numpy as np


class Sensorler:
    def __init__(self, tohum: int, dip_derinligi: float = 8.0):
        self.rng = np.random.default_rng(tohum)
        self.dip_derinligi = dip_derinligi
        self.pusula_sapma = 0.0   # derece / amper; kalibre edilmiş pusulada 0
        self.sicrama_olasiligi = 0.01

    def oku(self, d, motor_akimi: float) -> dict:
        r = self.rng
        irtifa = self.dip_derinligi - d.z + r.normal(0, 0.03)
        if r.random() < self.sicrama_olasiligi:   # sonar yanlış yankı yakaladı
            irtifa = float(r.uniform(0.2, 1.5)) * irtifa
        yon = (d.yaw + self.pusula_sapma * motor_akimi + r.normal(0, 0.5)) % 360.0
        return {
            "derinlik_m": round(float(d.z + r.normal(0, 0.01)), 3),
            "irtifa_m": round(max(0.0, float(irtifa)), 3),     # sonar sıfırın altını göstermez
            "yon_derece": round(float(yon), 2),
            "ivme": [round(float(v), 3) for v in r.normal(0, 0.02, 3)],
            "donus_hizi": round(float(d.yaw_hizi + r.normal(0, 0.2)), 2),
        }
