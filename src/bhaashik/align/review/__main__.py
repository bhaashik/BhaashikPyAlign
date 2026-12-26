"""Serve the bundled editor on loopback only."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import asset


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            data, mime = asset(self.path[1:] or "index.html")
        except KeyError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    with ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), Handler) as server:
        print(f"Review at http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
