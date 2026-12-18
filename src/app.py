"""Loopback server for the local workbench prototype."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, unquote, urlsplit

from library import Library, MAX_PDF_BYTES, PDF_READER_AVAILABLE
from extraction_guidelines import Guidelines, stable_json
from neo4j_export import bundle, catalog_endpoints, digest

WEB = Path(__file__).resolve().parent / "web"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/candidate.js": ("candidate.js", "text/javascript; charset=utf-8"),
    "/review_card.js": ("review_card.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        """Keep request URLs and user data out of logs."""

    def respond(self, status, body, content_type, extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; "
                         "form-action 'self'; frame-ancestors 'self'; frame-src 'self'")
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, status, data):
        self.respond(status, json.dumps(data).encode(), "application/json")

    def verify_host(self):
        if self.headers.get("Host") == self.server.local_host:
            return True
        self.send_json(421, {"error": "Open the printed loopback URL."})
        return False

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.verify_host():
            return
        url = urlsplit(self.path)
        path = url.path
        if path in ASSETS:
            filename, media = ASSETS[path]
            self.respond(200, (WEB / filename).read_bytes(), media)
            return
        if path == "/api/cases":
            self.send_json(200, {"cases": self.server.library.list(), "pdfTextEnabled": PDF_READER_AVAILABLE})
            return
        match = re.fullmatch(r"/api/cases/([0-9a-f]{64})/(pdf|text)", path)
        if match:
            item_id, kind = match.groups()
            reader = getattr(self.server.library, kind)
            data = reader(item_id)
            if data is not None:
                if kind == "pdf":
                    self.respond(200, data, "application/pdf", {"Content-Disposition": "inline"})
                else:
                    self.send_json(200, data)
                return
        self.send_json(404, {"error": "Item not found."})

    def do_POST(self):
        if not self.verify_host():
            return
        if self.path != "/api/cases":
            self.send_json(404, {"error": "Item not found."})
            return
        if (self.headers.get("Origin") != "http://" + self.server.local_host
                or self.headers.get("X-Legal-IR-Import") != "1"):
            self.send_json(403, {"error": "Import must originate from this workbench."})
            return
        size = self.headers.get("Content-Length", "")
        if not size.isascii() or not size.isdigit() or len(size) > 9:
            self.send_json(411, {"error": "Invalid upload size."})
            return
        size = int(size)
        if size > MAX_PDF_BYTES:
            self.send_json(413, {"error": "PDFs can be up to 32 MB."})
            return
        if self.headers.get_content_type() != "application/pdf":
            self.send_json(415, {"error": "Choose a PDF."})
            return
        self.connection.settimeout(15)
        try:
            pdf = self.rfile.read(size)
            if len(pdf) != size:
                raise ValueError("The upload was incomplete.")
            item_id, created = self.server.library.add(unquote(self.headers.get("X-Filename", "Opinion.pdf")), pdf)
        except TimeoutError:
            self.send_json(408, {"error": "The PDF upload timed out."})
            return
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
            return
        self.send_json(201 if created else 200, {"id": item_id, "created": created})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data-dir", type=Path, default=WEB.parent.parent / ".local-data")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.local_host = f"127.0.0.1:{server.server_port}"
        server.library = Library(args.data_dir)
        print(f"Legal Opinion IR · http://{server.local_host}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
