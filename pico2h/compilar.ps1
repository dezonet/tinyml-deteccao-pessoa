# Compila o firmware do Pico 2 (RP2350). Ferramentas instaladas em C:\pico.
# Uso: powershell -ExecutionPolicy Bypass -File compilar.ps1
$ErrorActionPreference = 'Stop'
$raiz = 'C:\pico'
$arm  = (Get-ChildItem "$raiz\tools\arm" -Recurse -Filter arm-none-eabi-gcc.exe | Select-Object -First 1).DirectoryName
$ptd  = (Get-ChildItem "$raiz\tools\picotool" -Recurse -Filter picotoolConfig.cmake | Select-Object -First 1).DirectoryName
$pio  = (Get-ChildItem "$raiz\tools\sdktools" -Recurse -Filter pioasmConfig.cmake | Select-Object -First 1).DirectoryName
$env:PATH = "$arm;$raiz\venv\Scripts;$env:PATH"
$env:PICO_SDK_PATH = "$raiz\sdk"
cmake -S $PSScriptRoot -B "$raiz\build" -G Ninja -DPICO_BOARD=pico2 -DCMAKE_BUILD_TYPE=Release "-Dpicotool_DIR=$ptd" "-Dpioasm_DIR=$pio"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
cmake --build "$raiz\build"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Copy-Item "$raiz\build\pessoa_pico2h.uf2" $PSScriptRoot -Force
Copy-Item "$raiz\build\pessoa_pico2h_int8.uf2" $PSScriptRoot -Force
Get-Item "$PSScriptRoot\pessoa_pico2h.uf2"
