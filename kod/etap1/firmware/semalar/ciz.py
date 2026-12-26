"""Kablolama şemalarını çizer: python semalar/ciz.py   ->  semalar/*.svg ve baglanti_tablosu.md

Bağlantılar tek yerde, KART listesinde durur; test_semalar.py bunları arac/main.c ile karşılaştırır.
"""
from html import escape
from pathlib import Path

BURASI = Path(__file__).resolve().parent
# bacak, karttaki yeri (UM1472 Tablo 7), işlev, karşı parça, karşı uç, tür
KART = [
    ("PA3", "P1-13", "USART2 RX", "Jetson", "pin 8 · TXD", "seri"), ("PA2", "P1-14", "USART2 TX", "Jetson", "pin 10 · RXD", "seri"),
    ("PD9", "P1-41", "USART3 RX", "GPS alıcısı", "TX", "seri"), ("PC11", "P2-38", "UART4 RX", "Sonar altimetre", "TX", "seri"),
    ("PC1", "P1-7", "dijital giriş", "Su algılayıcısı", "ÇIKIŞ", "sayisal"), ("PC4", "P1-20", "ADC1 kanal 14", "Pil gerilim bölücü", "orta uç", "analog"),
    ("PB6", "P2-23", "I2C1 SCL", "Pusula ve derinlik", "SCL", "i2c"), ("PB7", "P2-24", "I2C1 SDA", "Pusula ve derinlik", "SDA", "i2c"),
    ("PE9", "P1-27", "TIM1 CH1", "ESC ön sol", "SİNYAL", "darbe"), ("PE11", "P1-29", "TIM1 CH2", "ESC ön sağ", "SİNYAL", "darbe"),
    ("PE13", "P1-31", "TIM1 CH3", "ESC arka sol", "SİNYAL", "darbe"), ("PE14", "P1-32", "TIM1 CH4", "ESC arka sağ", "SİNYAL", "darbe"),
    ("PB0", "P1-22", "TIM3 CH3", "ESC dikey 1", "SİNYAL", "darbe"), ("PB1", "P1-21", "TIM3 CH4", "ESC dikey 2", "SİNYAL", "darbe"),
]
YER, ISLEV = {k[0]: k[1] for k in KART}, {k[0]: k[2] for k in KART}
RENK = dict(guc="#d93636", v5="#e8820c", v3="#c9a400", toprak="#3b4350", seri="#1f6fd6", i2c="#0f9d6b", darbe="#8a3fd1", sayisal="#0891b2", analog="#b8336a")
ADI = dict(guc="14,8 V pil", v5="5 V", v3="3 V", toprak="GND (toprak)", seri="seri hat", i2c="I2C", darbe="motor darbesi", sayisal="sayısal", analog="analog")


class Sema:
    def __init__(self, en, boy, baslik, alt):
        self.en, self.boy, self.s, self.turler = en, boy, [], []
        self.yazi(40, 58, baslik, 32, 800, "#0f1b2d"); self.yazi(40, 88, alt, 18, 500, "#5b6b80")

    def yazi(self, x, y, t, b=16, k=600, r="#0f1b2d", hiza="start"):
        self.s.append(f'<text x="{x}" y="{y}" font-size="{b}" font-weight="{k}" fill="{r}" text-anchor="{hiza}">{escape(t)}</text>')

    def kutu(self, x, y, w, h, ad, alt="", renk="#24364f", zemin="#ffffff"):
        self.s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{zemin}" stroke="{renk}" stroke-width="2.5"/><path d="M{x} {y + 44}V{y + 12}a12 12 0 0 1 12-12H{x + w - 12}a12 12 0 0 1 12 12V{y + 44}Z" fill="{renk}"/>')
        self.yazi(x + w / 2, y + 29, ad, 18, 800, "#fff", "middle")
        if alt: self.yazi(x + w / 2, y + h - 12, alt, 13, 500, "#5b6b80", "middle")

    def uc(self, x, y, yon, ad, islev=""):
        """yon: +1 uç kutunun sağ kenarında, -1 sol kenarında"""
        h = "end" if yon > 0 else "start"; self.s.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#0f1b2d"/>'); self.yazi(x - 14 * yon, y + (-1 if islev else 5), ad, 15, 700, hiza=h)
        if islev: self.yazi(x - 14 * yon, y + 14, islev, 12, 500, "#5b6b80", h)

    def tel(self, noktalar, tur, kalin=3.5):
        if tur not in self.turler: self.turler.append(tur)
        self.s.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in noktalar)}" fill="none" stroke="{RENK[tur]}" stroke-width="{kalin}" stroke-linejoin="round"/>')

    def bagla(self, x, y, yon, tur):
        """Kısa besleme ucu: aynı adı taşıyan bütün uçlar birbirine bağlıdır."""
        self.tel([(x, y), (x + 26 * yon, y)], tur); ad = {"guc": "PİL +", "v5": "5 V", "v3": "3 V", "toprak": "GND"}[tur]; w = 58
        a = x + 26 * yon - (w if yon < 0 else 0); self.s.append(f'<rect x="{a}" y="{y - 12}" width="{w}" height="24" rx="6" fill="{RENK[tur]}"/>'); self.yazi(a + w / 2, y + 5, ad, 13, 800, "#fff", "middle")

    def dugum(self, x, y, tur): self.s.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{RENK[tur]}"/>')

    def notlar(self, x, y, satirlar, en):
        h = 30 + 26 * len(satirlar); self.s.append(f'<rect x="{x}" y="{y}" width="{en}" height="{h}" rx="10" fill="#fff7e0" stroke="#e5b93c" stroke-width="1.5"/>')
        for i, t in enumerate(satirlar): self.yazi(x + 18, y + 32 + 26 * i, "• " + t, 15.5, 600, "#5a4300")

    def yaz(self, ad):
        x = 40; y = self.boy - 24
        for t in self.turler:
            self.s.append(f'<line x1="{x}" y1="{y - 5}" x2="{x + 30}" y2="{y - 5}" stroke="{RENK[t]}" stroke-width="5"/>'); self.yazi(x + 38, y, ADI[t], 14, 600, "#5b6b80"); x += 62 + 8.4 * len(ADI[t])
        (BURASI / f"{ad}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.en} {self.boy}" width="{self.en}" height="{self.boy}" font-family="Segoe UI, Roboto, Arial, sans-serif"><rect width="100%" height="100%" fill="#f6f8fb"/>{"".join(self.s)}</svg>\n', encoding="utf-8")


def stm(s, x, y, w, h, sol=(), sag=()):
    """STM32 kutusu. sol / sag: [(y, bacak)]; Döner: bacak -> uç noktası"""
    s.kutu(x, y, w, h, "STM32F407 Discovery", "", "#1f4e8c", "#eef4fc"); yer = {}
    for liste, kx, yon in ((sol, x, -1), (sag, x + w, 1)):
        for py, b in liste: s.uc(kx, py, yon, b, f"{YER[b]} · {ISLEV[b]}" if b in YER else ""); yer[b] = (kx, py)
    return yer


def sinyaller():
    s = Sema(1500, 1030, "Bütün sinyal bağlantıları", "Tek kart, tek program: firmware/arac · Aynı renkli ve aynı adlı besleme uçları birbirine bağlıdır")
    sol = [(190, "PA3"), (230, "PA2"), (370, "PD9"), (520, "PC11"), (670, "PC1"), (825, "PC4")]; sag = [(190 + 72 * i, b) for i, b in enumerate(("PE9", "PE11", "PE13", "PE14", "PB0", "PB1"))] + [(690, "PB6"), (730, "PB7")]
    u = stm(s, 560, 120, 380, 780, sol, sag)
    for py, ad, tur, yon in ((858, "5V", "v5", -1), (884, "GND", "toprak", -1), (858, "3V", "v3", 1), (884, "GND", "toprak", 1)): kx = 560 if yon < 0 else 940; s.uc(kx, py, yon, ad); s.bagla(kx, py, yon, tur)
    def sol_kutu(y, h, ad, alt, uclar, renk="#24364f"):
        s.kutu(130, y, 260, h, ad, alt, renk)
        for py, ucad, hedef, tur in uclar:
            if hedef in u: s.uc(390, py, 1, ucad); s.tel([(390, py), u[hedef]], tur)
            else: s.uc(130, py, -1, ucad); s.bagla(130, py, -1, tur)
    sol_kutu(120, 160, "Jetson Orin Nano", "40 bacaklı başlık · 3,3 V", [(190, "pin 8 · TXD", "PA3", "seri"), (230, "pin 10 · RXD", "PA2", "seri"), (210, "pin 6", None, "toprak")], "#5b3fb0")
    sol_kutu(310, 120, "GPS alıcısı", "9600 baud, NMEA", [(370, "TX", "PD9", "seri"), (370, "5V", None, "v5"), (400, "GND", None, "toprak")], "#0b7285")
    sol_kutu(460, 120, "Sonar altimetre", "115200 baud", [(520, "TX", "PC11", "seri"), (520, "5V", None, "v5"), (550, "GND", None, "toprak")], "#0b7285")
    sol_kutu(610, 120, "Su algılayıcısı", "su değince 3 V verir", [(670, "ÇIKIŞ", "PC1", "sayisal"), (670, "3V", None, "v3"), (700, "GND", None, "toprak")], "#0b7285")
    sol_kutu(760, 140, "Pil gerilim bölücü", "47 kΩ ve 10 kΩ direnç", [(825, "orta uç", "PC4", "analog"), (825, "PİL +", None, "guc"), (855, "GND", None, "toprak")], "#8c2f39")
    for (py, b), ad in zip(sag[:6], ("ESC ön sol", "ESC ön sağ", "ESC arka sol", "ESC arka sağ", "ESC dikey 1", "ESC dikey 2")):
        s.s.append(f'<rect x="1130" y="{py - 27}" width="250" height="54" rx="10" fill="#fff" stroke="#6b2fa8" stroke-width="2.5"/>'); s.uc(1130, py - 8, -1, "SİNYAL"); s.tel([u[b], (1040, py), (1040, py - 8), (1130, py - 8)], "darbe"); s.yazi(1366, py - 3, ad, 16, 800, "#6b2fa8", "end"); s.uc(1130, py + 14, -1, ""); s.yazi(1144, py + 18, "GND", 12, 700); s.bagla(1130, py + 14, -1, "toprak")
    s.kutu(1130, 610, 250, 125, "Pusula LSM9DS1", "", "#0f7a55"); s.kutu(1130, 755, 250, 125, "Derinlik MS5837-30BA", "", "#0f7a55")
    for y0 in (0, 145):
        s.uc(1130, 672 + y0, -1, "SCL"); s.uc(1130, 712 + y0, -1, "SDA"); s.uc(1380, 672 + y0, 1, "VCC"); s.bagla(1380, 672 + y0, 1, "v3"); s.uc(1380, 712 + y0, 1, "GND"); s.bagla(1380, 712 + y0, 1, "toprak")
    s.tel([u["PB6"], (1060, 690), (1060, 672), (1130, 672)], "i2c"); s.tel([(1060, 690), (1060, 817), (1130, 817)], "i2c"); s.dugum(1060, 690, "i2c")
    s.tel([u["PB7"], (1025, 730), (1025, 740), (1090, 740), (1090, 712), (1130, 712)], "i2c"); s.tel([(1090, 740), (1090, 857), (1130, 857)], "i2c"); s.dugum(1090, 740, "i2c")
    s.notlar(130, 920, ["Algılayıcıların artı ucunu bağlamadan önce modülünün kaç volt istediğini kendi belgesinden oku.", "Bütün GND uçları tek yerde birleşmeli; toprağı ortak olmayan seri hat çalışmaz."][:1], 1250); s.yaz("1_sinyaller")


def guc():
    s = Sema(1500, 860, "Güç bağlantıları", "Pil, sigorta, acil durdurma ve dönüştürücü · Kalın kabloları önce, sinyal kablolarını sonra bağla")
    s.kutu(60, 220, 210, 170, "4S LiPo pil", "14,8 V (dolu 16,8 V)", "#8c2f39"); s.uc(270, 290, 1, "+"); s.uc(270, 340, 1, "−")
    s.kutu(350, 240, 170, 110, "Sigorta", "pile yakın, akıma göre", "#8c2f39"); s.uc(350, 290, -1, ""); s.uc(520, 290, 1, "")
    s.kutu(600, 240, 230, 110, "Acil durdurma", "manyetik anahtar", "#b3261e"); s.uc(600, 290, -1, ""); s.uc(830, 290, 1, "")
    s.tel([(270, 290), (350, 290)], "guc", 6); s.tel([(520, 290), (600, 290)], "guc", 6); s.tel([(830, 290), (930, 290)], "guc", 6)
    s.tel([(270, 340), (300, 340), (300, 720), (930, 720)], "toprak", 6)
    s.tel([(930, 160), (930, 660)], "guc", 6); s.tel([(980, 200), (980, 720)], "toprak", 6); s.tel([(930, 720), (980, 720)], "toprak", 6)
    s.yazi(930, 145, "dağıtım +", 15, 700, RENK["guc"], "middle"); s.yazi(996, 645, "dağıtım −", 15, 700, RENK["toprak"])
    def yuk(y, ad, alt, renk, artı="+", eksi="−"):
        s.kutu(1120, y, 300, 120, ad, alt, renk); s.uc(1120, y + 62, -1, artı); s.uc(1120, y + 88, -1, eksi)
        s.tel([(930, y + 62), (1120, y + 62)], "guc", 4); s.dugum(930, y + 62, "guc"); s.tel([(980, y + 88), (1120, y + 88)], "toprak", 4); s.dugum(980, y + 88, "toprak")
    yuk(130, "Altı ESC", "her biri dağıtımdan ayrı çift kablo", "#6b2fa8"); yuk(290, "Jetson Orin Nano", "DC girişi: 9-20 V", "#5b3fb0", "DC +", "DC −"); yuk(450, "Dönüştürücü", "14,8 V'tan 5 V'a, en az 3 A", "#9a6700", "VIN", "GND")
    s.kutu(1120, 620, 300, 120, "STM32 Discovery", "5V bacağından beslenir", "#1f4e8c"); s.uc(1420, 512, 1, "5V"); s.uc(1420, 682, 1, "5V"); s.tel([(1420, 512), (1455, 512), (1455, 682), (1420, 682)], "v5", 4)
    s.uc(1120, 700, -1, "GND"); s.tel([(980, 700), (1120, 700)], "toprak", 4); s.dugum(980, 700, "toprak")
    s.notlar(340, 430, ["Pili en son tak, ilk sök.", "Sigortayı motorlarının toplam akımına göre seç.", "İlk denemede pervaneleri çıkar.", "ESC'lerin 5 V kablosunu (BEC) karta bağlama;", "kartı yalnızca dönüştürücü beslesin.", "USB takılıyken 5V bacağına besleme verme.", "Pil + ile − asla birbirine değmesin."], 480)
    s.yaz("2_guc")


def parca(dosya, baslik, alt, sol, bacaklar, notlar, sag_ad, renk):
    """İki kutulu sade şema. sol: [(uç, bacak ya da besleme adı, tür)]"""
    h = 90 + 62 * len(bacaklar); s = Sema(1200, 170 + h + 40 + 26 * len(notlar) + 60, baslik, alt)
    s.kutu(60, 120, 360, h, sag_ad, "", renk); s.kutu(780, 120, 360, h, "STM32F407 Discovery", "", "#1f4e8c", "#eef4fc")
    for i, (uc, b, tur) in enumerate(bacaklar):
        y = 200 + 62 * i; s.uc(420, y, 1, uc); s.uc(780, y, -1, b, f"{YER[b]} · {ISLEV[b]}" if b in YER else ""); s.tel([(420, y), (780, y)], tur, 4)
    s.notlar(60, 145 + h, notlar, 1080); s.yaz(dosya)


def motorlar():
    s = Sema(1200, 800, "Motorların yeri", "Araca yukarıdan bakış · Hangi bacak hangi motoru sürer?")
    s.s.append('<rect x="420" y="210" width="360" height="420" rx="60" fill="#ffd34d" stroke="#0f1b2d" stroke-width="3"/><path d="M600 120l34 52h-68z" fill="#d93636"/>'); s.yazi(600, 200, "ÖN", 20, 800, hiza="middle")
    for x, y, a, ad, b in ((400, 240, 45, "ön sol", "PE9"), (800, 240, -45, "ön sağ", "PE11"), (400, 600, -45, "arka sol", "PE13"), (800, 600, 45, "arka sağ", "PE14")):
        s.s.append(f'<g transform="translate({x} {y}) rotate({a})"><rect x="-26" y="-48" width="52" height="96" rx="14" fill="#fff" stroke="#6b2fa8" stroke-width="4"/><line x1="-34" y1="-48" x2="34" y2="-48" stroke="#6b2fa8" stroke-width="7"/></g>')
        h, tx = ("end", x - 75) if x < 600 else ("start", x + 75); s.yazi(tx, y - 4, ad, 22, 800, hiza=h); s.yazi(tx, y + 22, f"{b} · {YER[b]} · {ISLEV[b]}", 16, 600, "#6b2fa8", h)
    for x, ad, b in ((520, "dikey 1", "PB0"), (680, "dikey 2", "PB1")):
        s.s.append(f'<circle cx="{x}" cy="400" r="44" fill="#fff" stroke="#6b2fa8" stroke-width="4"/><path d="M{x - 26} 400h52M{x} 374v52" stroke="#6b2fa8" stroke-width="4"/>'); s.yazi(x, 474, ad, 18, 800, hiza="middle"); s.yazi(x, 496, f"{b} · {YER[b]}", 14, 600, "#6b2fa8", "middle")
    s.notlar(60, 680, ["İleri komutunda araç geri gidiyorsa ya da ters dönüyorsa, o motorun üç kablosundan ikisinin yerini değiştir.", "Darbe genişliği: 1500 mikrosaniye = dur, 1900 = tam ileri, 1100 = tam geri."], 1080); s.yaz("3_motorlar")


def tablo():
    t = ["| STM32 bacağı | Karttaki yeri | İşlev | Nereye | Karşı uç |", "|---|---|---|---|---|"] + [f"| **{b}** | {y} | {i} | {p} | {u} |" for b, y, i, p, u, _ in KART]
    (BURASI / "baglanti_tablosu.md").write_text("# Bağlantı tablosu\n\nKart: STM32F407 Discovery (MB997). \"P1-13\", P1 başlığının 13. bacağı demektir; numaralar ST'nin UM1472 belgesindeki Tablo 7'dendir.\n\n" + "\n".join(t) + "\n\nOrtak uçlar: bütün parçaların GND ucu kartın GND ucuna; pusula ve derinlik algılayıcısının beslemesi kartın 3V ucuna.\n", encoding="utf-8")


def hepsi():
    sinyaller(); guc(); motorlar()
    parca("4_jetson", "Jetson ile STM32", "115200 baud · iki taraf da 3,3 V", None, [("pin 8 · TXD", "PA3", "seri"), ("pin 10 · RXD", "PA2", "seri"), ("pin 6 · GND", "GND", "toprak")], ["TX ucu karşının RX ucuna gider: kablolar çapraz bağlanır.", "Jetson'da port adı çoğunlukla /dev/ttyTHS1'dir; bulunamazsa ls /dev/ttyTHS* yaz."], "Jetson Orin Nano", "#5b3fb0")
    parca("5_gps", "GPS alıcısı", "NMEA GGA satırı yollayan her alıcı olur · 9600 baud", None, [("TX", "PD9", "seri"), ("GND", "GND", "toprak"), ("VCC", "5V", "v5")], ["GPS suyun altında çalışmaz: anteni aracın en üstüne koy, yüzeye çıkınca su üstünde kalsın.", "Bazı modüller 3,3 V ister. Beslemeyi bağlamadan önce modülün belgesine bak."], "GPS alıcısı", "#0b7285")
    parca("6_pusula_derinlik", "Pusula ve derinlik algılayıcısı", "İkisi aynı iki telde: I2C · adresleri 0x1E ve 0x76", None, [("SCL (ikisinin de)", "PB6", "i2c"), ("SDA (ikisinin de)", "PB7", "i2c"), ("GND", "GND", "toprak"), ("VCC", "3V", "v3")], ["LSM9DS1 en çok 3,6 V ister, 5 V'a bağlama. Adresin 0x1E olması için SDO_M ucu 3V'ta olmalı.", "SCL ve SDA'da 4,7 kΩ çekme direnci gerekir; hazır modüllerin çoğunda vardır.", "Pusulayı motorlardan ve kalın güç kablolarından olabildiğince uzağa koy."], "LSM9DS1 + MS5837-30BA", "#0f7a55")
    parca("7_sonar_su_pil", "Sonar, su algılayıcısı ve pil ölçümü", "Üç ayrı parça, üç ayrı bacak", None, [("sonar · TX", "PC11", "seri"), ("su algılayıcısı · ÇIKIŞ", "PC1", "sayisal"), ("gerilim bölücü · orta uç", "PC4", "analog"), ("hepsinin GND ucu", "GND", "toprak")], ["Gerilim bölücü: pil + ucundan 47 kΩ, oradan 10 kΩ ile GND'ye. Orta uç dolu pilde 2,9 V olur.", "Pil + ucunu doğrudan karta bağlama: kart anında yanar.", "Sonarın satır biçimi modele göre değişir. Bizimki R2013 yollar; seninki farklıysa main.c'deki sonar_coz'u değiştir.", "Su algılayıcısını tüpün en alt noktasına koy."], "Üç parça", "#8c2f39")
    tablo()


if __name__ == "__main__":
    hepsi(); print("çizildi:", ", ".join(sorted(p.name for p in BURASI.glob("*.svg"))))
