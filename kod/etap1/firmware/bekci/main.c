/* STM32 bekçisi: Jetson'dan yarım saniye komut gelmezse iticileri durdurur.
   Bekçinin bekçisi: program donarsa kartın içindeki donanım sayacı (IWDG) kartı yeniden başlatır. */
#include <stdint.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define RCC_APB2ENR  REG(0x40023844)
#define GPIOA_MODER  REG(0x40020000)
#define GPIOA_AFRL   REG(0x40020020)
#define GPIOC_MODER  REG(0x40020800)
#define GPIOC_PUPDR  REG(0x4002080C)
#define GPIOC_IDR    REG(0x40020810)
#define GPIOD_MODER  REG(0x40020C00)
#define GPIOD_AFRH   REG(0x40020C24)
#define GPIOE_MODER  REG(0x40021000)
#define GPIOE_AFRH   REG(0x40021024)
#define USART2_SR    REG(0x40004400)
#define USART2_DR    REG(0x40004404)
#define USART2_BRR   REG(0x40004408)
#define USART2_CR1   REG(0x4000440C)
#define USART3_DR    REG(0x40004804)
#define USART3_BRR   REG(0x40004808)
#define USART3_CR1   REG(0x4000480C)
#define NVIC_ISER1   REG(0xE000E104)
#define TIM1_CR1     REG(0x40010000)
#define TIM1_EGR     REG(0x40010014)
#define TIM1_CCMR1   REG(0x40010018)
#define TIM1_CCER    REG(0x40010020)
#define TIM1_PSC     REG(0x40010028)
#define TIM1_ARR     REG(0x4001002C)
#define TIM1_CCR1    REG(0x40010034)
#define TIM1_BDTR    REG(0x40010044)
#define IWDG_KR      REG(0x40003000)
#define IWDG_PR      REG(0x40003004)
#define IWDG_RLR     REG(0x40003008)
#define SYST_CSR     REG(0xE000E010)
#define SYST_RVR     REG(0xE000E014)
#define SYST_CVR     REG(0xE000E018)

#define SAAT_HZ      16000000u

static volatile uint32_t ms;            /* açılıştan beri geçen milisaniye */
static volatile int guc;                /* son komut: yüzde -100..100 */
static volatile uint32_t son_komut;     /* o komutun geldiği an */
static volatile int komut_geldi, dondur;

void SysTick_Handler(void) { ms++; }

/* Jetson satır yollar: G60 (yüzde 60) */
void USART3_IRQHandler(void)
{
    static int sayi;
    char c = (char)USART3_DR;
    if (c == 'G')  sayi = 0;
    else if (c >= '0' && c <= '9')
        sayi = sayi * 10 + (c - '0');
    else if (c == 'X')  dondur = 1;  /* deneme */
    else if (c == '\r') {
        guc = sayi;
        son_komut = ms;     /* bekçinin saati */
        komut_geldi = 1;
    }
}

static int bekci(void)
{
    if (!komut_geldi)
        return 0;       /* hiç komut gelmedi */
    if (ms - son_komut > 500)
        return 0;       /* yarım saniye sustu */
    return guc;
}

static void donanim_bekcisi_baslat(void)
{
    IWDG_KR  = 0x5555;  /* ayarı aç */
    IWDG_PR  = 3;       /* 1 sayım = 1 ms */
    IWDG_RLR = 100;     /* süre: 100 ms */
    IWDG_KR  = 0xCCCC;  /* başlat */
}

static void donanim_bekcisini_besle(void)
{
    IWDG_KR = 0xAAAA;
}

static void harf(char c) { while (!(USART2_SR & (1u << 7))) {} USART2_DR = (uint8_t)c; }
static void yaz(const char *s) { while (*s) harf(*s++); }
static void sayi_yaz(uint32_t v)
{
    char t[12]; int n = 0;
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) harf(t[--n]);
}
static void rapor(const char *s, int darbe)
{
    sayi_yaz(ms); yaz(" "); yaz(s); yaz(" "); sayi_yaz((uint32_t)darbe); yaz("\r\n");
}

static void donanimi_hazirla(void)
{
    RCC_AHB1ENR |= (1u << 0) | (1u << 2) | (1u << 3) | (1u << 4);
    RCC_APB1ENR |= (1u << 17) | (1u << 18);
    RCC_APB2ENR |= (1u << 0);
    GPIOA_MODER |= (2u << 4) | (2u << 6);
    GPIOA_AFRL  |= (7u << 8) | (7u << 12);
    USART2_BRR = 139;
    USART2_CR1 = (1u << 13) | (1u << 3) | (1u << 2);
    GPIOD_MODER |= (2u << 18);                          /* PD9: Jetson'dan gelen hat */
    GPIOD_AFRH  |= (7u << 4);
    USART3_BRR = 139;
    USART3_CR1 = (1u << 13) | (1u << 5) | (1u << 2);
    NVIC_ISER1 = 1u << (39 - 32);
    GPIOC_PUPDR |= (2u << 0);                           /* PC0: su sensörü; kuruyken 0 */
    GPIOE_MODER |= (2u << 18);                          /* PE9: itici sinyali */
    GPIOE_AFRH  |= (1u << 4);
    TIM1_PSC = 16 - 1;
    TIM1_ARR = 20000 - 1;
    TIM1_CCMR1 = (6u << 4) | (1u << 3);
    TIM1_CCR1 = 1500;
    TIM1_EGR = 1;
    TIM1_CCER = 1;
    TIM1_BDTR = 1u << 15;
    TIM1_CR1 = 1;
    SYST_RVR = SAAT_HZ / 1000 - 1;
    SYST_CVR = 0;
    SYST_CSR = 7;
}

int main(void)
{
    donanimi_hazirla();
    donanim_bekcisi_baslat();
    rapor("acildi", 1500);
    int eski = 1500, su = 0;
    for (;;) {
        __asm volatile ("wfi");
        while (dondur) {}                       /* deneme: program kilitlendi */
        int darbe = 1500 + 4 * bekci();
        if (GPIOC_IDR & 1u) {                   /* tüpün dibinde su var */
            darbe = 1500;
            if (!su) { su = 1; rapor("su", darbe); }
        }
        TIM1_CCR1 = (uint32_t)darbe;
        if (darbe != eski) rapor(darbe == 1500 ? "dur" : "surus", darbe);
        eski = darbe;
        donanim_bekcisini_besle();
    }
}
