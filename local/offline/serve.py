"""Serve this folder on http://127.0.0.1:8800 and open the 3D view. Python 3, standard library only.

Double-click it, or run `python serve.py [port] [--no-browser]` in this folder; Ctrl+C stops it. A browser opening
index.html straight from disk (file://) refuses the module scripts and the splat download, hence this.
"""
import http.server
import os
import sys
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    # Exact types: Windows can map .js to text/plain in the registry, and browsers refuse such modules.
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".json": "application/json", ".html": "text/html"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)


args = [arg for arg in sys.argv[1:] if arg != "--no-browser"]
port = int(args[0]) if args else 8800
try:
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
except OSError:  # port taken: let the OS pick one
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
url = f"http://127.0.0.1:{httpd.server_address[1]}/"
print(f"Augur 3D view at {url}  (Ctrl+C to stop)", flush=True)
if "--no-browser" not in sys.argv:
    webbrowser.open(url)
try:
    httpd.serve_forever()
except KeyboardInterrupt:
    pass
