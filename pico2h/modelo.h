#ifndef MODELO_H
#define MODELO_H

#define MODELO_IMG 96

/* Probabilidade de haver pessoa na imagem.
 * img: 96x96 valores em [0,1], linha a linha (cinza).
 * Retorna valor em [0,1]. Nao aloca memoria dinamicamente. */
float modelo_prob(const float *img);

#endif /* MODELO_H */
