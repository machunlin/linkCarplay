#!/usr/bin/env python3
"""LinkCarPlay MVP-0: static HTTP server + WebSocket echo endpoint."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from websockets.sync.server import serve

ROOT = Path(__file__).resolve().parent
HTTP_HOST = "0.0.0.0"
HTTP_PORT = 8080
WS_HOST = "0.0.0.0"
WS_PORT = 8765


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "web"), **kwargs)


def websocket_handler(connection):
    remote = connection.remote_address
    print(f"[WebSocket] connected: {remote}")
    try:
        connection.send("LinkCarPlay WebSocket echo ready")
        while True:
            message = connection.recv()
            if message is None:
                break
            print(f"[WebSocket] {remote}: {message}")
            connection.send(f"echo: {message}")
    except Exception as exc:
        print(f"[WebSocket] disconnected: {remote}: {exc}")


def main():
    ws_server = serve(websocket_handler, WS_HOST, WS_PORT)
    ws_thread = Thread(target=ws_server.serve_forever, daemon=True)
    ws_thread.start()

    http_server = ThreadingHTTPServer((HTTP_HOST, HTTP_PORT), Handler)
    print(f"HTTP:      http://0.0.0.0:{HTTP_PORT}/")
    print(f"WebSocket: ws://0.0.0.0:{WS_PORT}/")
    print("请让车机与本电脑处于同一局域网，并通过电脑局域网 IP 访问。")
    try:
        http_server.serve_forever()
    except KeyboardInterrupt:
        print("\n正在停止服务...")
    finally:
        http_server.shutdown()
        ws_server.shutdown()


if __name__ == "__main__":
    main()
