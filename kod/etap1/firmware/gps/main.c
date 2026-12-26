/* GPS okuyucu: seri hattan gelen GGA satırını çözer, güvenilirse konumu metreye çevirip bildirir.
   Şamandıraya da araca da aynı program konur. */
#include <stdint.h>
#include <string.h>
#include <math.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)
#define RCC_APB1ENR  REG(0x40023840)
#define GPIOA_MODER  REG(0x40020000)
#define GPIOA_AFRL   REG(0x40020020)
#define GPIOD_MODER  REG(0x40020C00)
#define GPIOD_AFRH   REG(0x40020C24)
#define USART2_SR    REG(0x40004400)
#define USART2_DR    REG(0x40004404)
#define USART2_BRR   REG(0x40004408)
#define USART2_CR1   REG(0x4000440C)
#define USART3_DR    REG(0x40004804)
#define USART3_BRR   REG(0x40004808)
#define USART3_CR1   REG(0x4000480C)
#define NVIC_ISER1   REG(0xE000E104)

static char satir[96];
static volatile int hazir;
static double enlem0, boylam0;          /* başlangıç noktası: ilk güvenilir ölçüm */
static int basladi;

void SysTick_Handler(void) {}

void USART3_IRQHandler(void)
{
    static char gelen[96];
    static int n;
    char c = (char)USART3_DR;
    if (c == '$') n = 0;
    if (c == '\r') { gelen[n] = 0; memcpy(satir, gelen, (size_t)n + 1); hazir = 1; n = 0; }
    else if (c != '\n' && n < 95) gelen[n++] = c;
}

static int onaltilik(char c) { return c <= '9' ? c - '0' : c - 'A' + 10; }

static int iki_hane(const char *s) { return onaltilik(s[0]) * 16 + onaltilik(s[1]); }

static double sayi_oku(const char *s)
{
    double v = 0, basamak = 1;
    for (; *s >= '0' && *s <= '9'; s++) v = v * 10 + (*s - '0');
    if (*s == '.')
        for (s++; *s >= '0' && *s <= '9'; s++) v += (*s - '0') * (basamak /= 10);
    return v;
}

/* Satır yolda bozuldu mu? */
static int saglam(const char *s)
{
    uint8_t t = 0;
    for (s++; *s && *s != '*'; s++)
        t ^= (uint8_t)*s;
    return *s && t == iki_hane(s + 1);
}

/* 4059.1234 -> 40 derece 59.1234 dakika */
static double derece(const char *s)
{
    double v = sayi_oku(s);
    int d = (int)(v / 100);
    return d + (v - 100 * d) / 60;
}

static void harf(char c) { while (!(USART2_SR & (1u << 7))) {} USART2_DR = (uint8_t)c; }
static void yaz(const char *s) { while (*s) harf(*s++); }
static void ondalik(double v)           /* bir basamak */
{
    char t[12]; int n = 0;
    long k = lround(fabs(v) * 10);
    if (v < 0 && k) harf('-');
    do { t[n++] = (char)('0' + k % 10); k /= 10; } while (k || n < 2);
    while (n > 1) harf(t[--n]);
    harf('.'); harf(t[0]);
}

static const char *alan(const char *s, int no)
{
    while (no && *s) if (*s++ == ',') no--;
    return s;
}

static void coz(const char *s)
{
    if (strncmp(s, "$GPGGA", 6)) return;
    if (!saglam(s)) { yaz("bozuk\r\n"); return; }
    int uydu = (int)sayi_oku(alan(s, 7));
    double hdop = sayi_oku(alan(s, 8));
    if (uydu < 7 || hdop > 1.5) { yaz("bekle "); ondalik(uydu); yaz(" "); ondalik(hdop); yaz("\r\n"); return; }
    double enlem = derece(alan(s, 2)), boylam = derece(alan(s, 4));
    if (!basladi) { enlem0 = enlem; boylam0 = boylam; basladi = 1; }
    yaz("konum "); ondalik(uydu); yaz(" "); ondalik(hdop); yaz(" ");
    ondalik((enlem - enlem0) * 111320);
    yaz(" "); ondalik((boylam - boylam0) * 111320 * cos(enlem0 * 3.14159265358979 / 180)); yaz("\r\n");
}

int main(void)
{
    RCC_AHB1ENR |= (1u << 0) | (1u << 3);
    RCC_APB1ENR |= (1u << 17) | (1u << 18);
    GPIOA_MODER |= (2u << 4) | (2u << 6);
    GPIOA_AFRL  |= (7u << 8) | (7u << 12);
    USART2_BRR = 139;
    USART2_CR1 = (1u << 13) | (1u << 3) | (1u << 2);
    GPIOD_MODER |= (2u << 18);                          /* PD9: GPS alıcısının veri hattı */
    GPIOD_AFRH  |= (7u << 4);
    USART3_BRR = 1667;                                  /* GPS alıcıları genelde 9600 ile konuşur */
    USART3_CR1 = (1u << 13) | (1u << 5) | (1u << 2);
    NVIC_ISER1 = 1u << (39 - 32);
    for (;;) {
        __asm volatile ("cpsid i");         /* son harf tam uyurken gelirse kaçmasın */
        if (!hazir) __asm volatile ("wfi");
        __asm volatile ("cpsie i");
        if (hazir) { hazir = 0; coz(satir); }
    }
}
