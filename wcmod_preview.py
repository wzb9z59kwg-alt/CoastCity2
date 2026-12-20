"""Loopback-only demonstration of the WCMod workshop, not a game server."""
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from wcmod_validation import MAX_BYTES, ModError
from wcmod_workshop import Workshop

DEMO_TARGETS = {"vehicle": ["city-car"], "skin": ["jannick"],
                "map": ["central-plaza"], "mission": ["welcome"]}


def make_server(port=8765, workshop=None):
    workshop = workshop if workshop is not None else Workshop(DEMO_TARGETS)
    token = secrets.token_hex(32)
    template = Path(__file__).with_name("wcmod_preview.html").read_bytes()
    html = template.replace(b"__TOKEN__", token.encode("ascii"))

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, data, mime="application/json", headers=None):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; "
                             "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)

        def _json(self, status, obj):
            self._send(status, json.dumps(obj).encode("utf-8"))

        def _state(self):
            return {"mods": workshop.list_mods(), "overlay": workshop.overlay()}

        def _authorized_host(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                self._json(403, {"error": "loopback host required"})
                return False
            return True

        def do_GET(self):
            if not self._authorized_host():
                return
            path = urlsplit(self.path)
            try:
                if path.path == "/":
                    self._send(200, html, "text/html; charset=utf-8")
                elif path.path == "/state":
                    self._json(200, self._state())
                elif path.path == "/export":
                    mid = parse_qs(path.query).get("id", [""])[0]
                    self._send(200, workshop.export(mid), "application/octet-stream",
                               {"Content-Disposition": 'attachment; filename="' + mid + '.wcmod"'})
                else:
                    self._json(404, {"error": "not found"})
            except ModError as exc:
                self._json(400, {"error": str(exc)})

        def do_POST(self):
            if not self._authorized_host():
                return
            if (self.headers.get("X-Workshop-Token") != token or
                    self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}"):
                self._json(403, {"error": "invalid request origin or token"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 1 <= length <= MAX_BYTES or self.headers.get("Transfer-Encoding"):
                    raise ModError("invalid request size")
                raw = self.rfile.read(length)
                if self.path == "/import":
                    workshop.import_mod(raw)
                elif self.path in ("/activate", "/deactivate", "/remove"):
                    mid = raw.decode("ascii")
                    {"activate": workshop.activate, "deactivate": workshop.deactivate,
                     "remove": workshop.remove}[self.path[1:]](mid)
                else:
                    self._json(404, {"error": "not found"})
                    return
                self._json(200, self._state())
            except (ValueError, UnicodeError) as exc:
                self._json(400, {"error": str(exc) if isinstance(exc, ModError) else "invalid request"})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    with make_server() as server:
        print(f"Local preview: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
