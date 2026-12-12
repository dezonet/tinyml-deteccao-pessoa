/* Compara modelo_baixa_ram.c com modelo.c sobre os mesmos quadros uint8 (arquivo). */
#include <stdio.h>
#include "modelo.h"

int main(int argc, char **argv)
{
    static uint8_t q[MODELO_IMG * MODELO_IMG];
    static float x[MODELO_IMG * MODELO_IMG];
    FILE *f = fopen(argv[1], "rb");
    if (argc < 2 || !f) return 1;
    while (fread(q, 1, sizeof q, f) == sizeof q) {
        for (unsigned i = 0; i < sizeof q; i++) x[i] = q[i] / 255.0f;
        printf("%.9f %.9f\n", modelo_prob(x), modelo_prob_u8(q));
    }
    fclose(f);
    return 0;
}
