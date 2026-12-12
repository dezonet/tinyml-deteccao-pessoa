# TinyML: detecção de pessoa em microcontroladores

Trabalho de Sistemas Embarcados: um classificador pequeno (96×96, cinza) que roda **local** na placa,
um simulador no navegador e a comparação quadro a quadro entre os dois.

## Quer testar na sua placa?

1. `git clone` deste repositório.
2. Plugue a placa na USB.
3. Abra a pasta no [Claude Code](https://claude.com/claude-code) e peça:
   > Siga o CLAUDE.md: identifique minha placa, gere o firmware, teste, abra o simulador e empacote os dados.
4. Envie os dados por Pull Request em `contribuicoes/` (ou mande o `.zip` ao grupo).

O Claude pede seu OK antes de gravar a placa e antes de enviar qualquer coisa.

Sem o Claude: Pico 2 / 2 H usa `pico2h/pessoa_pico2h.uf2` (segure BOOTSEL, plugue, copie o arquivo).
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
- `pico2h/` — inferência em C e firmware de referência; `teste/` compara placa × PC.
- `docs/PROTOCOLO.md` — protocolo serial para portar a outras placas.
- `modelo/` — treino, quantização INT8 e pesos.
- `videos/` — vídeos de exemplo **sintéticos**.
- `contribuicoes/` — dados enviados pelos alunos.

## Situação

| Item | Situação |
|---|---|
| Inferência JS (simulador) × Keras | 40/40, diferença máx. 1,1e-4 |
| Inferência C (PC) × Keras | 40/40, diferença máx. 1,1e-4 |
| Firmware Pico 2 | Compila; **ainda não testado em placa** |
| Outras placas | Ainda não portado: o CLAUDE.md orienta como fazer |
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

## Licença
Código sob licença MIT (ver `LICENSE`). A base PIROPO e as ferramentas de terceiros têm licenças próprias.
