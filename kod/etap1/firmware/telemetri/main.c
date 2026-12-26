/* STM32 telemetri: sensör değerlerini 28 baytlık pakete koyar, CRC ekler, USART2'den saniyede 20 kez gönderir.
   Paket düzeni Jetson'daki Python koduyla aynı:  "<2sHIffHHHHBB" + CRC-16 */
#include <stdint.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define GPIOA_MODER  REG(0x40020000)
#define GPIOA_AFRL   REG(0x40020020)
#define USART2_SR    REG(0x40004400)
#define USART2_DR    REG(0x40004404)
#define USART2_BRR   REG(0x40004408)
#define USART2_CR1   REG(0x4000440C)
#define SYST_CSR     REG(0xE000E010)   /* SysTick: milisaniye sayacı */
#define SYST_RVR     REG(0xE000E014)

#define SAAT_HZ      72000000u         /* emülatördeki SysTick saati; gerçek kartta saat ayarına göre */

typedef struct __attribute__((packed)) {
    uint8_t  baslik[2];                /* aa 55 */
    uint16_t sira;
    uint32_t zaman_ms;
    float    x, y;
    uint16_t irtifa_cm, derinlik_cm, yon_cderece, pil_mv;
    uint8_t  durum, bayrak;
} Govde;                               /* 26 bayt */

typedef struct {                       /* sensör değerleri: gerçek kartta sürücüler, simülasyonda simülatör yazar */
    float x, y, irtifa, derinlik, yon;
    uint32_t pil_mv, durum, bayrak;
} Sensor;
#define SENSOR ((volatile Sensor *)0x2001C000)

static uint16_t crc16(const uint8_t *veri, int n)
{
    uint16_t crc = 0xFFFF;
    for (int i = 0; i < n; i++) {
        crc ^= (uint16_t)(veri[i] << 8);
        for (int b = 0; b < 8; b++)
            crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
    }
    return crc;
}

static void gonder(const uint8_t *p, int n)
{
    for (int i = 0; i < n; i++) {
        while (!(USART2_SR & (1u << 7))) {}
        USART2_DR = p[i];
    }
}

static uint16_t yuzde(float v) { return (uint16_t)(v * 100.0f + 0.5f); }

static volatile uint32_t ms;                   /* SysTick kesmesi her milisaniyede bir artırır */
void SysTick_Handler(void) { ms++; }

int main(void)
{
    RCC_AHB1ENR |= (1u << 0);
    RCC_APB1ENR |= (1u << 17);
    GPIOA_MODER |= (2u << 4) | (2u << 6);          /* PA2, PA3: alternatif işlev */
    GPIOA_AFRL  |= (7u << 8) | (7u << 12);         /* AF7: USART2 TX ve RX */
    USART2_BRR = 139;                              /* 16 MHz / 115200 */
    USART2_CR1 = (1u << 13) | (1u << 3) | (1u << 2);
    SYST_RVR = SAAT_HZ / 1000 - 1;                 /* her milisaniyede bir tık */
    SYST_CSR = 7;                                  /* işlemci saatiyle say, her tıkta kesme */

    uint32_t son = 0;
    uint16_t sira = 0;
    for (;;) {
        __asm volatile ("wfi");                    /* kesme gelene kadar uyu: enerji harcama */
        if (ms - son < 50) continue;               /* 50 ms'de bir: saniyede 20 paket */
        son += 50;
        uint8_t paket[28];
        Govde *g = (Govde *)paket;
        g->baslik[0] = 0xAA; g->baslik[1] = 0x55;
        g->sira = ++sira;
        g->zaman_ms = son;
        g->x = SENSOR->x; g->y = SENSOR->y;
        g->irtifa_cm = yuzde(SENSOR->irtifa);
        g->derinlik_cm = yuzde(SENSOR->derinlik);
        g->yon_cderece = yuzde(SENSOR->yon);
        g->pil_mv = (uint16_t)SENSOR->pil_mv;
        g->durum = (uint8_t)SENSOR->durum; g->bayrak = (uint8_t)SENSOR->bayrak;
        uint16_t c = crc16(paket, 26);
        paket[26] = (uint8_t)c; paket[27] = (uint8_t)(c >> 8);   /* küçük uçlu (little-endian) */
        gonder(paket, 28);
    }
}
