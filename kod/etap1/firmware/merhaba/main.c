/* Merhaba STM32: USART2'den selam gönderir, yeşil LED'i (PD12) yakar.
   HAL kütüphanesi yok: her satır doğrudan bir yazmaca (register) dokunur. */
#include <stdint.h>

#define REG(adres) (*(volatile uint32_t *)(adres))
#define RCC_AHB1ENR  REG(0x40023830)   /* GPIO saatleri */
#define RCC_APB1ENR  REG(0x40023840)   /* USART2 saati */
#define GPIOA_MODER  REG(0x40020000)
#define GPIOA_AFRL   REG(0x40020020)
#define GPIOD_MODER  REG(0x40020C00)
#define GPIOD_ODR    REG(0x40020C14)
#define USART2_SR    REG(0x40004400)
#define USART2_DR    REG(0x40004404)
#define USART2_BRR   REG(0x40004408)
#define USART2_CR1   REG(0x4000440C)

static void yaz(const char *s)
{
    while (*s) {
        while (!(USART2_SR & (1u << 7))) {}   /* TXE: gönderme kutusu boşalsın */
        USART2_DR = (uint8_t)*s++;
    }
}

int main(void)
{
    RCC_AHB1ENR |= (1u << 0) | (1u << 3);    /* GPIOA ve GPIOD saatini aç */
    RCC_APB1ENR |= (1u << 17);               /* USART2 saatini aç */
    GPIOA_MODER |= (2u << 4);                /* PA2: alternatif işlev */
    GPIOA_AFRL  |= (7u << 8);                /* PA2 = AF7, yani USART2_TX */
    USART2_BRR = 139;                        /* 16 MHz / 115200 baud */
    USART2_CR1 = (1u << 13) | (1u << 3);     /* USART aç + gönderici aç */
    GPIOD_MODER |= (1u << 24);               /* PD12: çıkış */
    GPIOD_ODR   |= (1u << 12);               /* yeşil LED yanar */
    yaz("Merhaba, STM32\r\n");
    for (;;) {}
}
