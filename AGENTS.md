# Guia para o agente (Codex, opencode, Claude Code): firmware, teste, registro e envio dos dados

O aluno tem uma placa (talvez diferente do Pico 2 H) plugada na USB. Objetivo: rodar o mesmo
classificador nela, comparar com o PC e o simulador, e guardar os dados.
Fale com o aluno em português.

## Economize contexto (planos grátis têm limites curtos)
- **Não abra** `simulador/casos_teste.json` (7 MB), `*.keras`, `*.tflite`, `pesos*.json`/`.h`.
- Só leia `simulador/index.html` se for mudar a interface.
- Use os scripts prontos (`detectar.py`, `teste_placa.py`, `empacotar_dados.py`) em vez de
  reescrever a lógica deles.
- Não assine commits nem Pull Requests com o nome do agente ou do modelo.

## 1. Identificar a placa
- Rode `python detectar.py`. Portas e VID/PID:
  (2E8A Raspberry Pi; 303A Espressif; 10C4/1A86/0403 ponte USB-UART; 2341 Arduino; 0483 ST).
  RP2040/RP2350 em modo BOOTSEL aparece como unidade `RPI-RP2`/`RP2350`, sem porta serial.
- Uma ponte USB-UART não diz qual é o chip: use `esptool.py chip_id` (ESP) ou pergunte o modelo.
- Confira SRAM e flash do chip. Não presuma: pergunte se houver dúvida.

## 2. Gerar o firmware
- Nucleo-L476RG (**testada**): `python firmware/nucleo-l476rg/compilar.py G:\` (letra da unidade
  `NOD_L476RG`). Serve de exemplo de porte para STM32 e usa `pico2h/modelo_baixa_ram.c`.
- ESP32-C6-LCD-1.47 (**testada**): `python firmware/esp32-c6-lcd/compilar.py COM8` (PlatformIO;
  a primeira compilação baixa cerca de 1 GB) ou grave `pessoa_esp32c6.bin` em 0x0 com o esptool.
  Substitui o programa da placa: antes de gravar, ofereça salvar uma cópia com `esptool read-flash`.
- Pico 2 / Pico 2 H: pronto em `pico2h/`. `pico2h/pessoa_pico2h.uf2` já compilado, ou
  `pico2h/compilar.ps1`. Para instalar as ferramentas, veja `docs/FERRAMENTAS.md`.
- Outra placa: crie `firmware/<placa>/` usando o SDK oficial dela (ESP-IDF ou Arduino para ESP,
  Pico SDK para RP2040). Reaproveite `pico2h/modelo.c`, `modelo.h` e `pesos_modelo.h` sem mudar
  e reimplemente só a E/S de `pico2h/main.c`, seguindo `docs/PROTOCOLO.md`.
  Em `placa`, use um nome curto com letras, números, `-` ou `_`.
- Memória: `modelo_baixa_ram.c` usa 72 KB de ativações + 9 KB do quadro, com o mesmo resultado
  (confira com `python pico2h/teste/teste_baixa_ram.py`). `modelo.c` usa cerca de 205 KB de SRAM (2 buffers de ativação de 72 KB,
  36 KB da imagem float, 9 KB do quadro) e 46 KB de flash. Com menos RAM, calcule a partir
  do quadro em uint8, faça a conv1 por linhas ou use o modelo INT8
  (`modelo/saida/pessoa_cnn_int8.tflite`, TFLite Micro). Diga no registro qual variante usou.
- Sem FPU (RP2040, ESP32-C3/C6) a inferência float é bem mais lenta; meça, não estime.
- UART de 115200 leva cerca de 0,8 s por quadro. Prefira a USB nativa quando houver.

## 3. Gravar
Gravar apaga o firmware que está na placa. **Peça o OK do aluno antes**, dizendo placa e porta.

## 4. Rodar TODOS os testes e análises (obrigatório, até o fim)
O trabalho só termina quando este comando acabar e o Pull Request estiver pronto. Não pare depois
do teste de 40 casos.

```
pip install -r requirements.txt
python testar_tudo.py --apelido <apelido> --chip <chip> --flash <KB> --ram <KB> [--porta COM8]
```
Flash e RAM são os **medidos** (saída do PlatformIO, `arm-none-eabi-size` ou `idf.py size`).
Feche antes o navegador ou outro programa que use a porta.

Ele faz: (1) paridade de 40 casos; (2) protocolo e casos extremos (quadro cortado, lixo na serial,
imagem preta, branca e ruído, filtro de eventos); (3) todos os 360 quadros dos 4 vídeos; (4) análise
por vídeo (concordância, latência, detecção, alarme falso, primeiro evento) e robustez do modelo;
(5) `relatorio.md`, `analise.json`, logs e `.zip` em `contribuicoes/<apelido>-<placa>/`.
Demora: minutos (cerca de 10 numa placa de 1 s por quadro). Em segundo plano, se o agente tiver
limite de tempo por comando.

Critério fixo: 40/40 na mesma classe e diferença máxima de 1e-3 em relação ao C no PC. Se algo
falhar, não afrouxe o critério: investigue (ordem dos pesos, `/255`, bytes perdidos) e rode de novo.
Com modelo INT8 a diferença será maior: registre como variante INT8, com a diferença medida.

## 5. Conferir no simulador
`iniciar_simulador.bat` (ou `python servidor.py`) e abrir `http://localhost:8000/simulador/`.
Em "Dados das placas", escolha a sua placa: os quatro vídeos devem aparecer com 90 quadros cada.
Para ver ao vivo: "Conectar placa" (Chrome ou Edge) → porta → "Iniciar análise".

## 6. Enviar os dados
- Mostre ao aluno o `relatorio.md` e o que vai ser enviado. O repositório é **público**.
- Inclua no Pull Request a pasta `contribuicoes/<apelido>-<placa>/` e, se o firmware for novo,
  `firmware/<placa>/` (só fontes e o binário, sem pasta de build).
- Sem nome completo, matrícula, e-mail, imagens ou vídeos de pessoas. Fotos da placa são opcionais
  (`midia/<placa>.jpg`), sem GPS nos metadados.
- Só abra o Pull Request (ou oriente o envio do .zip) depois do OK do aluno.

Sem acesso de escrita ao repositório (caso normal): faça um fork, crie um branch, envie para o fork e
abra o Pull Request (`gh repo fork --remote` e `gh pr create`, ou pela página do GitHub). Se o aluno
não tiver conta, entregue o `.zip` de `contribuicoes/` para o grupo.

## Regras de honestidade
- Informe só o que foi medido. Latência do navegador não é latência da placa.
- O modelo atual foi treinado com cenas sintéticas: em câmera real ele erra muito.
  Os dados úteis aqui são a paridade PC × placa, a latência e a memória por placa.
