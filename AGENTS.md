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

## 4. Testar (antes do navegador)
`pip install -r requirements.txt` e `python pico2h/teste/teste_placa.py [PORTA]`
Critério fixo: 40/40 na mesma classe e diferença máxima de 1e-3 em relação ao C no PC.
Se falhar, não afrouxe o critério: investigue (ordem dos pesos, `/255`, bytes perdidos).
Com modelo INT8 a diferença será maior: registre como variante INT8, com a diferença medida.

## 5. Simulador e registro
`iniciar_simulador.bat` (ou `python servidor.py`) e abrir `http://localhost:8000/simulador/`
no Chrome ou Edge. "Conectar placa" → escolher a porta → "Iniciar análise".
Tudo é gravado em `logs/`. Só um programa usa a porta por vez (feche o teste Python antes).

## 6. Enviar os dados
`python empacotar_dados.py <apelido> <placa> <chip> <float|int8> <flash_kb> <ram_kb>` junta logs e
resultado em `contribuicoes/`. Flash e RAM vêm de `arm-none-eabi-size` ou `idf.py size` (medidos).
Firmware novo: inclua `firmware/<placa>/` (só fontes, sem pasta de build) no mesmo Pull Request.
- Mostre ao aluno o que vai ser enviado. O repositório é **público**.
- Sem nome completo, matrícula, e-mail, imagens ou vídeos de pessoas.
- Só abra o Pull Request (ou oriente o envio do .zip) depois do OK do aluno.

## Regras de honestidade
- Informe só o que foi medido. Latência do navegador não é latência da placa.
- O modelo atual foi treinado com cenas sintéticas: em câmera real ele erra muito.
  Os dados úteis aqui são a paridade PC × placa, a latência e a memória por placa.
