/* Firmware do Pico 2: recebe frames 96x96 (cinza) pela USB serial,
 * roda o classificador de pessoa e responde uma linha JSON por comando.
 *
 * Protocolo (PC -> Pico): cabecalho AA 55, um byte de comando e, no 'F', os dados.
 *   AA 55 'I'              identifica o firmware
 *   AA 55 'R'              zera o contador e o filtro de eventos
 *   AA 55 'F' <9216 bytes> analisa um frame (cinza 0-255, linha a linha)
 * Resposta do 'F':
 *   {"n":<frame>,"p":<prob>,"lat_us":<tempo>,"evento":<0|1>,"soma":<soma dos bytes>}
 * "soma" permite ao PC conferir se o frame chegou inteiro.
 * O LED da placa acende durante o evento.
 */
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "modelo.h"

#define PIX (MODELO_IMG * MODELO_IMG)
#define LIMIAR 0.5f
#define CONFIRMA 3
#ifdef MODELO_INT8
#define VARIANTE ",\"variante\":\"int8\""
#else
#define VARIANTE ""
#endif
#define ESPERA_US 500000   /* frame incompleto: descarta e volta a sincronizar */

static uint8_t quadro[PIX];
#ifndef MODELO_INT8
static float img[PIX];
#endif

static int ler_byte(void)
{
    return getchar_timeout_us(ESPERA_US);   /* PICO_ERROR_TIMEOUT se nada chegar */
}

/* bloqueia ate o cabecalho AA 55 e devolve o byte de comando */
static int esperar_comando(void)
{
    int c, anterior = -1;
    while (true) {
        c = ler_byte();
        if (c < 0) { anterior = -1; continue; }
        if (anterior == 0xAA && c == 0x55) return ler_byte();
        anterior = c;
    }
}

int main(void)
{
    stdio_init_all();
    gpio_init(PICO_DEFAULT_LED_PIN);
    gpio_set_dir(PICO_DEFAULT_LED_PIN, GPIO_OUT);

    int seguidas = 0, em_evento = 0;
    uint32_t n = 0;

    while (true) {
        int cmd = esperar_comando();

        if (cmd == 'I') {
            printf("{\"id\":\"pessoa_cnn\",\"placa\":\"" PICO_BOARD "\",\"proto\":1,\"img\":%d,\"clk_hz\":%lu" VARIANTE "}\n",
                   MODELO_IMG, (unsigned long)clock_get_hz(clk_sys));
            continue;
        }
        if (cmd == 'R') {
            seguidas = 0; em_evento = 0; n = 0;
            gpio_put(PICO_DEFAULT_LED_PIN, 0);
            printf("{\"ok\":\"reset\"}\n");
            continue;
        }
        if (cmd != 'F') continue;

        uint32_t soma = 0;
        int i;
        for (i = 0; i < PIX; i++) {
            int c = ler_byte();
            if (c < 0) break;
            quadro[i] = (uint8_t)c;
            soma += (uint8_t)c;
        }
        if (i < PIX) {
            printf("{\"erro\":\"frame incompleto\",\"recebidos\":%d}\n", i);
            continue;
        }
#ifdef MODELO_INT8
        absolute_time_t t0 = get_absolute_time();
        float p = modelo_prob_u8(quadro);
#else
        for (i = 0; i < PIX; i++) {
            img[i] = quadro[i] / 255.0f;
        }

        absolute_time_t t0 = get_absolute_time();
        float p = modelo_prob(img);
#endif
        int64_t lat = absolute_time_diff_us(t0, get_absolute_time());

        /* filtro: CONFIRMA leituras seguidas acima do limiar */
        seguidas = (p >= LIMIAR) ? seguidas + 1 : 0;
        if (!em_evento && seguidas >= CONFIRMA) em_evento = 1;
        else if (em_evento && seguidas == 0)    em_evento = 0;
        gpio_put(PICO_DEFAULT_LED_PIN, em_evento);

        n++;
        printf("{\"n\":%lu,\"p\":%.6f,\"lat_us\":%lld,\"evento\":%d,\"soma\":%lu}\n",
               (unsigned long)n, p, (long long)lat, em_evento, (unsigned long)soma);
    }
    return 0;
}
