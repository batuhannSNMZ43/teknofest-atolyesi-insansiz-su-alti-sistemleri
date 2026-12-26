/* STM32 iticiler: dört komutu (ileri, yan, dönüş, dikey) altı iticiye dağıtır, altı ayrı darbe üretir. */
#include <stdint.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define RCC_APB2ENR  REG(0x40023844)
#define GPIOE_MODER  REG(0x40021000)
#define GPIOE_AFRH   REG(0x40021024)
#define GPIOB_MODER  REG(0x40020400)
#define GPIOB_AFRL   REG(0x40020420)
#define TIM1_CR1     REG(0x40010000)
#define TIM1_EGR     REG(0x40010014)
#define TIM1_CCMR1   REG(0x40010018)
#define TIM1_CCMR2   REG(0x4001001C)
#define TIM1_CCER    REG(0x40010020)
#define TIM1_PSC     REG(0x40010028)
#define TIM1_ARR     REG(0x4001002C)
#define TIM1_CCR1    REG(0x40010034)
#define TIM1_CCR2    REG(0x40010038)
#define TIM1_CCR3    REG(0x4001003C)
#define TIM1_CCR4    REG(0x40010040)
#define TIM1_BDTR    REG(0x40010044)
#define TIM3_CR1     REG(0x40000400)
#define TIM3_EGR     REG(0x40000414)
#define TIM3_CCMR2   REG(0x4000041C)
#define TIM3_CCER    REG(0x40000420)
#define TIM3_PSC     REG(0x40000428)
#define TIM3_ARR     REG(0x4000042C)
#define TIM3_CCR3    REG(0x4000043C)
#define TIM3_CCR4    REG(0x40000440)
#define SYST_CSR     REG(0xE000E010)
#define SYST_RVR     REG(0xE000E014)
#define SYST_CVR     REG(0xE000E018)
#define SAAT_HZ      72000000u         /* emülatördeki SysTick saati; gerçek kartta saat ayarına göre */

/* Komutları kerteriz ve irtifa kontrolü verir; simülasyonda dışarıdan yazılır. */
typedef struct { float ileri, yan, donus, dikey; } Komut;
#define KOMUT ((volatile Komut *)0x2001C000)

static const float YATAY[4][3] = {
    /* ileri, yan, dönüş */
    { 1,  1,  1 },      /* ön sol,   PE9  */
    { 1, -1, -1 },      /* ön sağ,   PE11 */
    { 1, -1,  1 },      /* arka sol, PE13 */
    { 1,  1, -1 },      /* arka sağ, PE14 */
};

static void dagit(float ileri, float yan, float donus, float motor[4])
{
    float buyuk = 1;
    for (int i = 0; i < 4; i++) {
        motor[i] = YATAY[i][0] * ileri
                 + YATAY[i][1] * yan
                 + YATAY[i][2] * donus;
        float boy = motor[i] < 0 ? -motor[i] : motor[i];
        if (boy > buyuk)  buyuk = boy;
    }
    for (int i = 0; i < 4; i++)
        motor[i] /= buyuk;       /* aynı oranda küçült */
}

static int darbe(float guc)      /* 1100..1900 mikrosaniye */
{
    if (guc > 1)  guc = 1;
    if (guc < -1) guc = -1;
    return 1500 + (int)(400 * guc);
}

static void iticilere_yaz(const float motor[4], float dikey)
{
    TIM1_CCR1 = darbe(motor[0]);        /* ön sol */
    TIM1_CCR2 = darbe(motor[1]);        /* ön sağ */
    TIM1_CCR3 = darbe(motor[2]);        /* arka sol */
    TIM1_CCR4 = darbe(motor[3]);        /* arka sağ */
    TIM3_CCR3 = TIM3_CCR4 = darbe(dikey);
}

static volatile uint32_t ms;
void SysTick_Handler(void) { ms++; }

static void donanimi_hazirla(void)
{
    RCC_AHB1ENR |= (1u << 1) | (1u << 4);             /* B ve E bacakları */
    RCC_APB1ENR |= (1u << 1);                         /* TIM3 */
    RCC_APB2ENR |= (1u << 0);                         /* TIM1 */
    GPIOE_MODER |= (2u << 18) | (2u << 22) | (2u << 26) | (2u << 28);   /* PE9, PE11, PE13, PE14 */
    GPIOE_AFRH  |= (1u << 4) | (1u << 12) | (1u << 20) | (1u << 24);
    GPIOB_MODER |= (2u << 0) | (2u << 2);             /* PB0, PB1 */
    GPIOB_AFRL  |= (2u << 0) | (2u << 4);
    TIM1_PSC = TIM3_PSC = 16 - 1;                     /* bir sayım = 1 mikrosaniye */
    TIM1_ARR = TIM3_ARR = 20000 - 1;                  /* 20 ms'de bir darbe */
    TIM1_CCMR1 = TIM1_CCMR2 = TIM3_CCMR2 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM1_CCR1 = TIM1_CCR2 = TIM1_CCR3 = TIM1_CCR4 = 1500;                /* dur */
    TIM3_CCR3 = TIM3_CCR4 = 1500;
    TIM1_EGR = TIM3_EGR = 1;
    TIM1_CCER = (1u << 0) | (1u << 4) | (1u << 8) | (1u << 12);
    TIM3_CCER = (1u << 8) | (1u << 12);
    TIM1_BDTR = 1u << 15;
    TIM1_CR1 = TIM3_CR1 = 1;
    SYST_RVR = SAAT_HZ / 1000 - 1;
    SYST_CVR = 0;
    SYST_CSR = 7;
}

int main(void)
{
    donanimi_hazirla();
    while (ms < 2000)            /* ESC'ler 'dur' görmek ister */
        __asm volatile ("wfi");

    uint32_t son = ms;
    for (;;) {
        __asm volatile ("wfi");
        if (ms - son < 20) continue;    /* tam 20 ms'de bir */
        son += 20;
        float motor[4];
        dagit(KOMUT->ileri, KOMUT->yan, KOMUT->donus, motor);
        iticilere_yaz(motor, KOMUT->dikey);
    }
}
