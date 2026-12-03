#!/usr/bin/env python3
"""Minimaler statischer Server fuer den Operntod-Explorer.

Standard: bindet nur an 127.0.0.1 (privat, nicht im Netz erreichbar).
Optional Basic Auth via OPERNTOD_USER / OPERNTOD_PASS.
Optional LAN-Freigabe via OPERNTOD_BIND=0.0.0.0.
"""
import base64
import functools
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
BIND = os.environ.get("OPERNTOD_BIND", "127.0.0.1")
PORT = int(os.environ.get("OPERNTOD_PORT", "8787"))
USER = os.environ.get("OPERNTOD_USER", "")
PASS = os.environ.get("OPERNTOD_PASS", "")


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def _authorized(self):
        if not USER:
            return True
        hdr = self.headers.get("Authorization", "")
        if not hdr.startswith("Basic "):
            return False
        try:
            u, p = base64.b64decode(hdr[6:]).decode("utf-8").split(":", 1)
        except Exception:
            return False
        return u == USER and p == PASS

    def do_GET(self):
        if not self._authorized():
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="Operntod"')
            self.end_headers()
            return
        super().do_GET()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    if not os.path.isdir(ROOT):
        sys.exit(f"site/ fehlt: {ROOT}")
    handler = functools.partial(Handler, directory=ROOT)
    srv = ThreadingHTTPServer((BIND, PORT), handler)
    print(f"Operntod-Explorer: http://{BIND}:{PORT}/  (root: {ROOT})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
