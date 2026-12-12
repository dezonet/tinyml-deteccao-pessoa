# Análise da placa esp32-c6-lcd (ESP32-C6)

Resultado: **PASSOU**. Flash 211 KB, RAM 98 KB.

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
| corredor_vazio.webm | 90 | 90 | 1.0e-06 | 1037.1 ms | - | 0.0% | nunca / nunca |
| pessoa_atravessa.webm | 90 | 90 | 1.0e-06 | 1039.6 ms | 98.8% | 11.1% | 0.53 s / 0.53 s |
| pessoa_para.webm | 90 | 90 | 1.0e-06 | 1037.9 ms | 98.8% | 0.0% | 0.47 s / 0.47 s |
| pessoa_entra_e_sai.webm | 90 | 90 | 1.0e-06 | 1038.5 ms | 100.0% | 0.0% | 0.13 s / 0.13 s |
| **Total** | 360 | 360 | 1.0e-06 | 1037.8 ms | 99.1% | 0.7% | - |

Só a inferência permite 1.0 quadros por segundo nesta placa; com a transferência pela serial foram 0.9.

## Robustez do modelo (calculada no PC)

Fração dos quadros que mantêm a classe depois da alteração:

- escuro (50% do brilho): 58.6%
- claro (+60 niveis): 41.4%
- ruido sigma 10: 58.6%
- ruido sigma 25: 58.6%
- espelhado: 98.3%

Os vídeos são sintéticos, como o treino: os acertos acima não valem para câmera real.
