/* Açılış kodu: işlemci enerji alınca buradan başlar, belleği hazırlar, main'i çağırır. */
#include <stdint.h>

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
int main(void);

void Reset_Handler(void)
{
    uint32_t *kaynak = &_sidata, *hedef = &_sdata;
    while (hedef < &_edata) *hedef++ = *kaynak++;   /* ilk değerli değişkenler flash'tan RAM'e */
    for (hedef = &_sbss; hedef < &_ebss;) *hedef++ = 0;  /* sıfır değerliler temizlenir */
    main();
    for (;;) {}
}

void Default_Handler(void) { for (;;) {} }
void SysTick_Handler(void) __attribute__((weak, alias("Default_Handler")));
void USART3_IRQHandler(void) __attribute__((weak, alias("Default_Handler")));
void USART2_IRQHandler(void) __attribute__((weak, alias("Default_Handler")));
void UART4_IRQHandler(void) __attribute__((weak, alias("Default_Handler")));

/* Vektör tablosu: ilk kelime yığının tepesi, ikincisi başlangıç adresi */
__attribute__((section(".isr_vector"), used))
const void *vektorler[16 + 53] = {
    &_estack, Reset_Handler,
    Default_Handler, Default_Handler, Default_Handler, Default_Handler, Default_Handler, 0, 0, 0, 0,
    Default_Handler, Default_Handler, 0, Default_Handler, SysTick_Handler,
    [16 + 38] = USART2_IRQHandler,                  /* Jetson */
    [16 + 39] = USART3_IRQHandler,                  /* GPS */
    [16 + 52] = UART4_IRQHandler,                   /* sonar */
};
