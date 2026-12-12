# Ferramentas para compilar o firmware do Pico 2 (Windows)

`pico2h/compilar.ps1` espera esta disposição em `C:\pico` (em outro sistema, use `cmake` direto
com `-DPICO_BOARD=pico2` e `PICO_SDK_PATH`):

| Pasta | Conteúdo |
|---|---|
| `sdk` | `git clone -b 2.3.1 https://github.com/raspberrypi/pico-sdk` + `git submodule update --init lib/tinyusb` |
| `tools\arm` | Arm GNU Toolchain 14.2.rel1, `mingw-w64-i686-arm-none-eabi` (developer.arm.com) |
| `tools\picotool` | picotool pré-compilado de https://github.com/raspberrypi/pico-sdk-tools/releases |
| `tools\sdktools` | pico-sdk-tools (pioasm), mesma página |
| `venv` | `python -m venv C:\pico\venv` e `pip install cmake ninja pyserial` |
