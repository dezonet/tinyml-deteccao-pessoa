# TinyML: detecção de pessoa em microcontroladores

**Disciplina Sistemas Embarcados - PPGEE - Prof. Max - UTFPR 2026.2**  
Autores: Osvaldo Janeri Filho, Norton Tessaroli Dezonet e Vinicius Antunes

Trabalho de Sistemas Embarcados: um classificador pequeno (96×96, cinza) que roda **local** na placa,
um simulador no navegador e a comparação quadro a quadro entre os dois.

**Simulador online:** https://ojaneri.github.io/tinyml-deteccao-pessoa/ — escolha um vídeo, escolha uma
placa em "Dados das placas" para ver os resultados gravados nela, ou conecte a sua pela USB (Chrome ou Edge).

## Resultados em placas reais

| Placa | Chip | Mesma classe que o PC | Maior diferença | Cálculo por quadro | RAM | Flash |
|---|---|---|---|---|---|---|
| Pico 2 H | RP2350, 150 MHz | 40 de 40 | 5e-7 | 65 ms | 200 KB | 45 KB |
| Nucleo-L476RG | STM32L476RG, 80 MHz | 40 de 40 | 5e-7 | 369 ms | 82 KB | 32 KB |
| ESP32-C6-LCD-1.47 | ESP32-C6, 160 MHz, sem FPU | 40 de 40 | 5e-7 | 1.038 ms | 98 KB | 211 KB |
| ESP32-C3 SuperMini (FLOAT) | ESP32-C3, 160 MHz | 40 de 40 | 5e-7 | 1.876 ms | 142 KB | 190 KB |

Isso mostra que a placa calcula o mesmo que o PC. Não mostra que o modelo acerta em cenas reais.

As três também passaram nos 7 testes de protocolo e deram a mesma classe que o PC nos 360 quadros dos
vídeos de exemplo (`contribuicoes/*/relatorio.md`).

## Quantização INT8

**O que é.** Um modelo float guarda cada peso e cada ativação como número de 32 bits com vírgula. Na
quantização INT8, esses valores viram inteiros de 8 bits (de -128 a 127). Cada valor real `x` é
representado por `escala × (q − ponto_zero)`. Os pesos ocupam um quarto da memória, e as contas viram
inteiros, que as placas sem unidade de ponto flutuante executam bem mais rápido. O custo é o
arredondamento, que pode mudar um pouco a probabilidade de saída.

**Como foi feita.** Quantização pós-treino inteira pelo TensorFlow Lite (`modelo/treinar.py`): pesos
int8 por canal, ativações int8 por tensor, bias int32, entrada e saída int8. A calibração usou uma parte
dos dados de treino. Nas placas, a conta é refeita em C puro (`pico2h/modelo_int8.c`, sem TFLite Micro).
Em 1.002 quadros de teste, a saída coincide byte a byte com o interpretador TFLite de referência, desde
que a multiplicação por escala use o mesmo arredondamento do TFLite. Sem esse arredondamento, 40 quadros
diferem em até 7/256.

**O que mudou em cada placa** (medido na bateria completa, mesmo modelo, mesmos 360 quadros):

| Placa | Float: cálculo / RAM / flash | INT8: cálculo / RAM / flash | Melhoria |
|---|---|---|---|
| Pico 2 H (RP2350, com FPU) | 65 ms / 200 KB / 45 KB | 48 ms / 39 KB / 39 KB | cerca de 1,4× mais rápido, RAM 5× menor |
| Nucleo-L476RG (Cortex-M4F, com FPU) | 369 ms / 82 KB / 32 KB | 224 ms / 37 KB / 21 KB | cerca de 1,6× mais rápido, RAM 2× menor |
| ESP32-C6-LCD (RISC-V, **sem FPU**) | 1.038 ms / 98 KB / 211 KB | 95 ms / 53 KB / 201 KB | cerca de 11× mais rápido, RAM quase 2× menor |
| ESP32-C3 SuperMini (ESP32-C3, 160 MHz) | 1.876 ms / 142 KB / 190 KB | 159 ms / 97 KB / 179 KB | cerca de 11,8× mais rápido, RAM 1,5× menor |

A flash da ESP32 quase não cai porque a maior parte é o sistema e o código da tela, e não o modelo, que
tem só 3.585 parâmetros.

**E a qualidade?** Quase não muda. Nos 360 quadros dos vídeos, o INT8 dá a mesma classe que o float em
todos. A probabilidade difere, em média, 0,003 (no máximo 0,031). Nos vídeos sintéticos, os dois acertam
99,2%. A fragilidade do modelo continua: com o quadro escuro ou muito claro, o resultado cai para cerca de
41% a 59% de quadros mantidos, nos dois. A quantização acelera e economiza memória; não melhora o acerto.

Os números do INT8 ficam em `contribuicoes/*-int8/` (com `variante: int8` em `info.json`). O painel do
simulador mostra float e INT8 lado a lado. Para gerar o INT8 de novo: `python modelo/treinar.py` e
`python pico2h/gerar_int8_h.py`.

**Artigo (IEEE, em inglês):** [Tiny Person Detection on Three MCUs](https://ojaneri.github.io/tinyml-deteccao-pessoa/paper/artigo/artigo.pdf) (fonte em `paper/artigo/artigo.tex`).

## Treinamento
Feito no PC (TensorFlow/Keras, `modelo/treinar.py`), com 4.000 imagens **sintéticas** e 800 de validação.
As placas só executam o modelo pronto, todas com os mesmos pesos.

## Quer testar na sua placa e contribuir?

Precisa de: uma placa com USB ou serial, um cabo de **dados**, Python 3.10+, `git` e uma conta no GitHub.

1. Faça um **fork** deste repositório (botão *Fork*) e clone o seu fork.
2. `pip install -r requirements.txt`
3. Plugue a placa e rode `python detectar.py`.
4. Grave o firmware (tabela abaixo). Gravar **substitui** o programa que está na placa.
5. Rode **todos** os testes, com a flash e a RAM medidas pelo seu compilador:
   `python testar_tudo.py --apelido ana --chip ESP32-C6 --flash 211 --ram 98`
6. Leia `contribuicoes/<apelido>-<placa>/relatorio.md`.
7. Envie por Pull Request: a pasta de `contribuicoes/` e, se a placa for nova, `firmware/<placa>/`.

| Placa | Firmware |
|---|---|
| Pico 2 / 2 H | segure BOOTSEL, plugue e copie `pico2h/pessoa_pico2h.uf2` |
| Nucleo-L476RG | copie `firmware/nucleo-l476rg/pessoa_l476.bin` para a unidade `NOD_L476RG` |
| ESP32-C6-LCD-1.47 | `python firmware/esp32-c6-lcd/compilar.py COM8` |
| ESP32-C3 SuperMini | ESP-IDF 5.5.6: `idf.py -C firmware/esp32-c3-supermini build flash -p COM6` |
| Outra | porte o firmware (abaixo) |

**Placa nova:** crie `firmware/<placa>/`, reaproveite sem mudar `pico2h/modelo.c`, `modelo.h` e
`pesos_modelo.h` (ou `modelo_baixa_ram.c`, com cerca de 82 KB de RAM) e implemente só a serial,
conforme [docs/PROTOCOLO.md](docs/PROTOCOLO.md). Use `firmware/nucleo-l476rg/main.c` como exemplo.
Critério de aprovação: 40 de 40 na mesma classe e diferença máxima de 0,001 em relação ao PC.

**Com um agente de código**, ele faz os passos 2 a 7 com você. Abra a pasta e peça:
> Siga o AGENTS.md até o fim: identifique minha placa, grave o firmware, rode todos os testes e prepare o Pull Request.

Ele deve pedir seu OK antes de gravar a placa e antes de enviar qualquer coisa.
Até agora os scripts só foram usados no Windows e por nós; se algo falhar, abra uma *issue*.

**Simulador no seu PC** (ver a placa ao vivo): `python servidor.py` e abra
`http://localhost:8000/simulador/` no **Chrome ou Edge**.


## Pronto para copiar e colar na sua LLM

Cole o bloco abaixo (entre as linhas) em Claude Code, Codex, opencode ou qualquer agente que leia
arquivos. O agente segue o `AGENTS.md` do repositório e pede seu OK antes de gravar a placa.

```
Repositório: https://github.com/ojaneri/tinyml-deteccao-pessoa

Siga o AGENTS.md deste repositório até o fim:
1. Identifique minha placa (Pico 2/2 H, Nucleo-L476RG, ESP32-C6-LCD ou outra) pela porta USB/serial.
2. Grave o firmware correspondente (tabela em README.md). Pergunte antes de gravar.
3. Rode todos os testes: python testar_tudo.py --apelido SEU_APELIDO --chip CHIP --flash X --ram Y
   (use os valores de flash e RAM medidos pelo seu compilador).
4. Gere e leia contribuicoes/<apelido>-<placa>/relatorio.md.
5. Prepare o envio: pasta contribuicoes/<apelido>-<placa>/ + firmware/<placa>/ se for placa nova.
6. Peça meu OK antes de abrir o Pull Request ou enviar qualquer coisa.

Regras: não coloque nome completo, matrícula, e-mail, imagens ou vídeos de pessoas. Fotos da placa
são opcionais (midia/<placa>.jpg), sem GPS nos metadados. Só abra o PR depois do meu OK.
```

**O que enviar (checklist):**
- [ ] Pasta `contribuicoes/<apelido>-<placa>/` com `info.json`, `sessao_*.jsonl`, `analise.json`, `relatorio.md`
- [ ] Foto da placa (`midia/<placa>.jpg`), opcional, sem GPS nos metadados
- [ ] Vídeo da placa funcionando (opcional, mas recomendado)
- [ ] Se placa nova: `firmware/<placa>/` com fontes e binário (sem pasta de build)

**Para placa nova (portar):** crie `firmware/<placa>/`, reaproveite `pico2h/modelo.c`, `modelo.h` e
`pesos_modelo.h` sem mudar, implemente só a serial conforme `docs/PROTOCOLO.md`. Critério de
aprovação: 40 de 40 na mesma classe e diferença máxima de 0,001 em relação ao PC.

## Pastas
- `simulador/` — vídeo de exemplo ou enviado, registro sincronizado, comparação com a placa.
- `firmware/nucleo-l476rg/` — firmware para STM32 (testado).
- `firmware/esp32-c6-lcd/` — firmware para ESP32-C6 com tela (testado; `python compilar.py COM8`).
- `pico2h/` — inferência em C e firmware do Pico 2; `teste/` compara placa × PC.
- `docs/PROTOCOLO.md` — protocolo serial para portar a outras placas.
- `modelo/` — treino, quantização INT8 e pesos.
- `videos/` — vídeos de exemplo **sintéticos**.
- `contribuicoes/` — dados enviados pelos alunos (aparecem no simulador online após o merge).

## Situação

| Item | Situação |
|---|---|
| Inferência JS (simulador) × Keras | 40/40, diferença máx. 1,1e-4 |
| Inferência C (PC) × Keras | 40/40, diferença máx. 1,1e-4 |
| Pico 2 H | **Testado**: 40/40, diferença máx. 5e-7, 65 ms por quadro |
| Nucleo-L476RG | **Testada**: 40/40, diferença máx. 5e-7, 369 ms por quadro, 82 KB de RAM, 32 KB de flash |
| ESP32-C6-LCD-1.47 | **Testada**: 40/40, diferença máx. 5e-7, 1,03 s por quadro. Tela conferida em vídeo |
| ESP32-C3 SuperMini (FLOAT) | **Testada**: 40/40, diferença máx. 5e-7, 1,876 s por quadro, 142 KB de RAM, 190 KB de flash |
| Outras placas | Ainda não portado: o `AGENTS.md` orienta como fazer |
| Modelo INT8 nas 4 placas | **Testado**: 40/40 com o PC, 360/360 quadros iguais ao float. Pico 2: 48 ms; Nucleo: 224 ms; ESP32-C6: 95 ms; ESP32-C3: 159 ms (ver Quantização INT8) |
| Modelo INT8 em validação | 97,6% em validação **sintética** |
| Cenas reais | **Falha**: na base PIROPO, 99% de falso alarme nas cenas vazias |

## Dados reais
Vídeos reais não vão neste repositório. Você pode enviar os seus no simulador (eles não saem do
navegador nem do seu PC). A base [PIROPO](https://sites.google.com/site/piropodatabase/) é de uso
só para pesquisa: baixe na origem, não redistribua e cite del-Blanco et al. (2021).
`modelo/treinar_real.py PASTA` e `modelo/experimentos/` mostram os testes feitos com ela
(usar a diferença para uma foto da cena vazia reduziu bastante o falso alarme; ainda não adotado).

## Treinar e testar no PC (opcional, precisa de TensorFlow)

```powershell
python modelo/treinar.py
```

```powershell
node simulador/teste_paridade.js
```

```powershell
cd pico2h
python teste/teste_pico2h.py
```

## Créditos
Disciplina Sistemas Embarcados - PPGEE - Prof. Max - UTFPR 2026.2

- Osvaldo Janeri Filho ([@ojaneri](https://github.com/ojaneri))
- Norton Tessaroli Dezonet ([@dezonet](https://github.com/dezonet))
- Vinicius Antunes ([@Viniantus](https://github.com/Viniantus))

## Licença
Código sob licença MIT (ver `LICENSE`). A base PIROPO e as ferramentas de terceiros têm licenças próprias.
