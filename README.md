# TinyML: detecção de pessoa em microcontroladores

Trabalho de Sistemas Embarcados: um classificador pequeno (96×96, cinza) que roda **local** na placa,
um simulador no navegador e a comparação quadro a quadro entre os dois.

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
serial e a instalação de pacotes quando ele pedir. O guia foi escrito para os três, mas até agora
só o Claude Code foi usado de fato.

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
- `pico2h/` — inferência em C e firmware do Pico 2; `teste/` compara placa × PC.
- `docs/PROTOCOLO.md` — protocolo serial para portar a outras placas.
- `modelo/` — treino, quantização INT8 e pesos.
- `videos/` — vídeos de exemplo **sintéticos**.
- `contribuicoes/` — dados enviados pelos alunos.

## Situação

| Item | Situação |
|---|---|
| Inferência JS (simulador) × Keras | 40/40, diferença máx. 1,1e-4 |
| Inferência C (PC) × Keras | 40/40, diferença máx. 1,1e-4 |
| Pico 2 H | **Testado**: 40/40, diferença máx. 5e-7, 65 ms por quadro |
| Nucleo-L476RG | **Testada**: 40/40, diferença máx. 5e-7, 369 ms por quadro, 82 KB de RAM, 32 KB de flash |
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
