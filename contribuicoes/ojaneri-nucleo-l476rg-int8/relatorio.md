# Análise da placa nucleo-l476rg (STM32L476RG), modelo int8

Resultado: **PASSOU**. Flash 21 KB, RAM 37 KB.

## Protocolo e casos extremos

- ok: quadro incompleto e avisado
- ok: volta a responder depois do erro
- ok: ignora lixo antes do cabecalho
- ok: imagem preta: igual ao PC
- ok: imagem branca: igual ao PC
- ok: ruido puro: igual ao PC
- ok: evento liga no 3o quadro e desliga no 1o sem pessoa

## Vídeos (todos os quadros, 15 por segundo)

| Vídeo | Quadros | Mesma classe que o PC | Maior diferença | Inferência (mediana) | Pessoa detectada | Alarme falso | 1º evento placa / PC |
|---|---|---|---|---|---|---|---|
| corredor_vazio.webm | 90 | 90 | 0.0e+00 | 223.1 ms | - | 0.0% | nunca / nunca |
| pessoa_atravessa.webm | 90 | 90 | 0.0e+00 | 223.1 ms | 98.8% | 11.1% | 0.53 s / 0.53 s |
| pessoa_para.webm | 90 | 90 | 0.0e+00 | 223.1 ms | 98.8% | 0.0% | 0.47 s / 0.47 s |
| pessoa_entra_e_sai.webm | 90 | 90 | 0.0e+00 | 223.1 ms | 100.0% | 0.0% | 0.13 s / 0.13 s |
| **Total** | 360 | 360 | 0.0e+00 | 223.1 ms | 99.1% | 0.7% | - |

Só a inferência permite 4.5 quadros por segundo nesta placa; com a transferência pela serial foram 0.9.

## Robustez do modelo (calculada no PC)

Fração dos quadros que mantêm a classe depois da alteração:

- escuro (50% do brilho): 58.6%
- claro (+60 niveis): 41.4%
- ruido sigma 10: 58.6%
- ruido sigma 25: 58.6%
- espelhado: 98.3%

## INT8 comparado com float (no PC, mesmos quadros)

- mesma classe: 360 de 360
- diferença de probabilidade: média 0.003, máxima 0.031
- acerto nos vídeos sintéticos: float 99.2%, INT8 99.2%

Os vídeos são sintéticos, como o treino: os acertos acima não valem para câmera real.
