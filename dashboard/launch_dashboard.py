"""Run the complete dashboard locally without installing dependencies or Internet."""
import argparse
import functools
import http.server
import threading
import webbrowser
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--no-browser",action="store_true")
    args = parser.parse_args()
    root=Path(__file__).resolve().parent
    class Handler(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                          ".wasm":"application/wasm", ".mjs":"text/javascript", ".py":"text/plain"}
    server=http.server.ThreadingHTTPServer(("127.0.0.1",args.port),functools.partial(Handler,directory=str(root)))
    url=f"http://127.0.0.1:{args.port}/"
    print("Athar dashboard:",url,flush=True)
    if not args.no_browser:
        threading.Timer(0.6,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()


if __name__=="__main__":main()
