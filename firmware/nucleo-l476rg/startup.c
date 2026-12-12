/* Partida minima do Cortex-M4F: liga a FPU, copia .data, zera .bss e chama main. */
#include <stdint.h>

extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
int main(void);

static void parado(void) { for (;;) { } }

void Reset_Handler(void)
{
    *(volatile uint32_t *)0xE000ED88 |= 0xFu << 20;       /* FPU (CP10/CP11) */
    __asm volatile("dsb; isb");
    for (uint32_t *s = &_sidata, *d = &_sdata; d < &_edata;) *d++ = *s++;
    for (uint32_t *d = &_sbss; d < &_ebss;) *d++ = 0;
    main();
    parado();
}

__attribute__((section(".isr_vector"), used))
static void (*const vetores[16])(void) = {
    (void (*)(void))&_estack, Reset_Handler, parado, parado, parado, parado, parado,
    0, 0, 0, 0, parado, parado, 0, parado, parado
};
