"""Serve only the embedded synthetic demo. No request invokes a connector."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from check import inspect
from fixtures import demo
from showcase import DEMO, render

PAGE = render([inspect(slug, get) for slug, get in demo()], DEMO).encode("utf-8")


class DemoServer(BaseHTTPRequestHandler):
    def do_HEAD(self):
        if self.path.split("?", 1)[0] not in ("/", "/index.html"):
            self.send_error(404)
            return False
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGE)))
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        return True

    def do_GET(self):
        if self.do_HEAD():
            self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), DemoServer).serve_forever()
