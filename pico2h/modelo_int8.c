/* Inferencia INT8 (mesma conta dos kernels de referencia do TensorFlow Lite), sem TFLite Micro.
 * Ativacoes: 18 KB + 9 KB em buffers alternados; o quadro uint8 e lido direto por uma tabela.
 * Devolve (q + 128) / 256, onde q e a saida int8 do modelo.
 */
#include <stdint.h>
#include "modelo.h"
#include "pesos_int8.h"

static int8_t buf_a[48 * 48 * 8];
static int8_t buf_b[24 * 24 * 16];

/* MultiplyByQuantizedMultiplier: x * mult * 2^(shift - 31), com o arredondamento do TFLite */
static int32_t escalar(int32_t x, int32_t mult, int shift)
{
#ifdef ARREDONDAMENTO_SIMPLES
    int total = 31 - shift;
    return (int32_t)(((int64_t)x * mult + ((int64_t)1 << (total - 1))) >> total);
#else
    int esq = shift > 0 ? shift : 0, dir = shift > 0 ? 0 : -shift;
    int64_t ab = (int64_t)(x * (1 << esq)) * mult;
    int64_t empurrao = ab >= 0 ? (1 << 30) : 1 - (1 << 30);
    int32_t alto = (int32_t)((ab + empurrao) / ((int64_t)1 << 31));
    int32_t mascara = (int32_t)(((int64_t)1 << dir) - 1);
    int32_t resto = alto & mascara, meio = (mascara >> 1) + (alto < 0);
    return (alto >> dir) + (resto > meio);
#endif
}

static int8_t saturar(int32_t v)
{
    return (int8_t)(v < -128 ? -128 : v > 127 ? 127 : v);
}

/* convolucao 3x3, passo 2, padding "same" (so sobra a direita e embaixo) e ReLU.
 * Se lut != 0, x e o quadro uint8 e cada valor passa pela tabela. */
static void conv(const void *x, const int8_t *lut, int H, int C, int F, const int8_t *w,
                 const int32_t *b, const int32_t *mult, const int8_t *desl, int zx, int zy, int8_t *y)
{
    const uint8_t *xu = (const uint8_t *)x;
    const int8_t *xs = (const int8_t *)x;
    int oh = H / 2;
    for (int oy = 0; oy < oh; oy++) {
        int ky_fim = H - 2 * oy < 3 ? H - 2 * oy : 3;
        for (int ox = 0; ox < oh; ox++) {
            int kx_fim = H - 2 * ox < 3 ? H - 2 * ox : 3;
            for (int f = 0; f < F; f++) {
                const int8_t *peso = w + f * 9 * C;
                int32_t acc = b[f];
                for (int ky = 0; ky < ky_fim; ky++) {
                    for (int kx = 0; kx < kx_fim; kx++) {
                        int pos = ((2 * oy + ky) * H + 2 * ox + kx) * C;
                        const int8_t *pw = peso + (ky * 3 + kx) * C;
                        if (lut) {
                            acc += (lut[xu[pos]] - zx) * pw[0];
                        } else {
                            for (int c = 0; c < C; c++) acc += (xs[pos + c] - zx) * pw[c];
                        }
                    }
                }
                int32_t v = escalar(acc, mult[f], desl[f]) + zy;
                y[(oy * oh + ox) * F + f] = saturar(v < zy ? zy : v);   /* ReLU */
            }
        }
    }
}

float modelo_prob_u8(const uint8_t *quadro)
{
    conv(quadro, LUT_ENTRADA, 96, 1, 8, W1, B1, M1, S1, ZX1, ZY1, buf_a);     /* 48x48x8 */
    conv(buf_a, 0, 48, 8, 16, W2, B2, M2, S2, ZX2, ZY2, buf_b);               /* 24x24x16 */
    conv(buf_b, 0, 24, 16, 16, W3, B3, M3, S3, ZX3, ZY3, buf_a);              /* 12x12x16 */

    int32_t acc = BD;
    for (int c = 0; c < 16; c++) {
        int32_t soma = -MEDIA_ZX * 144;
        for (int i = 0; i < 144; i++) soma += buf_a[i * 16 + c];
        int8_t media = saturar(escalar(soma, MEDIA_M, MEDIA_S) + MEDIA_ZY);
        acc += (media - ZXD) * WD[c];
    }
    int8_t logito = saturar(escalar(acc, MD, SD) + ZYD);
    return (LUT_SIGMOIDE[logito + 128] + 128) / 256.0f;
}
