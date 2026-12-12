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
| ESP32-C6-LCD-1.47 | ESP32-C6, 160 MHz, sem FPU | 40 de 40 | 5e-7 | 1.034 ms | 98 KB | 211 KB |

Isso mostra que a placa calcula o mesmo que o PC. Não mostra que o modelo acerta em cenas reais.
O modelo que roda nas placas é **float**; a versão INT8 é gerada no treino, mas ainda não roda em placa.

As três também passaram nos 7 testes de protocolo e deram a mesma classe que o PC nos 360 quadros dos
vídeos de exemplo (`contribuicoes/*/relatorio.md`).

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
| Outra | porte o firmware (abaixo) |

**Placa nova:** crie `firmware/<placa>/`, reaproveite sem mudar `pico2h/modelo.c`, `modelo.h` e
`pesos_modelo.h` (ou `modelo_baixa_ram.c`, com cerca de 82 KB de RAM) e implemente só a serial,
conforme [docs/PROTOCOLO.md](docs/PROTOCOLO.md). Use `firmware/nucleo-l476rg/main.c` como exemplo.
Critério de aprovação: 40 de 40 na mesma classe e diferença máxima de 0,001 em relação ao PC.

**Com um agente de código**, ele faz os passos 2 a 7 com você. Abra a pasta e peça:
> Siga o AGENTS.md até o fim: identifique minha placa, grave o firmware, rode todos os testes e prepare o Pull Request.

Ele deve pedir seu OK antes de gravar a placa e antes de enviar qualquer coisa.
Até agora os scripts só foram usados no Windows e por nós; se algo falhar, abra uma *issue*.

### Qual agente usar

| Agente | Instalar | Abrir | Custo |
|---|---|---|---|
| [opencode](https://opencode.ai/docs/) | `npm install -g @opencode/cli` | `opencode` | Tem modelos grátis no OpenCode Zen (conta necessária; oferta pode mudar) |
| [Codex](https://github.com/openai/codex) | `npm install -g @openai/codex` | `codex` | O [plano grátis](https://developers.openai.com/codex/pricing) inclui Codex com limites baixos; se a CLI recusar a conta grátis, use o app de desktop |
| [Claude Code](https://claude.com/claude-code) | ver o site | `claude` | Plano pago |

Os três leem o `AGENTS.md` (o Claude Code, pelo `CLAUDE.md`). No Codex, autorize o acesso à porta
serial e a instalação de pacotes quando ele pedir. O guia foi escrito para os três, mas até agora
só o Claude Code foi usado de fato.

**Simulador no seu PC** (ver a placa ao vivo): `python servidor.py` e abra
`http://localhost:8000/simulador/` no **Chrome ou Edge**.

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
| Outras placas | Ainda não portado: o `AGENTS.md` orienta como fazer |
| Modelo INT8 | 97,6% em validação **sintética** |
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
