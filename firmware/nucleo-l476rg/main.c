/* Firmware da Nucleo-L476RG (STM32L476RG, Cortex-M4F a 80 MHz), sem HAL.
 * Protocolo em docs/PROTOCOLO.md pela porta serial virtual do ST-Link (USART2, PA2/PA3).
 * LED LD2 (PA5) acende durante o evento.
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include "modelo.h"

#define REG(a) (*(volatile uint32_t *)(a))
#define RCC_CR       REG(0x40021000)
#define RCC_CFGR     REG(0x40021008)
#define RCC_PLLCFGR  REG(0x4002100C)
#define RCC_AHB2ENR  REG(0x4002104C)
#define RCC_APB1ENR1 REG(0x40021058)
#define FLASH_ACR    REG(0x40022000)
#define GPIOA_MODER  REG(0x48000000)
#define GPIOA_BSRR   REG(0x48000018)
#define GPIOA_AFRL   REG(0x48000020)
#define USART_CR1    REG(0x40004400)
#define USART_BRR    REG(0x4000440C)
#define USART_ISR    REG(0x4000441C)
#define USART_ICR    REG(0x40004420)
#define USART_RDR    REG(0x40004424)
#define USART_TDR    REG(0x40004428)
#define DEMCR        REG(0xE000EDFC)
#define DWT_CTRL     REG(0xE0001000)
#define CICLOS       REG(0xE0001004)

#ifdef MODELO_INT8
#define VARIANTE ",\"variante\":\"int8\""
#else
#define VARIANTE ""
#endif
#define HZ 80000000u
#define PIX (MODELO_IMG * MODELO_IMG)
#define LIMIAR 0.5f
#define CONFIRMA 3
#define ESPERA (HZ / 2)          /* 500 ms sem byte: descarta o quadro */

static uint8_t quadro[PIX];

static void iniciar(void)
{
    FLASH_ACR = 4u | (1u << 8) | (1u << 9) | (1u << 10);  /* 4 esperas, prefetch e caches */
    RCC_PLLCFGR = 1u | (40u << 8) | (1u << 24);           /* MSI 4 MHz x40 / 2 = 80 MHz */
    RCC_CR |= 1u << 24;
    while (!(RCC_CR & (1u << 25))) { }
    RCC_CFGR |= 3u;
    while ((RCC_CFGR & 0xCu) != 0xCu) { }

    RCC_AHB2ENR |= 1u;
    RCC_APB1ENR1 |= 1u << 17;
    (void)RCC_APB1ENR1;
    GPIOA_MODER = (GPIOA_MODER & ~((0xFu << 4) | (3u << 10))) | (0xAu << 4) | (1u << 10);
    GPIOA_AFRL = (GPIOA_AFRL & ~(0xFFu << 8)) | (0x77u << 8);   /* PA2, PA3 = AF7 */
    USART_BRR = (HZ + 57600) / 115200;
    USART_CR1 = 1u | (1u << 2) | (1u << 3);

    DEMCR |= 1u << 24;
    CICLOS = 0;
    DWT_CTRL |= 1u;
}

/* -1 se nada chegar em 500 ms */
static int ler_byte(void)
{
    uint32_t t0 = CICLOS;
    for (;;) {
        uint32_t s = USART_ISR;
        if (s & (1u << 3)) USART_ICR = 1u << 3;           /* limpa estouro */
        if (s & (1u << 5)) return (uint8_t)USART_RDR;
        if (CICLOS - t0 > ESPERA) return -1;
    }
}

static void enviar(const char *s)
{
    for (; *s; s++) {
        while (!(USART_ISR & (1u << 7))) { }
        USART_TDR = (uint8_t)*s;
    }
}

static int esperar_comando(void)
{
    int c, anterior = -1;
    for (;;) {
        c = ler_byte();
        if (c < 0) { anterior = -1; continue; }
        if (anterior == 0xAA && c == 0x55) return ler_byte();
        anterior = c;
    }
}

static void led(int aceso) { GPIOA_BSRR = aceso ? (1u << 5) : (1u << 21); }

int main(void)
{
    static char txt[160];
    int seguidas = 0, em_evento = 0;
    uint32_t n = 0;

    iniciar();
    for (;;) {
        int cmd = esperar_comando();

        if (cmd == 'I') {
            snprintf(txt, sizeof txt, "{\"id\":\"pessoa_cnn\",\"placa\":\"nucleo-l476rg\","
                     "\"proto\":1,\"img\":%d,\"clk_hz\":%lu" VARIANTE "}\n", MODELO_IMG, (unsigned long)HZ);
            enviar(txt);
            continue;
        }
        if (cmd == 'R') {
            seguidas = 0; em_evento = 0; n = 0;
            led(0);
            enviar("{\"ok\":\"reset\"}\n");
            continue;
        }
        if (cmd != 'F') continue;

        uint32_t soma = 0;
        int i;
        for (i = 0; i < PIX; i++) {
            int c = ler_byte();
            if (c < 0) break;
            quadro[i] = (uint8_t)c;
            soma += (uint32_t)c;
        }
        if (i < PIX) {
            snprintf(txt, sizeof txt, "{\"erro\":\"frame incompleto\",\"recebidos\":%d}\n", i);
            enviar(txt);
            continue;
        }

        uint32_t t0 = CICLOS;
        float p = modelo_prob_u8(quadro);
        uint32_t lat_us = (CICLOS - t0) / (HZ / 1000000u);

        seguidas = (p >= LIMIAR) ? seguidas + 1 : 0;
        if (!em_evento && seguidas >= CONFIRMA) em_evento = 1;
        else if (em_evento && seguidas == 0)    em_evento = 0;
        led(em_evento);

        n++;
        snprintf(txt, sizeof txt, "{\"n\":%lu,\"p\":%.6f,\"lat_us\":%lu,\"evento\":%d,\"soma\":%lu}\n",
                 (unsigned long)n, (double)p, (unsigned long)lat_us, em_evento, (unsigned long)soma);
        enviar(txt);
    }
}
