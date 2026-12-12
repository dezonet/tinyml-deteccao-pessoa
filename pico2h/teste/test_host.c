/* Teste no PC: le casos float32 (96*96 por caso) e imprime a probabilidade de cada um. */
#include <stdio.h>
#include <stdlib.h>
#include "../modelo.h"

#define PIX (MODELO_IMG * MODELO_IMG)

int main(int argc, char **argv)
{
    if (argc < 3) { fprintf(stderr, "uso: test_host casos.bin N\n"); return 1; }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("fopen"); return 1; }
    int n = atoi(argv[2]);
    float *img = malloc(sizeof(float) * PIX);
    for (int i = 0; i < n; i++) {
        if (fread(img, sizeof(float), PIX, f) != PIX) { fprintf(stderr, "arquivo curto\n"); return 1; }
        printf("%.8f\n", modelo_prob(img));
    }
    free(img);
    fclose(f);
    return 0;
}
