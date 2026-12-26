/* STM32 pusula: manyetometreyi I2C1'den okur, yönü hesaplar, USART2'den saniyede 20 satır yazar. */
#include <math.h>
#include <stdint.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define GPIOA_MODER  REG(0x40020000)
#define GPIOA_AFRL   REG(0x40020020)
#define GPIOB_MODER  REG(0x40020400)
#define GPIOB_OTYPER REG(0x40020404)
#define GPIOB_AFRL   REG(0x40020420)
#define USART2_SR    REG(0x40004400)
#define USART2_DR    REG(0x40004404)
#define USART2_BRR   REG(0x40004408)
#define USART2_CR1   REG(0x4000440C)
#define I2C1_CR1     REG(0x40005400)
#define I2C1_CR2     REG(0x40005404)
#define I2C1_DR      REG(0x40005410)
#define I2C1_SR1     REG(0x40005414)
#define I2C1_SR2     REG(0x40005418)
#define I2C1_CCR     REG(0x4000541C)
#define I2C1_TRISE   REG(0x40005420)
#define SYST_CSR     REG(0xE000E010)
#define SYST_RVR     REG(0xE000E014)
#define SYST_CVR     REG(0xE000E018)
#define SAAT_HZ      72000000u         /* emülatördeki SysTick saati; gerçek kartta saat ayarına göre */

#define PUSULA      0x1E       /* sensörün 7 bitlik adresi */
#define KIMLIK      0x0F       /* yazmaç: "sen kimsin?" */
#define AYAR3       0x22       /* yazmaç: ölçüm kipi */
#define OLCUM       0x28       /* yazmaç: x, sonra y; ikişer bayt */
#define UT_SAYIM    0.014f     /* bir sayım kaç mikrotesla */

#define KAYMA_X     0.0f       /* kalibrasyondan gelir */
#define KAYMA_Y     0.0f

static volatile uint32_t ms;
void SysTick_Handler(void) { ms++; }

static void harf(char c) { while (!(USART2_SR & (1u << 7))) {} USART2_DR = (uint8_t)c; }
static void yaz(const char *s) { while (*s) harf(*s++); }
static void sayi(int32_t v)
{
    char t[12]; int n = 0;
    if (v < 0) { harf('-'); v = -v; }
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) harf(t[--n]);
}

static int bekle(uint32_t bit)
{
    for (int i = 0; i < 20000; i++)
        if (I2C1_SR1 & bit) return 1;
    return 0;
}

static int seslen(uint8_t adres, int oku)
{
    I2C1_CR1 |= (1u << 8) | (1u << 10);     /* başlat */
    if (!bekle(1u << 0)) return 0;
    I2C1_DR = (adres << 1) | oku;
    if (!bekle(1u << 1)) return 0;          /* onay geldi mi? */
    (void)I2C1_SR2;
    return 1;
}

static int oku(uint8_t yazmac, uint8_t *veri, int n)
{
    if (!seslen(PUSULA, 0)) return 0;
    I2C1_DR = yazmac;
    if (!bekle(1u << 7)) return 0;
    if (!seslen(PUSULA, 1)) return 0;
    for (int i = 0; i < n; i++) {
        if (i == n - 1)                     /* son bayt: bitir */
            I2C1_CR1 = (I2C1_CR1 & ~(1u << 10)) | (1u << 9);
        if (!bekle(1u << 6)) return 0;
        veri[i] = (uint8_t)I2C1_DR;
    }
    return 1;
}

static void yazmaca_yaz(uint8_t yazmac, uint8_t deger)
{
    if (!seslen(PUSULA, 0)) return;
    I2C1_DR = yazmac; bekle(1u << 7);
    I2C1_DR = deger;  bekle(1u << 7);
    I2C1_CR1 |= 1u << 9;                    /* bitir */
}

static float yon_hesapla(float x, float y)
{
    x = x - KAYMA_X;
    y = y - KAYMA_Y;
    float yon = atan2f(-y, x) * 57.2958f;   /* radyan → derece */
    return yon < 0 ? yon + 360 : yon;
}

static void donanimi_hazirla(void)
{
    RCC_AHB1ENR |= (1u << 0) | (1u << 1);
    RCC_APB1ENR |= (1u << 17) | (1u << 21);
    GPIOA_MODER |= (2u << 4) | (2u << 6);
    GPIOA_AFRL  |= (7u << 8) | (7u << 12);
    USART2_BRR = 139;
    USART2_CR1 = (1u << 13) | (1u << 3) | (1u << 2);
    GPIOB_OTYPER |= (1u << 6) | (1u << 7);            /* iki hat da açık kollektör */
    GPIOB_MODER  |= (2u << 12) | (2u << 14);
    GPIOB_AFRL   |= (4u << 24) | (4u << 28);          /* PB6 SCL, PB7 SDA */
    I2C1_CR2 = 16; I2C1_CCR = 80; I2C1_TRISE = 17;    /* saniyede 100 bin bit */
    I2C1_CR1 = 1;
    SYST_RVR = SAAT_HZ / 1000 - 1;
    SYST_CVR = 0;                                     /* sayaç baştan başlasın */
    SYST_CSR = 7;
}

int main(void)
{
    uint8_t kimlik, b[4];
    donanimi_hazirla();

    if (!oku(KIMLIK, &kimlik, 1) || kimlik != 0x3D) {
        yaz("Pusula cevap vermiyor\r\n");
        for (;;) __asm volatile ("wfi");
    }
    yaz("Pusula bulundu, kimlik 0x3D\r\n");
    yazmaca_yaz(AYAR3, 0);                  /* sürekli ölç */

    uint32_t son = 0;
    for (;;) {
        __asm volatile ("wfi");
        if (ms - son < 50) continue;
        son += 50;
        if (!oku(OLCUM | 0x80, b, 4)) continue;
        float x = (int16_t)(b[0] | b[1] << 8) * UT_SAYIM;
        float y = (int16_t)(b[2] | b[3] << 8) * UT_SAYIM;
        sayi(x * 100); harf(' ');
        sayi(y * 100); harf(' ');
        sayi(yon_hesapla(x, y) * 100); yaz("\r\n");
    }
}
