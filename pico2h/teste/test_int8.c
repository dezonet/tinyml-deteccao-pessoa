/* host: le N quadros uint8 96x96 e imprime a saida do modelo INT8 */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include "modelo.h"

int main(int argc, char **argv)
{
    static uint8_t q[96 * 96];
    FILE *f = fopen(argv[1], "rb");
    if (argc < 2 || !f) return 1;
    while (fread(q, 1, sizeof q, f) == sizeof q) printf("%.8f\n", modelo_prob_u8(q));
    fclose(f);
    return 0;
}
