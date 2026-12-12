/* Inferencia em C puro do classificador de presenca de pessoa.
 * Arquitetura (igual ao treino e ao simulador):
 *   conv 3x3 s2 (1->8) + ReLU -> conv 3x3 s2 (8->16) + ReLU -> conv 3x3 s2 (16->16) + ReLU
 *   -> media global -> dense(1) -> sigmoid
 * Pesos em pesos_modelo.h (gerado por gerar_pesos_h.py).
 */
#include <math.h>
#include "modelo.h"
#include "pesos_modelo.h"

#define MAX_ACT (48 * 48 * 8)   /* maior mapa de ativacao: saida da conv1 */

static float bufA[MAX_ACT];
static float bufB[MAX_ACT];

/* Convolucao com padding 'same' (como o TensorFlow), k x k, stride s.
 * Layout dos pesos: ((ky*k + kx)*C + ci)*F + f  (mesmo do Keras). */
static void conv(const float *x, int H, int W, int C,
                 float *y, int *oh_out, int *ow_out, int F,
                 const float *w, const float *b, int k, int s)
{
    int oh = (H + s - 1) / s;
    int ow = (W + s - 1) / s;
    int padT = (oh - 1) * s + k - H; if (padT < 0) padT = 0;
    int padL = (ow - 1) * s + k - W; if (padL < 0) padL = 0;
    int pt = padT / 2, pl = padL / 2;

    for (int oy = 0; oy < oh; oy++) {
        for (int ox = 0; ox < ow; ox++) {
            for (int f = 0; f < F; f++) {
                float acc = b[f];
                for (int ky = 0; ky < k; ky++) {
                    int iy = oy * s + ky - pt;
                    if (iy < 0 || iy >= H) continue;
                    for (int kx = 0; kx < k; kx++) {
                        int ix = ox * s + kx - pl;
                        if (ix < 0 || ix >= W) continue;
                        const float *xp = &x[(iy * W + ix) * C];
                        const float *wp = &w[((ky * k + kx) * C) * F + f];
                        for (int ci = 0; ci < C; ci++) {
                            acc += xp[ci] * wp[ci * F];
                        }
                    }
                }
                y[(oy * ow + ox) * F + f] = acc > 0.0f ? acc : 0.0f;   /* ReLU */
            }
        }
    }
    *oh_out = oh;
    *ow_out = ow;
}

float modelo_prob(const float *img)
{
    int H = MODELO_IMG, W = MODELO_IMG;

    conv(img,  H, W, 1,  bufA, &H, &W,  8, CONV1_W, CONV1_B, 3, 2);  /* 48x48x8  */
    conv(bufA, H, W, 8,  bufB, &H, &W, 16, CONV2_W, CONV2_B, 3, 2);  /* 24x24x16 */
    conv(bufB, H, W, 16, bufA, &H, &W, 16, CONV3_W, CONV3_B, 3, 2);  /* 12x12x16 */

    /* media global por canal + dense(1) + sigmoid */
    float v[16] = {0};
    int n = H * W;
    for (int i = 0; i < n; i++) {
        for (int c = 0; c < 16; c++) {
            v[c] += bufA[i * 16 + c];
        }
    }
    float z = DENSE_B[0];
    for (int c = 0; c < 16; c++) {
        z += (v[c] / (float)n) * DENSE_W[c];
    }
    return 1.0f / (1.0f + expf(-z));
}
