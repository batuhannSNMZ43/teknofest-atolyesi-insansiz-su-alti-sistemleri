/* STM32 Oto İrtifa: sonardan gelen her ölçümü süzer, PID ile dikey komutu bulur, iki dikey iticiye uygular. */
#include <stdint.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define GPIOA_MODER  REG(0x40020000)
#define GPIOA_AFRL   REG(0x40020020)
#define GPIOB_MODER  REG(0x40020400)
#define GPIOB_AFRL   REG(0x40020420)
#define GPIOD_MODER  REG(0x40020C00)
#define GPIOD_AFRH   REG(0x40020C24)
#define USART2_SR    REG(0x40004400)
#define USART2_DR    REG(0x40004404)
#define USART2_BRR   REG(0x40004408)
#define USART2_CR1   REG(0x4000440C)
#define USART3_SR    REG(0x40004800)
#define USART3_DR    REG(0x40004804)
#define USART3_BRR   REG(0x40004808)
#define USART3_CR1   REG(0x4000480C)
#define NVIC_ISER1   REG(0xE000E104)
#define TIM3_CR1     REG(0x40000400)
#define TIM3_EGR     REG(0x40000414)
#define TIM3_CCMR2   REG(0x4000041C)
#define TIM3_CCER    REG(0x40000420)
#define TIM3_PSC     REG(0x40000428)
#define TIM3_ARR     REG(0x4000042C)
#define TIM3_CCR3    REG(0x4000043C)
#define TIM3_CCR4    REG(0x40000440)

static const float HEDEF = 2.0f;        /* metre, dipten */
static const float KP = 0.7f, KI = 0.35f, KD = 0.4f;
static const float DT = 0.1f;           /* sonar saniyede 10 ölçüm verir */

/* Sonar her ölçümü bir satırla yollar: R, milimetre, satır sonu. Örnek: R2013 */
static volatile int yeni_olcum = -1;    /* mm; -1: henüz yok */

void USART3_IRQHandler(void)            /* her baytta çalışır */
{
    static int mm;
    char c = (char)USART3_DR;
    if (c == 'R')  mm = 0;
    else if (c >= '0' && c <= '9')  mm = mm * 10 + (c - '0');
    else if (c == '\r')  yeni_olcum = mm;
}

static float sonar_bekle(void)
{
    while (yeni_olcum < 0)
        __asm volatile ("wfi");         /* ölçüm gelene kadar uyu */
    float metre = yeni_olcum / 1000.0f;
    yeni_olcum = -1;
    return metre;
}

static float son[5];
static int adet;

static float ortanca(float yeni)
{
    for (int i = 0; i < 4; i++)  son[i] = son[i + 1];
    son[4] = yeni;
    if (adet < 5)  adet++;

    float s[5];
    for (int i = 0; i < adet; i++) {    /* sıraya diz */
        float v = son[5 - adet + i];
        int j = i;
        while (j > 0 && s[j - 1] > v) { s[j] = s[j - 1]; j--; }
        s[j] = v;
    }
    return adet % 2 ? s[adet / 2]
                    : (s[adet / 2 - 1] + s[adet / 2]) / 2;
}

static float toplam, onceki;

static float irtifa_tut(float irtifa)
{
    float hata = HEDEF - irtifa;
    if (hata > -0.5f && hata < 0.5f) {
        toplam += hata * DT;
        if (toplam > 1)  toplam = 1;
        if (toplam < -1) toplam = -1;
    } else {
        toplam = 0;
    }
    float hiz = (irtifa - onceki) / DT;
    onceki = irtifa;

    float komut = KP * hata + KI * toplam - KD * hiz;
    if (komut > 1)  komut = 1;
    if (komut < -1) komut = -1;
    return komut;
}

static void dikey_iticilere_yaz(float komut)
{
    TIM3_CCR3 = 1500 + (int)(400 * komut);   /* PB0 */
    TIM3_CCR4 = 1500 + (int)(400 * komut);   /* PB1 */
}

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
    RCC_AHB1ENR |= (1u << 0) | (1u << 1) | (1u << 3);   /* A, B ve D bacakları */
    RCC_APB1ENR |= (1u << 1) | (1u << 17) | (1u << 18); /* TIM3, USART2, USART3 */
    GPIOA_MODER |= (2u << 4) | (2u << 6);
    GPIOA_AFRL  |= (7u << 8) | (7u << 12);
    USART2_BRR = 139;
    USART2_CR1 = (1u << 13) | (1u << 3) | (1u << 2);
    GPIOD_MODER |= (2u << 18);                          /* PD9: sonardan gelen hat */
    GPIOD_AFRH  |= (7u << 4);
    USART3_BRR = 139;                                   /* 115200 */
    USART3_CR1 = (1u << 13) | (1u << 5) | (1u << 2);    /* bayt gelince kesme */
    NVIC_ISER1 = 1u << (39 - 32);
    GPIOB_MODER |= (2u << 0) | (2u << 2);               /* PB0 ve PB1: TIM3 çıkışı */
    GPIOB_AFRL  |= (2u << 0) | (2u << 4);
    TIM3_PSC = 16 - 1;                                  /* bir sayım = 1 mikrosaniye */
    TIM3_ARR = 20000 - 1;                               /* 20 ms'de bir darbe */
    TIM3_CCMR2 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM3_CCR3 = TIM3_CCR4 = 1500;                       /* dur */
    TIM3_EGR = 1;
    TIM3_CCER = (1u << 8) | (1u << 12);
    TIM3_CR1 = 1;
}

int main(void)
{
    donanimi_hazirla();
    float irtifa = ortanca(sonar_bekle());
    onceki = irtifa;
    for (;;) {
        float komut = irtifa_tut(irtifa);
        dikey_iticilere_yaz(komut);
        sayi((int)(komut * 1000));          /* izlemek için */

        float orta = ortanca(sonar_bekle());
        irtifa += 0.5f * (orta - irtifa);
    }
}
