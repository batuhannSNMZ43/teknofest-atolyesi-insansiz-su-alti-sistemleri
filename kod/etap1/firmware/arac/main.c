/* Aracın tek kartında çalışan birleşik program (STM32F407 Discovery).

   Kart algılayıcıları okur, motorları sürer ve aracı güvende tutar. Nereye gidileceğine Jetson karar verir.

   Jetson (USART2, 115200)   PA2 TX, PA3 RX    komut alır, saniyede 16 telemetri paketi yollar
   GPS    (USART3, 9600)     PD9 RX            NMEA GGA satırları
   Sonar  (UART4, 115200)    PC11 RX           "R2013\r" = dipten 2013 mm
   I2C1   (100 kHz)          PB6 SCL, PB7 SDA  LSM9DS1 pusula (0x1E) ve MS5837-30BA derinlik (0x76)
   Su algılayıcısı           PC1               kuruyken 0, su değince 3,3 V
   Pil ölçümü                PC4               47k / 10k gerilim bölücüden
   Yatay ESC 1-4             PE9, PE11, PE13, PE14
   Dikey ESC 1-2             PB0, PB1

   Komut satırı: $K,ileri,yan,donus,derinlik*HH\r   (ilk üçü yüzde -100..100, derinlik santimetre; 0 = yüzeye çık)
   HH: $ ile * arasındaki harflerin XOR'u, onaltılık (GPS satırlarıyla aynı kural). */
#include <math.h>
#include <stdint.h>
#include <string.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define GPIOA 0x40020000u
#define GPIOB 0x40020400u
#define GPIOC 0x40020800u
#define GPIOD 0x40020C00u
#define GPIOE 0x40021000u
#define MODER(p)  REG((p) + 0x00)
#define OTYPER(p) REG((p) + 0x04)
#define PUPDR(p)  REG((p) + 0x0C)
#define IDR(p)    REG((p) + 0x10)
#define ODR(p)    REG((p) + 0x14)
#define AFRL(p)   REG((p) + 0x20)
#define AFRH(p)   REG((p) + 0x24)
#define USART2 0x40004400u
#define USART3 0x40004800u
#define UART4  0x40004C00u
#define SR(u)  REG((u) + 0x00)
#define DR(u)  REG((u) + 0x04)
#define BRR(u) REG((u) + 0x08)
#define CR1(u) REG((u) + 0x0C)
#define TIM1 0x40010000u
#define TIM3 0x40000400u
#define TIM(t, kayma) REG((t) + (kayma))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define RCC_APB2ENR  REG(0x40023844)
#define NVIC_ISER1   REG(0xE000E104)
#define I2C1_CR1     REG(0x40005400)
#define I2C1_CR2     REG(0x40005404)
#define I2C1_DR      REG(0x40005410)
#define I2C1_SR1     REG(0x40005414)
#define I2C1_SR2     REG(0x40005418)
#define I2C1_CCR     REG(0x4000541C)
#define I2C1_TRISE   REG(0x40005420)
#define ADC1_SR      REG(0x40012000)
#define ADC1_CR2     REG(0x40012008)
#define ADC1_SMPR1   REG(0x4001200C)
#define ADC1_SQR3    REG(0x40012034)
#define ADC1_DR      REG(0x4001204C)
#define IWDG_KR      REG(0x40003000)
#define IWDG_PR      REG(0x40003004)
#define IWDG_RLR     REG(0x40003008)
#define SYST_CSR     REG(0xE000E010)
#define SYST_RVR     REG(0xE000E014)
#define SYST_CVR     REG(0xE000E018)
#define SAAT_HZ      16000000u      /* kart, içindeki 16 MHz'lik saatle çalışır */

/* ------------------------------------------------ KENDİ ARACINA GÖRE AYARLA */
#define KAYMA_X       0.0f          /* pusula kalibrasyonu, mikrotesla (Ders 3) */
#define KAYMA_Y       0.0f
#define SU_YOGUNLUGU  1025.0f       /* deniz 1025, havuz 1000 kg/m3 */
#define KP_DERINLIK   0.8f
#define KD_DERINLIK   0.6f
#define YUZERLIK      0.245f        /* hafif aracı batık tutmak için sürekli gereken dikey itiş */
#define EN_AZ_IRTIFA  0.5f          /* dibe bundan fazla yaklaşma, metre */
#define KOMUT_SURESI  500u          /* ms: Jetson bu kadar susarsa dur */
#define PIL_ORANI     5.7f          /* (47k + 10k) / 10k */
#define REFERANS_MV   3000.0f       /* kartın 3V ucunda ölçtüğün gerilim, milivolt */

/* ------------------------------------------------ zaman ve ortak değişkenler */
static volatile uint32_t ms;
void SysTick_Handler(void) { ms++; }

enum { GPS_IYI = 1, PUSULA_IYI = 2, DERINLIK_IYI = 4, SONAR_IYI = 8, SU_VAR = 16, GPS_YENI = 32 };
enum { BEKLIYOR, SURUYOR, KOMUT_YOK, SU_ALARMI };

static float gps_x, gps_y, irtifa, derinlik, derinlik_hizi, yon;
static uint32_t gps_an, sonar_an, derinlik_an, pusula_an;
static uint8_t gps_yeni, su;
static float ileri, yan, donus, hedef_derinlik;
static uint32_t komut_an;
static uint8_t komut_geldi;

static int taze(uint32_t an, uint32_t sure) { return an && ms - an < sure; }

/* ------------------------------------------------ seri hatlar: her kesme bir harf alır (önce SR okunur: taşma hatası böyle silinir) */
typedef struct { char gelen[96], satir[96]; int n; volatile uint8_t hazir; } Hat;
static Hat jetson, gps, sonar;

static void harf_geldi(Hat *h, char c)
{
    if (c == '$' || c == 'R') h->n = 0;             /* yeni satırın başı */
    if (c == '\r') {
        if (!h->hazir) { memcpy(h->satir, h->gelen, (size_t)h->n); h->satir[h->n] = 0; h->hazir = 1; }
        h->n = 0;
    } else if (c != '\n' && h->n < 95) h->gelen[h->n++] = c;
}
void USART2_IRQHandler(void) { (void)SR(USART2); harf_geldi(&jetson, (char)DR(USART2)); }
void USART3_IRQHandler(void) { (void)SR(USART3); harf_geldi(&gps, (char)DR(USART3)); }
void UART4_IRQHandler(void)  { (void)SR(UART4); harf_geldi(&sonar, (char)DR(UART4)); }

/* ------------------------------------------------ satır çözme */
static int onaltilik(char c) { return c <= '9' ? c - '0' : (c & ~32) - 'A' + 10; }

static int saglam(const char *s)                    /* satır yolda bozuldu mu? */
{
    uint8_t t = 0;
    for (s++; *s && *s != '*'; s++) t ^= (uint8_t)*s;
    return s[0] && s[1] && s[2] && t == (uint8_t)(onaltilik(s[1]) * 16 + onaltilik(s[2]));
}

static const char *alan(const char *s, int no)
{
    while (no && *s) if (*s++ == ',') no--;
    return s;
}

static double sayi_oku(const char *s)
{
    double v = 0, basamak = 1;
    int eksi = *s == '-';
    for (s += eksi; *s >= '0' && *s <= '9'; s++) v = v * 10 + (*s - '0');
    if (*s == '.') for (s++; *s >= '0' && *s <= '9'; s++) v += (*s - '0') * (basamak /= 10);
    return eksi ? -v : v;
}

static float sinirla(float v, float en_cok) { return v > en_cok ? en_cok : v < -en_cok ? -en_cok : v; }

static void komut_coz(const char *s)
{
    if (strncmp(s, "$K,", 3) || !saglam(s)) return;  /* bozuk komut uygulanmaz */
    ileri = sinirla((float)sayi_oku(alan(s, 1)) / 100, 1);
    yan   = sinirla((float)sayi_oku(alan(s, 2)) / 100, 1);
    donus = sinirla((float)sayi_oku(alan(s, 3)) / 100, 1);
    hedef_derinlik = (float)sayi_oku(alan(s, 4)) / 100;
    if (hedef_derinlik < 0) hedef_derinlik = 0;
    komut_an = ms; komut_geldi = 1;
}

static double derece(const char *s)                 /* 4059.1234 -> 40 derece 59.1234 dakika */
{
    double v = sayi_oku(s);
    int d = (int)(v / 100);
    return d + (v - 100 * d) / 60;
}

static void gps_coz(const char *s)
{
    static double enlem0, boylam0;
    static int basladi;
    if (strncmp(s + 3, "GGA", 3) || !saglam(s)) return;                       /* GPGGA ya da GNGGA */
    if (sayi_oku(alan(s, 7)) < 7 || sayi_oku(alan(s, 8)) > 1.5) return;       /* az uydu, kaba konum */
    double enlem = derece(alan(s, 2)), boylam = derece(alan(s, 4));
    if (*alan(s, 3) == 'S') enlem = -enlem;
    if (*alan(s, 5) == 'W') boylam = -boylam;
    if (!basladi) { enlem0 = enlem; boylam0 = boylam; basladi = 1; }          /* ilk iyi ölçüm: (0, 0) */
    gps_x = (float)((enlem - enlem0) * 111320);
    gps_y = (float)((boylam - boylam0) * 111320 * cos(enlem0 * 3.14159265358979 / 180));
    gps_an = ms; gps_yeni = 1;
}

static void sonar_coz(const char *s)
{
    if (s[0] != 'R') return;
    float m = (float)sayi_oku(s + 1) / 1000;
    if (m < 0.1f || m > 50) return;
    irtifa = taze(sonar_an, 1000) ? irtifa + 0.4f * (m - irtifa) : m;
    sonar_an = ms;
}

/* ------------------------------------------------ I2C */
#define BASINC 0x76
static void i2c_ac(void)                            /* 100 kHz; takılan hattı da sıfırlar */
{
    I2C1_CR1 = 1u << 15; I2C1_CR1 = 0;
    I2C1_CR2 = SAAT_HZ / 1000000; I2C1_CCR = SAAT_HZ / 200000; I2C1_TRISE = SAAT_HZ / 1000000 + 1;
    I2C1_CR1 = 1;
}

static int bekle(uint32_t bit)
{
    for (uint32_t t = ms; ms - t < 3;) if (I2C1_SR1 & bit) return 1;          /* bir bayt 0,1 ms sürer */
    return 0;
}

static void bitir(void) { I2C1_CR1 |= 1u << 9; }

static int seslen(uint8_t adres, int oku)
{
    for (uint32_t t = ms; ms - t < 3 && (I2C1_CR1 & (1u << 9));) {}           /* önceki konuşmanın bitişi hatta gitsin */
    I2C1_CR1 |= (1u << 8) | (1u << 10);
    if (!bekle(1u << 0)) { i2c_ac(); return 0; }
    I2C1_DR = (uint32_t)(adres << 1) | (uint32_t)oku;
    if (!bekle(1u << 1)) { I2C1_SR1 = 0; bitir(); return 0; }                 /* cevap yok */
    (void)I2C1_SR2;
    return 1;
}

static int i2c_yaz(uint8_t adres, const uint8_t *veri, int n)
{
    if (!seslen(adres, 0)) return 0;
    for (int i = 0; i < n; i++) { I2C1_DR = veri[i]; if (!bekle(1u << 7)) { bitir(); return 0; } }
    bitir();
    return 1;
}

static int i2c_oku(uint8_t adres, uint8_t yazmac, uint8_t *veri, int n)
{
    if (!seslen(adres, 0)) return 0;
    I2C1_DR = yazmac;
    if (!bekle(1u << 7)) { bitir(); return 0; }
    if (adres == BASINC) bitir();                    /* bu algılayıcı, okumadan önce hattın bırakılmasını ister */
    if (!seslen(adres, 1)) return 0;
    for (int i = 0; i < n; i++) {
        if (i == n - 1) I2C1_CR1 = (I2C1_CR1 & ~(1u << 10)) | (1u << 9);      /* son bayt */
        if (!bekle(1u << 6)) return 0;
        veri[i] = (uint8_t)I2C1_DR;
    }
    return 1;
}

/* ------------------------------------------------ pusula: LSM9DS1 */
#define PUSULA 0x1E
static uint8_t pusula_var;

static void pusula_ac(void)
{
    uint8_t kimlik = 0, ayar[2] = { 0x22, 0 };       /* sürekli ölç */
    pusula_var = i2c_oku(PUSULA, 0x0F, &kimlik, 1) && kimlik == 0x3D && i2c_yaz(PUSULA, ayar, 2);
}

static void pusula_oku(void)                        /* araç yatayken doğrudur; eğim düzeltmesi yok */
{
    uint8_t b[4];
    if (!pusula_var || !i2c_oku(PUSULA, 0x28 | 0x80, b, 4)) return;
    float x = (int16_t)(b[0] | b[1] << 8) * 0.014f - KAYMA_X;
    float y = (int16_t)(b[2] | b[3] << 8) * 0.014f - KAYMA_Y;
    yon = atan2f(-y, x) * 57.2958f;
    if (yon < 0) yon += 360;
    pusula_an = ms;
}

/* ------------------------------------------------ derinlik: MS5837-30BA basınç algılayıcısı */
static uint16_t kat[8];                             /* fabrikada ölçülmüş düzeltme katsayıları */
static uint8_t basinc_var;

static int katsayi_saglam(void)                     /* CRC-4 (üreticinin yöntemi) */
{
    uint16_t c[8], kalan = 0;
    memcpy(c, kat, sizeof c);
    c[0] &= 0x0FFF; c[7] = 0;
    for (int i = 0; i < 16; i++) {
        kalan ^= i % 2 ? (c[i / 2] & 0x00FF) : (c[i / 2] >> 8);
        for (int b = 0; b < 8; b++) kalan = (uint16_t)(kalan & 0x8000 ? (kalan << 1) ^ 0x3000 : kalan << 1);
    }
    return (kalan >> 12) == (kat[0] >> 12);
}

static void basinc_ac(void)
{
    uint8_t sifirla = 0x1E, b[2];
    if (!i2c_yaz(BASINC, &sifirla, 1)) return;
    for (uint32_t t = ms; ms - t < 15;) {}
    for (int i = 0; i < 7; i++) {
        if (!i2c_oku(BASINC, (uint8_t)(0xA0 + 2 * i), b, 2)) return;
        kat[i] = (uint16_t)(b[0] << 8 | b[1]);
    }
    basinc_var = (uint8_t)katsayi_saglam();
}

static float basinc_hesapla(uint32_t d1, uint32_t d2)   /* paskal */
{
    int64_t dt = (int64_t)d2 - (int64_t)kat[5] * 256;
    int64_t sicak = 2000 + dt * kat[6] / 8388608;       /* 0,01 derece */
    int64_t duyar = (int64_t)kat[1] * 32768 + (int64_t)kat[3] * dt / 256;
    int64_t sifir = (int64_t)kat[2] * 65536 + (int64_t)kat[4] * dt / 128;
    int64_t f = (sicak - 2000) * (sicak - 2000);
    if (sicak < 2000) { sifir -= 3 * f / 2; duyar -= 5 * f / 8; }             /* soğuk suda ikinci düzeltme */
    else              { sifir -= f / 16; }
    return (float)((((int64_t)d1 * duyar) / 2097152 - sifir) / 8192) * 10;
}

static void basinc_oku(void)                        /* 20 ms'de bir çağrılır: ölç, bekle, oku */
{
    static int asama, sayac;
    static uint32_t d1;
    static float yuzey;                             /* açılıştaki hava basıncı: aracı su yüzeyinde aç! */
    uint8_t b[3], komut;
    if (!basinc_var) return;
    if (asama) {
        if (!i2c_oku(BASINC, 0x00, b, 3)) { asama = 0; return; }
        uint32_t v = (uint32_t)b[0] << 16 | (uint32_t)b[1] << 8 | b[2];
        if (asama == 1) d1 = v;
        else {
            float p = basinc_hesapla(d1, v);
            if (sayac < 10) { yuzey += p / 10; sayac++; }
            else {
                float yeni = (p - yuzey) / (SU_YOGUNLUGU * 9.81f);
                if (derinlik_an) derinlik_hizi += 0.3f * ((yeni - derinlik) / 0.04f - derinlik_hizi);
                derinlik = yeni; derinlik_an = ms;
            }
        }
    }
    asama = asama == 1 ? 2 : 1;
    komut = asama == 1 ? 0x4A : 0x5A;               /* sırayla basınç ve sıcaklık ölçtür */
    if (!i2c_yaz(BASINC, &komut, 1)) asama = 0;
}

/* ------------------------------------------------ motorlar */
static const float YATAY[4][3] = {                  /* ileri, yan, dönüş */
    { 1,  1,  1 },                                  /* ön sol,   PE9  */
    { 1, -1, -1 },                                  /* ön sağ,   PE11 */
    { 1, -1,  1 },                                  /* arka sol, PE13 */
    { 1,  1, -1 },                                  /* arka sağ, PE14 */
};

static uint32_t darbe(float guc) { return (uint32_t)(1500 + (int)(400 * sinirla(guc, 1))); }

static void motorlara_yaz(float il, float ya, float don, float dikey)
{
    float m[4], buyuk = 1;
    for (int i = 0; i < 4; i++) {
        m[i] = YATAY[i][0] * il + YATAY[i][1] * ya + YATAY[i][2] * don;
        if (fabsf(m[i]) > buyuk) buyuk = fabsf(m[i]);
    }
    for (int i = 0; i < 4; i++) TIM(TIM1, 0x34 + 4 * i) = darbe(m[i] / buyuk);
    TIM(TIM3, 0x3C) = TIM(TIM3, 0x40) = darbe(dikey);
}

static float dikey_komut(void)
{
    if (hedef_derinlik <= 0 || !taze(derinlik_an, 500)) return 0;             /* ölçüm yoksa itme: araç kendisi yüzer */
    float k = KP_DERINLIK * (hedef_derinlik - derinlik) - KD_DERINLIK * derinlik_hizi + YUZERLIK;
    if (taze(sonar_an, 1000) && irtifa < EN_AZ_IRTIFA && k > 0) k = 0;        /* dibe çarpma */
    return sinirla(k, 1);
}

/* ------------------------------------------------ telemetri (Ders 2'deki 28 baytlık paket) */
typedef struct __attribute__((packed)) {
    uint8_t  baslik[2];
    uint16_t sira;
    uint32_t zaman_ms;
    float    x, y;
    uint16_t irtifa_cm, derinlik_cm, yon_cderece, pil_mv;
    uint8_t  durum, bayrak;
    uint16_t crc;
} Paket;

static uint16_t crc16(const uint8_t *veri, int n)
{
    uint16_t crc = 0xFFFF;
    for (int i = 0; i < n; i++) {
        crc ^= (uint16_t)(veri[i] << 8);
        for (int b = 0; b < 8; b++) crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
    }
    return crc;
}

static uint16_t yuzde(float v) { return v <= 0 ? 0 : (uint16_t)(v * 100 + 0.5f); }

static Paket paket;
static uint32_t gidecek = sizeof(Paket);

static void telemetri_hazirla(uint8_t durum, uint16_t pil_mv)
{
    static uint16_t sira;
    uint8_t bayrak = (uint8_t)((taze(gps_an, 2500) ? GPS_IYI : 0) | (taze(pusula_an, 500) ? PUSULA_IYI : 0) | (taze(derinlik_an, 500) ? DERINLIK_IYI : 0)
                             | (taze(sonar_an, 1000) ? SONAR_IYI : 0) | (su ? SU_VAR : 0) | (gps_yeni ? GPS_YENI : 0));
    gps_yeni = 0;
    paket = (Paket){ { 0xAA, 0x55 }, ++sira, ms, gps_x, gps_y, yuzde(irtifa), yuzde(derinlik), yuzde(yon), pil_mv, durum, bayrak, 0 };
    paket.crc = crc16((const uint8_t *)&paket, 26);
    gidecek = 0;
}

static void telemetri_yolla(void)                   /* beklemeden: hat boşaldıkça birer bayt */
{
    while (gidecek < sizeof paket && (SR(USART2) & (1u << 7))) DR(USART2) = ((const uint8_t *)&paket)[gidecek++];
}

static uint16_t pil_oku(void)
{
    ADC1_CR2 |= 1u << 30;
    for (int i = 0; i < 2000; i++)
        if (ADC1_SR & 2u) return (uint16_t)(ADC1_DR * REFERANS_MV / 4095 * PIL_ORANI);
    return 0;
}

/* ------------------------------------------------ açılış */
static void bacak(uint32_t p, int no, uint32_t islev)
{
    MODER(p) = (MODER(p) & ~(3u << (2 * no))) | 2u << (2 * no);
    volatile uint32_t *af = no < 8 ? &AFRL(p) : &AFRH(p);
    *af = (*af & ~(15u << (4 * (no % 8)))) | islev << (4 * (no % 8));
}

static void darbe_ac(uint32_t t)
{
    TIM(t, 0x28) = 16 - 1;                          /* bir sayım = 1 mikrosaniye */
    TIM(t, 0x2C) = 20000 - 1;                       /* 20 ms'de bir darbe */
    TIM(t, 0x18) = TIM(t, 0x1C) = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    for (uint32_t k = 0x34; k <= 0x40; k += 4) TIM(t, k) = 1500;              /* dur */
    TIM(t, 0x14) = 1;
}

static void donanimi_hazirla(void)
{
    RCC_AHB1ENR |= 0x1F;                                                      /* A, B, C, D, E bacakları */
    RCC_APB1ENR |= (1u << 1) | (1u << 17) | (1u << 18) | (1u << 19) | (1u << 21);   /* TIM3, USART2, USART3, UART4, I2C1 */
    RCC_APB2ENR |= (1u << 0) | (1u << 8);                                     /* TIM1, ADC1 */
    bacak(GPIOA, 2, 7); bacak(GPIOA, 3, 7);
    bacak(GPIOD, 9, 7);
    bacak(GPIOC, 11, 8);
    OTYPER(GPIOB) |= (1u << 6) | (1u << 7);
    PUPDR(GPIOB) |= (1u << 12) | (1u << 14);
    bacak(GPIOB, 6, 4); bacak(GPIOB, 7, 4);
    PUPDR(GPIOC) |= 2u << 2;                                                  /* PC1: su yokken 0 */
    MODER(GPIOC) |= 3u << 8;                                                  /* PC4: analog */
    MODER(GPIOD) |= (1u << 24) | (1u << 28);                                  /* PD12 yeşil, PD14 kırmızı LED */
    BRR(USART2) = 139; BRR(USART3) = 1667; BRR(UART4) = 139;
    CR1(USART2) = (1u << 13) | (1u << 5) | (1u << 3) | (1u << 2);
    CR1(USART3) = CR1(UART4) = (1u << 13) | (1u << 5) | (1u << 2);
    NVIC_ISER1 = (1u << (38 - 32)) | (1u << (39 - 32)) | (1u << (52 - 32));
    i2c_ac();
    ADC1_SMPR1 = 7u << 12; ADC1_SQR3 = 14; ADC1_CR2 = 1;                      /* PC4 = kanal 14 */
    darbe_ac(TIM1); darbe_ac(TIM3);
    for (int n = 9; n <= 14; n++) if (n != 10 && n != 12) bacak(GPIOE, n, 1);
    bacak(GPIOB, 0, 2); bacak(GPIOB, 1, 2);
    TIM(TIM1, 0x20) = (1u << 0) | (1u << 4) | (1u << 8) | (1u << 12);
    TIM(TIM3, 0x20) = (1u << 8) | (1u << 12);
    TIM(TIM1, 0x44) = 1u << 15;
    TIM(TIM1, 0x00) = TIM(TIM3, 0x00) = 1;
    SYST_RVR = SAAT_HZ / 1000 - 1; SYST_CVR = 0; SYST_CSR = 7;
}

int main(void)
{
    donanimi_hazirla();
    pusula_ac();
    basinc_ac();
    IWDG_KR = 0x5555; IWDG_PR = 3; IWDG_RLR = 200; IWDG_KR = 0xCCCC;          /* program donarsa kart yeniden başlar */

    uint32_t son = ms, tur = 0;
    for (;;) {
        __asm volatile ("wfi");
        IWDG_KR = 0xAAAA;
        telemetri_yolla();
        if (jetson.hazir) { komut_coz(jetson.satir); jetson.hazir = 0; }
        if (gps.hazir)    { gps_coz(gps.satir); gps.hazir = 0; }
        if (sonar.hazir)  { sonar_coz(sonar.satir); sonar.hazir = 0; }
        if (ms - son < 20) continue;                                          /* buradan sonrası saniyede 50 kez */
        son += 20; tur++;
        basinc_oku();
        if (tur % 2) pusula_oku();
        if (IDR(GPIOC) & (1u << 1)) su = 1;                                   /* bir kez su görüldüyse alarm kalır */

        uint8_t durum = su ? SU_ALARMI : !komut_geldi || ms < 2000 ? BEKLIYOR : ms - komut_an > KOMUT_SURESI ? KOMUT_YOK : SURUYOR;
        if (durum == SURUYOR) motorlara_yaz(ileri, yan, donus, dikey_komut());
        else motorlara_yaz(0, 0, 0, 0);                                       /* araç hafif: motorlar durunca kendisi yüzeye çıkar */
        ODR(GPIOD) = (durum == SURUYOR ? 1u << 12 : 0) | (su ? 1u << 14 : 0);
        if (tur % 3 == 0) telemetri_hazirla(durum, pil_oku());
    }
}
