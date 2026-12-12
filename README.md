# TinyML: detecção de pessoa em microcontroladores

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

## Treinamento
Feito no PC (TensorFlow/Keras, `modelo/treinar.py`), com 4.000 imagens **sintéticas** e 800 de validação.
As placas só executam o modelo pronto, todas com os mesmos pesos.

## Quer testar na sua placa?

1. `git clone` deste repositório.
2. Plugue a placa na USB (use um cabo de **dados**).
3. Abra a pasta em um agente de código e peça:
   > Siga o AGENTS.md: identifique minha placa, gere o firmware, teste, abra o simulador e empacote os dados.
4. Envie os dados por Pull Request em `contribuicoes/` (ou mande o `.zip` ao grupo).

O agente deve pedir seu OK antes de gravar a placa e antes de enviar qualquer coisa.

### Qual agente usar

| Agente | Instalar | Abrir | Custo |
|---|---|---|---|
| [opencode](https://opencode.ai/docs/) | `npm install -g @opencode/cli` | `opencode` | Tem modelos grátis no OpenCode Zen (conta necessária; oferta pode mudar) |
| [Codex](https://github.com/openai/codex) | `npm install -g @openai/codex` | `codex` | O [plano grátis](https://developers.openai.com/codex/pricing) inclui Codex com limites baixos; se a CLI recusar a conta grátis, use o app de desktop |
| [Claude Code](https://claude.com/claude-code) | ver o site | `claude` | Plano pago |

Os três leem o `AGENTS.md` (o Claude Code, pelo `CLAUDE.md`). No Codex, autorize o acesso à porta
serial e a instalação de pacotes quando ele pedir. Outros agentes que leem `AGENTS.md` podem seguir o
mesmo guia. Para publicar os dados: rode `empacotar_dados.py`, abra um Pull Request com a pasta criada em
`contribuicoes/` e, se baixou o registro pelo simulador online, coloque o `.jsonl` em `logs/` antes. O guia foi escrito para os três, mas até agora
só o Claude Code foi usado de fato.

Depois de gravar a placa, um comando roda todos os testes e análises e prepara os dados:
`python testar_tudo.py --apelido ana --chip ESP32-C6 --flash 211 --ram 98` (use os valores da sua placa).
Os resultados ficam em `contribuicoes/`, com `relatorio.md`, e aparecem no simulador online.

Sem agente: Pico 2 / 2 H usa `pico2h/pessoa_pico2h.uf2` (segure BOOTSEL, plugue, copie o arquivo).
Depois:

```powershell
pip install -r requirements.txt
```

```powershell
python pico2h/teste/teste_placa.py
```

```powershell
python servidor.py
```

Abra `http://localhost:8000/simulador/` no **Chrome ou Edge** (precisa de Web Serial).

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
| ESP32-C6-LCD-1.47 | **Testada**: 40/40, diferença máx. 5e-7, 1,03 s por quadro. A conferência visual da tela ainda está pendente |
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
- Osvaldo Janeri Filho ([@ojaneri](https://github.com/ojaneri))
- Norton Tessaroli Dezonet ([@dezonet](https://github.com/dezonet))
- Vinicius Antunes ([@Viniantus](https://github.com/Viniantus))

## Licença
Código sob licença MIT (ver `LICENSE`). A base PIROPO e as ferramentas de terceiros têm licenças próprias.
