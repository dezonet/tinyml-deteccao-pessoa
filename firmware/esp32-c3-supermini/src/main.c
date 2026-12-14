
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "esp_log.h"

#include "driver/usb_serial_jtag.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "modelo.h"

#define PIX (MODELO_IMG * MODELO_IMG)
#define LIMIAR 0.5f
#define CONFIRMA 3

#ifdef MODELO_INT8
#define VARIANTE ",\"variante\":\"int8\""
#else
#define VARIANTE ""
#endif

static uint8_t quadro[PIX];

static int ler(uint8_t *dst, int n)
{
    return usb_serial_jtag_read_bytes(
        dst, n, pdMS_TO_TICKS(500)
    );
}

static void enviar(const char *s)
{
    usb_serial_jtag_write_bytes(
        s, strlen(s), pdMS_TO_TICKS(500)
    );
}

static int esperar_comando(void)
{
    uint8_t c;
    uint8_t anterior = 0;

    for (;;) {
        if (ler(&c, 1) != 1) {
            anterior = 0;
            continue;
        }

        if (anterior == 0xAA && c == 0x55) {
            return ler(&c, 1) == 1 ? c : -1;
        }

        anterior = c;
    }
}

static const char *TAG = "PESSOA_C3";

void app_main(void)
{
       
    usb_serial_jtag_driver_config_t usb = {
        .rx_buffer_size = 16384,
        .tx_buffer_size = 512
    };

    esp_err_t err = usb_serial_jtag_driver_install(&usb);

    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Falha ao instalar driver USB: %s",
                esp_err_to_name(err));
        return;
    }

    static char txt[160];

    int seguidas = 0;
    int em_evento = 0;

    uint32_t n = 0;
    uint32_t eventos = 0;

    for (;;) {

        
        int cmd = esperar_comando();    

        if (cmd == 'I') {
            snprintf(
                txt, sizeof(txt),
                "{\"id\":\"pessoa_cnn\","
                "\"placa\":\"esp32-c3-supermini\","
                "\"proto\":1,\"img\":%d,"
                "\"clk_hz\":160000000" VARIANTE "}\n",
                MODELO_IMG
            );

            enviar(txt);
            continue;
        }

        if (cmd == 'R') {
            seguidas = 0;
            em_evento = 0;
            n = 0;
            eventos = 0;

            enviar("{\"ok\":\"reset\"}\n");
            continue;
        }

        if (cmd != 'F') {
            continue;
        }

        int i = 0;

        while (i < PIX) {
            int k = ler(quadro + i, PIX - i);

            if (k <= 0) {
                break;
            }

            i += k;
        }

        if (i < PIX) {
            snprintf(
                txt, sizeof(txt),
                "{\"erro\":\"frame incompleto\","
                "\"recebidos\":%d}\n",
                i
            );

            enviar(txt);
            continue;
        }

        uint32_t soma = 0;

        for (i = 0; i < PIX; i++) {
            soma += quadro[i];
        }

        int64_t t0 = esp_timer_get_time();

        float p = modelo_prob_u8(quadro);

        long lat_us = (long)(
            esp_timer_get_time() - t0
        );

        seguidas = (p >= LIMIAR) ? seguidas + 1 : 0;

        if (!em_evento && seguidas >= CONFIRMA) {
            em_evento = 1;
            eventos++;
        }
        else if (em_evento && seguidas == 0) {
            em_evento = 0;
        }

        n++;

        snprintf(
            txt, sizeof(txt),
            "{\"n\":%lu,\"p\":%.6f,"
            "\"lat_us\":%ld,\"evento\":%d,"
            "\"soma\":%lu}\n",
            (unsigned long)n,
            (double)p,
            lat_us,
            em_evento,
            (unsigned long)soma
        );

        enviar(txt);
    }
}
