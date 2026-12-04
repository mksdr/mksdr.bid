"""Serve a built directory locally with production-style 404 and headers."""

import argparse
from contextlib import contextmanager
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; "
        "media-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'; "
        "frame-ancestors 'none'"
    ),
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Content-Type-Options": "nosniff",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
GZIP_EXTENSIONS = {".html", ".css", ".js", ".xml", ".svg", ".json", ".txt", ".webmanifest"}
EXTRA_TYPES = {".xml": "application/xml", ".webmanifest": "application/manifest+json"}


def make_server(root, port):
    files = {file.relative_to(root).as_posix(): file for file in root.rglob("*") if file.is_file()}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            name = unquote(urlsplit(self.path).path).lstrip("/")
            file = files.get(name) or files.get(f"{name.rstrip('/')}/index.html".lstrip("/"))
            status = 200 if file else 404
            file = file or files.get("404.html")
            body = file.read_bytes() if file else b"Not found"
            extension = file.suffix if file else ".txt"
            media_type = EXTRA_TYPES.get(extension) or mimetypes.guess_type(name if file is None else file.name)[0]
            media_type = media_type or "application/octet-stream"
            if file and file.name == "atom.xml":
                media_type = "application/atom+xml"
            compressed = False
            if extension in GZIP_EXTENSIONS and "gzip" in self.headers.get("Accept-Encoding", ""):
                encoded = gzip.compress(body, mtime=0)
                if len(encoded) < len(body):
                    compressed = True
                    body = encoded

            self.send_response(status)
            for header, value in SECURITY_HEADERS.items():
                self.send_header(header, value)
            self.send_header("Content-Type", media_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Vary", "Accept-Encoding")
            if compressed:
                self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


@contextmanager
def serve(root, port=0):
    with make_server(root, port) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with make_server(args.directory, args.port) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
