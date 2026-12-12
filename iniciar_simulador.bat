@echo off
rem Sobe um servidor local na raiz do projeto e abre o simulador no navegador.
rem Precisa de servidor HTTP: o navegador nao deixa ler video e pesos via arquivo direto.
cd /d "%~dp0"
start "" http://localhost:8000/simulador/
python servidor.py 8000
