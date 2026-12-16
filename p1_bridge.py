#!/usr/bin/env python3
"""
p1_bridge.py - HAN P1 -silta selainmittarille.

Lukee P1-telegrammeja ja tarjoaa viimeisimmän HTTP:llä (CORS sallittu) osoitteessa
http://<kone>:8080/data. Tarjoilee samalla index.html:n osoitteessa http://<kone>:8080/
jolloin mittarisivu löytää datan automaattisesti.

Lähteet (valitse yksi):
  --serial /dev/ttyUSB0      USB-P1-kaapeli (vaatii: pip install pyserial)
  --tcp 192.168.1.60:8088    P1-lukija, joka lähettää raakatelegrammia TCP:llä (ser2net, ESP-lukijat)
  --url http://192.168.1.50/api/v1/data
                             Välityspalvelin mille tahansa HTTP-rajapinnalle (esim. HomeWizard),
                             kun selain ei saa hakea suoraan CORS-rajoitusten takia.

Esimerkit:
  python3 p1_bridge.py --serial /dev/ttyUSB0
  python3 p1_bridge.py --tcp 192.168.1.60:8088 --port 8080
  python3 p1_bridge.py --url http://192.168.1.50/api/v1/data
"""
import argparse
import os
import socket
import sys
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
latest = {"text": "", "at": 0.0}
lock = threading.Lock()


def store(telegram: str) -> None:
    with lock:
        latest["text"] = telegram
        latest["at"] = time.time()


def telegrams(lines):
    """Kokoaa rivit telegrammeiksi: alkaa '/'-merkillä, päättyy '!CRC'-riviin."""
    buf = None
    for line in lines:
        line = line.rstrip("\r\n")
        if line.startswith("/"):
            buf = [line]
        elif buf is not None:
            buf.append(line)
            if line.startswith("!"):
                yield "\r\n".join(buf) + "\r\n"
                buf = None


def read_serial(port: str, baud: int) -> None:
    import serial  # pyserial

    while True:
        try:
            with serial.Serial(port, baud, timeout=15) as ser:
                print(f"Sarjaportti {port} @ {baud} avattu")
                lines = (b.decode("ascii", "replace") for b in iter(ser.readline, b""))
                for t in telegrams(lines):
                    store(t)
        except Exception as e:  # noqa: BLE001
            print(f"Sarjaporttivirhe: {e}; yritetään uudelleen 5 s kuluttua", file=sys.stderr)
        time.sleep(5)


def read_tcp(hostport: str) -> None:
    host, port = hostport.rsplit(":", 1)
    while True:
        try:
            with socket.create_connection((host, int(port)), timeout=30) as s:
                print(f"TCP-yhteys {hostport} avattu")
                f = s.makefile("r", encoding="ascii", errors="replace", newline="")
                for t in telegrams(f):
                    store(t)
        except Exception as e:  # noqa: BLE001
            print(f"TCP-virhe: {e}; yritetään uudelleen 5 s kuluttua", file=sys.stderr)
        time.sleep(5)


class Handler(SimpleHTTPRequestHandler):
    proxy_url = None

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-store")

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def do_GET(self):
        if self.path.split("?")[0] in ("/data", "/telegram"):
            return self.send_data()
        if self.path.split("?")[0] not in ("/", "/index.html"):
            self.send_error(404)
            return
        return super().do_GET()

    def send_data(self):
        ctype = "text/plain; charset=ascii"
        if self.proxy_url:
            try:
                with urllib.request.urlopen(self.proxy_url, timeout=5) as r:
                    body = r.read()
                    ctype = r.headers.get("Content-Type", "application/json")
            except Exception as e:  # noqa: BLE001
                self.send_response(502)
                self.cors()
                self.end_headers()
                self.wfile.write(f"Laitteeseen ei saatu yhteyttä: {e}".encode())
                return
        else:
            with lock:
                text, at = latest["text"], latest["at"]
            if not text or time.time() - at > 60:
                self.send_response(503)
                self.cors()
                self.end_headers()
                self.wfile.write("Ei tuoreita telegrammeja".encode())
                return
            body = text.encode("ascii", "replace")
        self.send_response(200)
        self.cors()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--serial", help="sarjaportti, esim. /dev/ttyUSB0 tai COM3")
    src.add_argument("--tcp", help="raakatelegrammin TCP-lähde muodossa host:portti")
    src.add_argument("--url", help="HTTP-osoite, jonka vastaus välitetään sellaisenaan")
    ap.add_argument("--baud", type=int, default=115200, help="sarjaportin nopeus (oletus 115200)")
    ap.add_argument("--listen", default="0.0.0.0", help="kuunneltava osoite (oletus kaikki)")
    ap.add_argument("--port", type=int, default=8080, help="HTTP-portti (oletus 8080)")
    a = ap.parse_args()

    if a.serial:
        threading.Thread(target=read_serial, args=(a.serial, a.baud), daemon=True).start()
    elif a.tcp:
        threading.Thread(target=read_tcp, args=(a.tcp,), daemon=True).start()
    else:
        Handler.proxy_url = a.url

    srv = ThreadingHTTPServer((a.listen, a.port), Handler)
    print(f"Mittari: http://<tämän koneen IP>:{a.port}/   data: /data")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
