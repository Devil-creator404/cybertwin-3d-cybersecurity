from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import threading
import webbrowser


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web3d"
HOST = "127.0.0.1"
PORT_RANGE = range(8765, 8781)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return


def available_port() -> int:
    for port in PORT_RANGE:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((HOST, port))
            except OSError:
                continue
            return port
    raise RuntimeError("No free local port was found in the range 8765–8780.")


def main() -> None:
    if not (WEB_ROOT / "index.html").is_file():
        raise FileNotFoundError("web3d/index.html is missing.")
    port = available_port()
    handler = partial(QuietHandler, directory=str(WEB_ROOT))
    server = ThreadingHTTPServer((HOST, port), handler)
    url = f"http://{HOST}:{port}/"
    print("CyberTwin-3D is running.")
    print(f"Open: {url}")
    print("Press Ctrl+C here to stop the local server.")
    threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nCyberTwin-3D stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
