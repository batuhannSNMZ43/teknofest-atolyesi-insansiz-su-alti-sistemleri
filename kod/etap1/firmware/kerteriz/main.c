/* STM32 Oto Kerteriz: saniyede 50 kez yönü okur, PID ile dönüş komutunu bulur, iki iticiye uygular. */
#include <stdint.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define RCC_APB2ENR  REG(0x40023844)
#define GPIOA_MODER  REG(0x40020000)
#define GPIOA_AFRL   REG(0x40020020)
#define GPIOE_MODER  REG(0x40021000)
#define GPIOE_AFRH   REG(0x40021024)
#define USART2_SR    REG(0x40004400)
#define USART2_DR    REG(0x40004404)
#define USART2_BRR   REG(0x40004408)
#define USART2_CR1   REG(0x4000440C)
#define TIM1_CR1     REG(0x40010000)
#define TIM1_EGR     REG(0x40010014)
#define TIM1_CCMR1   REG(0x40010018)
#define TIM1_CCER    REG(0x40010020)
#define TIM1_PSC     REG(0x40010028)
#define TIM1_ARR     REG(0x4001002C)
#define TIM1_CCR1    REG(0x40010034)
#define TIM1_CCR2    REG(0x40010038)
#define TIM1_BDTR    REG(0x40010044)
#define SYST_CSR     REG(0xE000E010)
#define SYST_RVR     REG(0xE000E014)
#define SYST_CVR     REG(0xE000E018)
#define SAAT_HZ      72000000u         /* emülatördeki SysTick saati; gerçek kartta saat ayarına göre */

/* pusula ve jiroskop değerleri: gerçek kartta sensör sürücüsü, simülasyonda araç simülatörü yazar */
typedef struct { float hedef, yon, donus_hizi; } Girdi;
#define GIRDI ((volatile Girdi *)0x2001C000)

static const float KP = 0.04f, KI = 0.02f, KD = 0.015f;
static const float DT = 0.02f;          /* 20 ms */
static float toplam;

static float aci_farki(float hedef, float yon)
{
    float fark = hedef - yon;
    while (fark >= 180) fark -= 360;
    while (fark < -180) fark += 360;
    return fark;
}

static float kerteriz(float hedef, float yon, float donus_hizi)
{
    float hata = aci_farki(hedef, yon);
    if (hata > -15 && hata < 15)
        toplam += hata * DT;

    float komut = KP * hata + KI * toplam - KD * donus_hizi;
    if (komut > 1)  komut = 1;
    if (komut < -1) komut = -1;
    return komut;
}

static void iticilere_yaz(float komut)
{
    int fark = (int)(400 * komut);      /* mikrosaniye */
    TIM1_CCR1 = 1500 + fark;            /* sol itici, PE9 */
    TIM1_CCR2 = 1500 - fark;            /* sağ itici, PE11 */
}

static volatile uint32_t ms;
void SysTick_Handler(void) { ms++; }

static void harf(char c) { while (!(USART2_SR & (1u << 7))) {} USART2_DR = (uint8_t)c; }
static void sayi(int v)
{
    char t[12]; int n = 0;
    if (v < 0) { harf('-'); v = -v; }
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) harf(t[--n]);
    harf('\r'); harf('\n');
}

static void donanimi_hazirla(void)
{
    RCC_AHB1ENR |= (1u << 0) | (1u << 4);             /* A ve E bacakları */
    RCC_APB1ENR |= (1u << 17);
    RCC_APB2ENR |= (1u << 0);                         /* TIM1 */
    GPIOA_MODER |= (2u << 4) | (2u << 6);
    GPIOA_AFRL  |= (7u << 8) | (7u << 12);
    USART2_BRR = 139;
    USART2_CR1 = (1u << 13) | (1u << 3) | (1u << 2);
    GPIOE_MODER |= (2u << 18) | (2u << 22);           /* PE9 ve PE11: TIM1 çıkışı */
    GPIOE_AFRH  |= (1u << 4) | (1u << 12);
    TIM1_PSC = 16 - 1;                                /* 16 MHz / 16: bir sayım = 1 mikrosaniye */
    TIM1_ARR = 20000 - 1;                             /* 20 ms'de bir darbe */
    TIM1_CCMR1 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM1_CCR1 = TIM1_CCR2 = 1500;                     /* dur */
    TIM1_EGR = 1;
    TIM1_CCER = (1u << 0) | (1u << 4);
    TIM1_BDTR = 1u << 15;
    TIM1_CR1 = 1;
    SYST_RVR = SAAT_HZ / 1000 - 1;
    SYST_CVR = 0;
    SYST_CSR = 7;
}

int main(void)
{
    donanimi_hazirla();
    uint32_t son = 0;
    for (;;) {
        __asm volatile ("wfi");
        if (ms - son < 20) continue;    /* tam 20 ms'de bir */
        son += 20;
        float komut = kerteriz(GIRDI->hedef, GIRDI->yon,
                               GIRDI->donus_hizi);
        iticilere_yaz(komut);
        sayi((int)(komut * 1000));      /* izlemek için */
    }
}
