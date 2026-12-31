"""Public demo visitors can switch cases but cannot start live checks or request files."""
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from serve import DemoServer, PAGE


class PublicBoundary(unittest.TestCase):
    def setUp(self):
        self.app = ThreadingHTTPServer(("127.0.0.1", 0), DemoServer)
        self.url = "http://127.0.0.1:" + str(self.app.server_port)
        self.thread = threading.Thread(
            target=self.app.serve_forever, kwargs={"poll_interval": 0.01}
        )
        self.thread.start()
        self.addCleanup(self.app.server_close)
        self.addCleanup(self.thread.join)
        self.addCleanup(self.app.shutdown)

    @patch(
        "check.subprocess.check_output",
        side_effect=AssertionError("public viewer invoked connector"),
    )
    def test_viewer_cannot_select_external_data(self, call):
        with urlopen(self.url + "/?issue=private/team%236", timeout=2) as res:
            self.assertEqual(res.read(), PAGE)
            self.assertIn("default-src 'none'", res.headers["Content-Security-Policy"])
        self.assertFalse(call.called)

    def test_get_and_head_agree(self):
        with urlopen(
            Request(self.url + "/index.html", method="HEAD"), timeout=2
        ) as res:
            self.assertEqual(res.read(), b"")
            self.assertEqual(int(res.headers["Content-Length"]), len(PAGE))

    def test_only_demo_is_public(self):
        for route in (
            "/.false-start/seen.json",
            "/brief.html",
            "/.git/config",
            "/check.py",
        ):
            with self.subTest(route=route), self.assertRaises(HTTPError) as err:
                urlopen(self.url + route, timeout=2)
            err.exception.close()
            self.assertEqual(err.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
