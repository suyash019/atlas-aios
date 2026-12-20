"""Run the Atlas sample on loopback with only the packaged assets available."""
import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import webbrowser

ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.mjs": ("app.mjs", "text/javascript"),
    "/voice.mjs": ("voice.mjs", "text/javascript"),
    "/orb.mjs": ("orb.mjs", "text/javascript"),
    "/narration.mjs": ("narration.mjs", "text/javascript"),
    "/sky.mjs": ("sky.mjs", "text/javascript"),
    "/workspace.mjs": ("workspace.mjs", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/watch.html": ("watch.html", "text/html"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
}


def load_assets(root):
    # Load once, before listening. Never resolve a path supplied by a browser.
    files = {}
    if root.is_symlink():
        raise ValueError("The app folder must be a regular directory")
    for route, (name, mime) in ASSETS.items():
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or redirected demo file: {name}")
        files[route] = (mime, path.read_bytes())
    # A new process starts a fresh tab-local task list, even if the port is reused.
    mime, page = files["/"]
    files["/"] = mime, page.replace(b"RUN_ID", secrets.token_hex(12).encode())
    return files


class Demo(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.headers.get_all("Host") != [self.server.host]:
            return self.send_error(403)
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if self.path not in self.server.assets:
            return self.send_error(404)
        mime, data = self.server.assets[self.path]
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Permissions-Policy", "microphone=(), camera=()")
        self.send_header("Referrer-Policy", "no-referrer")
        policy = ("default-src 'none'; frame-ancestors 'none'; base-uri 'none'; "
                  "form-action 'none'; connect-src 'none'; ")
        if self.path == "/watch.html":
            # The same portable player also works as a standalone offline file.
            for tag in ("style", "script"):
                content = data.partition(f"<{tag}>".encode())[2].partition(f"</{tag}>".encode())[0]
                digest = base64.b64encode(hashlib.sha256(content).digest()).decode()
                policy += f"{tag}-src 'sha256-{digest}'; "
            policy += "img-src data:; media-src data:"
        else:
            policy += "script-src 'self'; style-src 'self'; img-src 'self'; media-src data:"
        self.send_header("Content-Security-Policy", policy)
        self.end_headers()
        self.wfile.write(data)


def server(port=0):
    assets = load_assets(Path(__file__).resolve().parent / "app")
    http = ThreadingHTTPServer(("127.0.0.1", port), Demo)
    http.host = "127.0.0.1:" + str(http.server_port)
    http.assets = assets
    return http


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with server() as http:
        url = f"http://{http.host}/"
        print(f"Atlas · synthetic workspace · {url}\nStop with Ctrl+C.", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
