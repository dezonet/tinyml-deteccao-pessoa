/* Firmware da Waveshare ESP32-C6-LCD-1.47: classificador de pessoa com tela.
 * Protocolo em docs/PROTOCOLO.md pela USB Serial/JTAG. A tela mostra o quadro recebido,
 * a probabilidade (numero, barra e historico), o tempo de calculo e o estado do evento.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "driver/usb_serial_jtag.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "modelo.h"

#ifdef MODELO_INT8
#define VARIANTE ",\"variante\":\"int8\""
#define RODAPE "ESP32-C6 160 MHZ INT8"
#else
#define VARIANTE ""
#define RODAPE "ESP32-C6 RISC-V 160 MHZ"
#endif
#define PIX (MODELO_IMG * MODELO_IMG)
#define LIMIAR 0.5f
#define CONFIRMA 3

/* pinos da tela (documentacao da Waveshare) */
#define PINO_MOSI 6
#define PINO_SCLK 7
#define PINO_CS   14
#define PINO_DC   15
#define PINO_RST  21
#define PINO_LUZ  22
#define LARGURA 172
#define ALTURA  320
#define COL0    34          /* o painel de 172 colunas fica no meio das 240 do ST7789 */

#define RGB(r, g, b) ((uint16_t)((((r) & 0xF8) << 8) | (((g) & 0xFC) << 3) | ((b) >> 3)))
#define PRETO    RGB(0, 0, 0)
#define BRANCO   RGB(255, 255, 255)
#define CINZA    RGB(90, 90, 90)
#define VERDE    RGB(0, 140, 60)
#define VERMELHO RGB(200, 30, 30)
#define AMARELO  RGB(255, 210, 0)

static spi_device_handle_t spi;
static uint8_t quadro[PIX];
static uint16_t faixa[LARGURA * 16];      /* area de desenho enviada por DMA */

static void spi_enviar(const void *dados, size_t n, int eh_dado)
{
    if (!n) return;
    spi_transaction_t t = { .length = n * 8, .tx_buffer = dados };
    gpio_set_level(PINO_DC, eh_dado);
    spi_device_polling_transmit(spi, &t);
}

static void comando(uint8_t c, const uint8_t *arg, size_t n)
{
    static uint8_t buf[4];
    buf[0] = c;
    spi_enviar(buf, 1, 0);
    if (n) { memcpy(buf, arg, n); spi_enviar(buf, n, 1); }
}

/* envia faixa[] (l x a pontos, ja com bytes trocados) para (x, y) */
static void mostrar(int x, int y, int l, int a)
{
    int x0 = x + COL0, x1 = x0 + l - 1, y1 = y + a - 1;
    uint8_t cx[4] = { x0 >> 8, x0 & 0xFF, x1 >> 8, x1 & 0xFF };
    uint8_t cy[4] = { y >> 8, y & 0xFF, y1 >> 8, y1 & 0xFF };
    comando(0x2A, cx, 4);
    comando(0x2B, cy, 4);
    comando(0x2C, NULL, 0);
    spi_enviar(faixa, (size_t)l * a * 2, 1);
}

static void retangulo(int x, int y, int l, int a, uint16_t cor)
{
    uint16_t c = __builtin_bswap16(cor);
    for (int i = 0; i < l * 16; i++) faixa[i] = c;
    for (int y0 = y; y0 < y + a; y0 += 16)
        mostrar(x, y0, l, (y + a - y0) < 16 ? (y + a - y0) : 16);
}

/* fonte 5x7, uma coluna por byte */
static const char LETRAS[] = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ .-%:!";
static const uint8_t FONTE[][5] = {
    {0x3E,0x51,0x49,0x45,0x3E},{0x00,0x42,0x7F,0x40,0x00},{0x42,0x61,0x51,0x49,0x46},{0x21,0x41,0x45,0x4B,0x31},
    {0x18,0x14,0x12,0x7F,0x10},{0x27,0x45,0x45,0x45,0x39},{0x3C,0x4A,0x49,0x49,0x30},{0x01,0x71,0x09,0x05,0x03},
    {0x36,0x49,0x49,0x49,0x36},{0x06,0x49,0x49,0x29,0x1E},{0x7E,0x11,0x11,0x11,0x7E},{0x7F,0x49,0x49,0x49,0x36},
    {0x3E,0x41,0x41,0x41,0x22},{0x7F,0x41,0x41,0x22,0x1C},{0x7F,0x49,0x49,0x49,0x41},{0x7F,0x09,0x09,0x09,0x01},
    {0x3E,0x41,0x49,0x49,0x7A},{0x7F,0x08,0x08,0x08,0x7F},{0x00,0x41,0x7F,0x41,0x00},{0x20,0x40,0x41,0x3F,0x01},
    {0x7F,0x08,0x14,0x22,0x41},{0x7F,0x40,0x40,0x40,0x40},{0x7F,0x02,0x0C,0x02,0x7F},{0x7F,0x04,0x08,0x10,0x7F},
    {0x3E,0x41,0x41,0x41,0x3E},{0x7F,0x09,0x09,0x09,0x06},{0x3E,0x41,0x51,0x21,0x5E},{0x7F,0x09,0x19,0x29,0x46},
    {0x46,0x49,0x49,0x49,0x31},{0x01,0x01,0x7F,0x01,0x01},{0x3F,0x40,0x40,0x40,0x3F},{0x1F,0x20,0x40,0x20,0x1F},
    {0x3F,0x40,0x38,0x40,0x3F},{0x63,0x14,0x08,0x14,0x63},{0x07,0x08,0x70,0x08,0x07},{0x61,0x51,0x49,0x45,0x43},
    {0x00,0x00,0x00,0x00,0x00},{0x00,0x60,0x60,0x00,0x00},{0x08,0x08,0x08,0x08,0x08},{0x23,0x13,0x08,0x64,0x62},
    {0x00,0x36,0x36,0x00,0x00},{0x00,0x00,0x5F,0x00,0x00},
};

/* linha de texto centralizada; o fundo apaga o que estava antes */
static void texto(int y, const char *s, int escala, uint16_t cor, uint16_t fundo)
{
    int n = (int)strlen(s), alt = 8 * escala;
    int ini = (LARGURA - n * 6 * escala) / 2;
    retangulo(0, y, LARGURA, alt, fundo);
    for (int i = 0; i < n; i++) {
        const char *p = strchr(LETRAS, s[i]);
        const uint8_t *g = FONTE[p ? (p - LETRAS) : 36];
        int x = ini + i * 6 * escala, larg = 6 * escala;
        if (x < 0 || x + larg > LARGURA) continue;
        for (int l = 0; l < alt; l += 8) {
            for (int k = 0; k < larg * 8; k++) {
                int cx = (k % larg) / escala, cy = (l + k / larg) / escala;
                int aceso = cx < 5 && ((g[cx] >> cy) & 1);
                faixa[k] = __builtin_bswap16(aceso ? cor : fundo);
            }
            mostrar(x, y + l, larg, 8);
        }
    }
}

/* o quadro 96x96 recebido, ampliado para 144x144 */
static void imagem(void)
{
    for (int y0 = 0; y0 < 144; y0 += 16) {
        for (int y = 0; y < 16; y++)
            for (int x = 0; x < 144; x++) {
                uint8_t v = quadro[((y0 + y) * 2 / 3) * MODELO_IMG + x * 2 / 3];
                faixa[y * 144 + x] = __builtin_bswap16(RGB(v, v, v));
            }
        mostrar(14, 34 + y0, 144, 16);
    }
}

static void faixa_estado(const char *s, uint16_t cor)
{
    retangulo(0, 184, LARGURA, 32, cor);
    texto(192, s, 2, BRANCO, cor);
}

/* moldura da imagem na cor do estado */
static void moldura(uint16_t cor)
{
    retangulo(11, 31, 150, 3, cor);
    retangulo(11, 178, 150, 3, cor);
    retangulo(11, 34, 3, 144, cor);
    retangulo(158, 34, 3, 144, cor);
}

#define HIST 82                  /* leituras no grafico, 2 pontos cada */
#define GRAF_A 30
static float historico[HIST];
static int n_hist;

/* barra da probabilidade atual, com marca no limiar de 50% */
static void barra(float p, uint16_t cor)
{
    int cheio = (int)(p * 164 + 0.5f);
    retangulo(4, 247, 164, 7, RGB(40, 40, 40));
    if (cheio > 0) retangulo(4, 247, cheio > 164 ? 164 : cheio, 7, cor);
    retangulo(4 + 82, 245, 1, 11, AMARELO);
}

/* ultimas probabilidades; a linha amarela e o limiar */
static void grafico(float p)
{
    if (n_hist == HIST) { memmove(historico, historico + 1, sizeof(float) * (HIST - 1)); n_hist--; }
    historico[n_hist++] = p;
    for (int y0 = 0; y0 < GRAF_A; y0 += 10) {
        for (int y = 0; y < 10; y++)
            for (int x = 0; x < 164; x++) {
                int i = x / 2;
                uint16_t cor = RGB(25, 25, 25);
                if (i < n_hist && GRAF_A - (y0 + y) <= 1 + (int)(historico[i] * (GRAF_A - 1)))
                    cor = historico[i] >= LIMIAR ? VERMELHO : VERDE;
                if (y0 + y == GRAF_A / 2) cor = AMARELO;
                faixa[y * 164 + x] = __builtin_bswap16(cor);
            }
        mostrar(4, 258 + y0, 164, 10);
    }
}

/* tela de apresentacao, antes do primeiro quadro (e depois de um reset) */
static void apresentar(void)
{
    n_hist = 0;
    retangulo(0, 31, LARGURA, 278, PRETO);
    moldura(CINZA);
    texto(70, "MODELO CNN", 2, BRANCO, PRETO);
    texto(94, "3585 PARAM", 2, BRANCO, PRETO);
    texto(118, "ENTRADA 96X96", 2, BRANCO, PRETO);
    texto(142, "TUDO NA PLACA", 2, VERDE, PRETO);
    moldura(CINZA);
    faixa_estado("AGUARDANDO", CINZA);
}

/* ---- modo demonstracao (comando 'D'): so animacoes; o calculo e a resposta nao mudam ---- */
#define CIANO    RGB(0, 220, 255)
#define ROXO     RGB(150, 60, 255)
#define LARANJA  RGB(255, 120, 0)
#define AZUL     RGB(0, 70, 200)
#define VERDE_V  RGB(0, 255, 120)
static const uint16_t ARCO[] = { VERMELHO, LARANJA, AMARELO, VERDE_V, CIANO, AZUL, ROXO };

static void pausa(int ms) { vTaskDelay(pdMS_TO_TICKS(ms)); }

static void carregando(const char *titulo, uint16_t cor)
{
    retangulo(0, 31, LARGURA, 278, PRETO);
    texto(100, titulo, 2, cor, PRETO);
    retangulo(12, 148, 148, 22, BRANCO);
    retangulo(14, 150, 144, 18, PRETO);
    char pct[8];
    for (int i = 1; i <= 24; i++) {
        retangulo(14 + (i - 1) * 6, 150, 5, 18, ARCO[(i - 1) * 7 / 24]);
        snprintf(pct, sizeof pct, "%d%%", i * 100 / 24);
        texto(186, pct, 3, BRANCO, PRETO);
        pausa(20);
    }
}

/* desenho ilustrativo das camadas (entrada, 8, 16, 16, saida) com um pulso passando */
static void rede(void)
{
    static const int xs[5] = { 14, 50, 86, 122, 156 }, nos[5] = { 4, 6, 8, 8, 1 };
    retangulo(0, 31, LARGURA, 278, PRETO);
    texto(46, "REDE NEURAL", 2, CIANO, PRETO);
    texto(68, "3585 PARAMETROS", 1, BRANCO, PRETO);
    for (int volta = 0; volta < 2; volta++)
        for (int aceso = 0; aceso < 5; aceso++) {
            for (int c = 0; c < 5; c++)
                for (int i = 0; i < nos[c]; i++) {
                    int y = 164 - nos[c] * 10 + i * 20;
                    retangulo(xs[c] - 6, y, 12, 12, c == aceso ? BRANCO : ARCO[(c + volta * 2) % 7]);
                }
            pausa(90);
        }
    texto(262, "TREINADO NO PC", 2, AMARELO, PRETO);
    texto(286, "RODANDO NA PLACA", 1, VERDE_V, PRETO);
    pausa(1500);
}

static void abertura(void)
{
    carregando("CARREGANDO", CIANO);
    rede();
    carregando("CHECANDO", AMARELO);
    for (int i = 0; i < 6; i++) {
        uint16_t c = i % 2 ? PRETO : VERDE;
        retangulo(0, 31, LARGURA, 278, c);
        texto(150, "PRONTO!", 3, i % 2 ? VERDE_V : BRANCO, c);
        pausa(130);
    }
    retangulo(0, 31, LARGURA, 278, PRETO);
}

/* linha de varredura sobre a imagem recem-chegada */
static void varredura(void)
{
    imagem();
    for (int y = 34; y <= 170; y += 17) {
        retangulo(14, y, 144, 3, CIANO);
        retangulo(14, y + 3, 144, 2, BRANCO);
        pausa(15);
    }
    imagem();
}

static void alerta(int detectado)
{
    for (int i = 0; i < 6; i++) {
        uint16_t c = detectado ? (i % 2 ? AMARELO : VERMELHO) : (i % 2 ? CIANO : VERDE);
        moldura(c);
        retangulo(0, 184, LARGURA, 32, c);
        texto(192, detectado ? "DETECTADO!" : "AREA LIVRE", 2, i % 2 ? PRETO : BRANCO, c);
        pausa(110);
    }
}

static void tela_iniciar(void)
{
    gpio_config_t saidas = { .pin_bit_mask = (1ULL << PINO_DC) | (1ULL << PINO_RST) | (1ULL << PINO_LUZ),
                             .mode = GPIO_MODE_OUTPUT };
    gpio_config(&saidas);
    spi_bus_config_t barra = { .mosi_io_num = PINO_MOSI, .miso_io_num = -1, .sclk_io_num = PINO_SCLK,
                               .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = sizeof faixa };
    spi_bus_initialize(SPI2_HOST, &barra, SPI_DMA_CH_AUTO);
    spi_device_interface_config_t disp = { .clock_speed_hz = 40 * 1000 * 1000, .mode = 0,
                                           .spics_io_num = PINO_CS, .queue_size = 1 };
    spi_bus_add_device(SPI2_HOST, &disp, &spi);

    gpio_set_level(PINO_RST, 0); vTaskDelay(pdMS_TO_TICKS(20));
    gpio_set_level(PINO_RST, 1); vTaskDelay(pdMS_TO_TICKS(120));
    comando(0x11, NULL, 0); vTaskDelay(pdMS_TO_TICKS(120));     /* acorda */
    comando(0x3A, (const uint8_t[]){0x55}, 1);                  /* 16 bits por ponto */
    comando(0x36, (const uint8_t[]){0x00}, 1);
    comando(0x21, NULL, 0);                                     /* painel IPS: inverte cores */
    comando(0x13, NULL, 0);
    comando(0x29, NULL, 0);

    retangulo(0, 0, LARGURA, ALTURA, PRETO);
    texto(4, "PESSOA TINYML", 2, AMARELO, PRETO);
    texto(22, "IA LOCAL SEM INTERNET", 1, BRANCO, PRETO);
    apresentar();
    texto(310, RODAPE, 1, CINZA, PRETO);
    gpio_set_level(PINO_LUZ, 1);
}

static int ler(uint8_t *dst, int n)
{
    return usb_serial_jtag_read_bytes(dst, n, pdMS_TO_TICKS(500));
}

static void enviar(const char *s)
{
    usb_serial_jtag_write_bytes(s, strlen(s), pdMS_TO_TICKS(500));
}

static int esperar_comando(void)
{
    uint8_t c, anterior = 0;
    for (;;) {
        if (ler(&c, 1) != 1) { anterior = 0; continue; }
        if (anterior == 0xAA && c == 0x55) return ler(&c, 1) == 1 ? c : -1;
        anterior = c;
    }
}

void app_main(void)
{
    usb_serial_jtag_driver_config_t usb = { .rx_buffer_size = 16384, .tx_buffer_size = 512 };
    usb_serial_jtag_driver_install(&usb);
    tela_iniciar();

    static char txt[160];
    int seguidas = 0, em_evento = 0;
    uint32_t n = 0, eventos = 0;
    int mostrado = -1;          /* estado desenhado na faixa; -1 = tela de apresentacao */
    int demo = 0;

    for (;;) {
        int cmd = esperar_comando();

        if (cmd == 'I') {
            snprintf(txt, sizeof txt, "{\"id\":\"pessoa_cnn\",\"placa\":\"esp32-c6-lcd\","
                     "\"proto\":1,\"img\":%d,\"clk_hz\":160000000" VARIANTE "}\n", MODELO_IMG);
            enviar(txt);
            continue;
        }
        if (cmd == 'D') {          /* abertura animada e liga o modo demonstracao */
            abertura();
            demo = 1; seguidas = 0; em_evento = 0; n = 0; eventos = 0; n_hist = 0; mostrado = -1;
            enviar("{\"ok\":\"demo\"}\n");
            continue;
        }
        if (cmd == 'T') {          /* nome da cena: 20 bytes, so na demonstracao */
            char nome[21] = { 0 };
            int k = 0;
            while (k < 20) { int r = ler((uint8_t *)nome + k, 20 - k); if (r <= 0) break; k += r; }
            retangulo(0, 20, LARGURA, 11, ROXO);
            texto(22, nome, 1, BRANCO, ROXO);
            enviar("{\"ok\":\"cena\"}\n");
            continue;
        }
        if (cmd == 'R') {
            demo = 0;
            retangulo(0, 20, LARGURA, 11, PRETO);
            texto(22, "IA LOCAL SEM INTERNET", 1, BRANCO, PRETO);
            seguidas = 0; em_evento = 0; n = 0; eventos = 0;
            enviar("{\"ok\":\"reset\"}\n");
            apresentar();
            mostrado = -1;
            continue;
        }
        if (cmd != 'F') continue;

        int i = 0;
        while (i < PIX) {
            int k = ler(quadro + i, PIX - i);
            if (k <= 0) break;
            i += k;
        }
        if (i < PIX) {
            snprintf(txt, sizeof txt, "{\"erro\":\"frame incompleto\",\"recebidos\":%d}\n", i);
            enviar(txt);
            continue;
        }
        uint32_t soma = 0;
        for (i = 0; i < PIX; i++) soma += quadro[i];

        if (demo) {                /* antes do cronometro: nao entra em lat_us */
            if (mostrado < 0) moldura(CIANO);
            varredura();
            faixa_estado("CHECANDO...", AZUL);
        }

        int64_t t0 = esp_timer_get_time();
        float p = modelo_prob_u8(quadro);
        long lat_us = (long)(esp_timer_get_time() - t0);

        seguidas = (p >= LIMIAR) ? seguidas + 1 : 0;
        if (!em_evento && seguidas >= CONFIRMA) { em_evento = 1; eventos++; }
        else if (em_evento && seguidas == 0)    em_evento = 0;

        n++;
        snprintf(txt, sizeof txt, "{\"n\":%lu,\"p\":%.6f,\"lat_us\":%ld,\"evento\":%d,\"soma\":%lu}\n",
                 (unsigned long)n, (double)p, lat_us, em_evento, (unsigned long)soma);
        enviar(txt);

        /* a tela e desenhada depois da resposta, fora do tempo medido */
        if (mostrado < 0) retangulo(0, 34, LARGURA, 144, PRETO);
        imagem();
        if (demo && mostrado != em_evento && (em_evento || mostrado == 1)) alerta(em_evento);
        if (demo || mostrado != em_evento) {
            mostrado = em_evento;
            moldura(em_evento ? VERMELHO : VERDE);
            faixa_estado(em_evento ? "PESSOA" : "SEM PESSOA", em_evento ? VERMELHO : VERDE);
        }
        snprintf(txt, sizeof txt, "P %.1f%%", (double)p * 100.0);
        texto(220, txt, 3, BRANCO, PRETO);
        barra(p, p >= LIMIAR ? VERMELHO : VERDE);
        grafico(p);
        snprintf(txt, sizeof txt, "%ld MS  QUADRO %lu", lat_us / 1000, (unsigned long)n);
        texto(290, txt, 1, BRANCO, PRETO);
        snprintf(txt, sizeof txt, "PESSOAS DETECTADAS: %lu", (unsigned long)eventos);
        texto(300, txt, 1, AMARELO, PRETO);
    }
}
