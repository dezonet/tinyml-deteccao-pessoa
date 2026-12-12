# Protocolo entre o PC e a placa

USB serial (CDC ou ponte USB-UART), 115200 baud, 8N1. Toda resposta é **uma linha JSON**.
A placa não imprime nada sem ser perguntada (linhas que não começam com `{` são ignoradas
pelo teste, mas não pelo simulador, que descarta a resposta).

Pedido: `AA 55 <comando> [dados]`

| Comando | Dados | Resposta |
|---|---|---|
| `I` | — | `{"id":"pessoa_cnn","placa":"<nome>","proto":1,"img":96,"clk_hz":150000000}` |
| `R` | — | `{"ok":"reset"}` (zera contador e filtro de eventos) |
| `F` | 9216 bytes (96×96, cinza 0–255, linha a linha) | `{"n":1,"p":0.123456,"lat_us":12345,"evento":0,"soma":1180000}` |

Regras:
- Entrada do modelo: `byte / 255.0f`.
- `p`: probabilidade de pessoa, 6 casas. `lat_us`: só a inferência, sem a transferência.
- `soma`: soma dos 9216 bytes recebidos (o PC confere a integridade).
- `evento`: 1 depois de 3 quadros seguidos com `p >= 0.5`; volta a 0 no primeiro abaixo. LED acompanha.
- Quadro incompleto (mais de 500 ms sem byte): `{"erro":"frame incompleto","recebidos":N}`.

Implementação de referência: `pico2h/main.c`.
