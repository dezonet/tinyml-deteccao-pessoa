/* Mesma rede de modelo.c para placas com pouca RAM (cerca de 72 KB de ativacoes).
 * A entrada fica em uint8 (byte/255 calculado na leitura) e conv2 e conv3 gravam por cima
 * da propria entrada: com stride 2 e o mesmo numero de floats ou menos por linha na saida,
 * a escrita nunca alcanca um valor que ainda sera lido. A ordem das somas e a de modelo.c.
 */
#include <math.h>
#include "modelo.h"
#include "pesos_modelo.h"

static float act[48 * 48 * 8];

/* kernel 3x3, stride 2, padding 'same'; entrada em x (float) ou q (uint8) */
static void conv(const float *x, const uint8_t *q, int H, int C, int F,
                 const float *w, const float *b, float *y)
{
    int o = (H + 1) / 2;
    int pad = (o - 1) * 2 + 3 - H;
    int p = pad > 0 ? pad / 2 : 0;

    for (int oy = 0; oy < o; oy++) {
        for (int ox = 0; ox < o; ox++) {
            float t[16];                 /* o pixel so e gravado depois de calculado */
            for (int f = 0; f < F; f++) {
                float acc = b[f];
                for (int ky = 0; ky < 3; ky++) {
                    int iy = oy * 2 + ky - p;
                    if (iy < 0 || iy >= H) continue;
                    for (int kx = 0; kx < 3; kx++) {
                        int ix = ox * 2 + kx - p;
                        if (ix < 0 || ix >= H) continue;
                        const float *wp = &w[((ky * 3 + kx) * C) * F + f];
                        for (int ci = 0; ci < C; ci++) {
                            float v = q ? q[iy * H + ix] / 255.0f : x[(iy * H + ix) * C + ci];
                            acc += v * wp[ci * F];
                        }
                    }
                }
                t[f] = acc > 0.0f ? acc : 0.0f;
            }
            for (int f = 0; f < F; f++) y[(oy * o + ox) * F + f] = t[f];
        }
    }
}

float modelo_prob_u8(const uint8_t *quadro)
{
    conv(0,   quadro, 96, 1,  8, CONV1_W, CONV1_B, act);   /* 48x48x8  */
    conv(act, 0,      48, 8,  16, CONV2_W, CONV2_B, act);  /* 24x24x16 */
    conv(act, 0,      24, 16, 16, CONV3_W, CONV3_B, act);  /* 12x12x16 */

    float v[16] = {0};
    for (int i = 0; i < 144; i++)
        for (int c = 0; c < 16; c++) v[c] += act[i * 16 + c];
    float z = DENSE_B[0];
    for (int c = 0; c < 16; c++) z += (v[c] / 144.0f) * DENSE_W[c];
    return 1.0f / (1.0f + expf(-z));
}
