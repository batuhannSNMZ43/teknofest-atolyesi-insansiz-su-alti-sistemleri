"""GPS sinyali deniz suyunda ne kadar ilerler? Düzlem dalga sönümü (hesap): sudaki güç, derinlikle üstel azalır."""
import math

F, SIGMA, EPS, C, E0 = 1575.42e6, 4.0, 75.0, 299792458.0, 8.854e-12   # Hz, S/m, bağıl geçirgenlik


def kalan(cm):
    """Yüzeyin cm altında, suya giren gücün kalan oranı."""
    w = 2 * math.pi * F
    kayip = SIGMA / (w * EPS * E0)
    alfa = w / C * math.sqrt(EPS / 2) * math.sqrt(math.sqrt(1 + kayip ** 2) - 1)
    return math.exp(-2 * alfa * cm / 100)


if __name__ == "__main__":
    for cm in (1, 2, 5):
        print(f"{cm} cm suda gücün yüzde {100 * kalan(cm):.2f}'i kalıyor")
