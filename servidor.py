"""Servidor local do simulador: arquivos estaticos e gravacao do registro em logs/.

So aceita conexoes deste computador. Uso: python servidor.py [porta]
"""
import functools
import http.server
import json
import os
import re
import sys
from urllib.parse import parse_qs, urlparse

from gerar_indice import indice

RAIZ = os.path.dirname(os.path.abspath(__file__))
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 8000


class Pedidos(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if urlparse(self.path).path != "/contribuicoes/indice.json":
            return super().do_GET()
        corpo = json.dumps(indice()).encode()       # gerado na hora, com os dados mais novos
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):
        url = urlparse(self.path)
        sessao = parse_qs(url.query).get("s", [""])[0]
        origem = self.headers.get("Origin", "")
        tamanho = int(self.headers.get("Content-Length") or 0)
        # o tipo x-ndjson impede que paginas de outros sites gravem aqui (exige preflight)
        if (url.path != "/log" or not re.fullmatch(r"[0-9TZ-]{10,40}", sessao)
                or self.headers.get("Content-Type") != "application/x-ndjson"
                or not re.fullmatch(r"http://(localhost|127\.0\.0\.1):%d" % PORTA, origem)
                or not 0 < tamanho <= 2_000_000):
            self.send_error(400)
            return
        os.makedirs(os.path.join(RAIZ, "logs"), exist_ok=True)
        with open(os.path.join(RAIZ, "logs", f"sessao_{sessao}.jsonl"), "ab") as f:
            f.write(self.rfile.read(tamanho))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads = True


print(f"Simulador em http://localhost:{PORTA}/simulador/  (registro em logs/)")
Servidor(("127.0.0.1", PORTA), functools.partial(Pedidos, directory=RAIZ)).serve_forever()
