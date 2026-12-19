"""Launch the complete Athar submission locally using Python's standard library."""
import argparse
import functools
import http.server
import threading
import webbrowser
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if (root/'dist/dashboard').is_dir():
        root = root/'dist'
    if not (root/'dashboard/index.html').is_file():
        parser.error('Extract the full submission before launching it.')

    class Handler(http.server.SimpleHTTPRequestHandler):
        extensions_map = {
            **http.server.SimpleHTTPRequestHandler.extensions_map,
            '.wasm': 'application/wasm', '.mjs': 'text/javascript',
            '.py': 'text/plain', '.vtt': 'text/vtt',
        }

    try:
        server = http.server.ThreadingHTTPServer(
            ('127.0.0.1', args.port), functools.partial(Handler, directory=str(root)))
    except OSError as error:
        parser.error(f'Cannot open local port {args.port}: {error}. Try --port 8766.')
    url = f'http://127.0.0.1:{args.port}/dashboard/'
    print('Athar dashboard:', url, flush=True)
    print('Stop with Ctrl+C.', flush=True)
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
