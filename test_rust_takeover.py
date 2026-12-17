"""Rust doing the work itself: the store write and the server sender (rust_takeover.py), with Python as the fallback."""

import _test_profile  # noqa: F401
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

import rust_takeover
from network_lifecycle import ShutdownRequests


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _reply(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        out = json.dumps({"path": self.path, "body": body, "name": "Señorita"}, ensure_ascii=False).encode()
        self.send_response(404 if "missing" in self.path else 200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = _reply


@unittest.skipUnless(rust_takeover.available(), "the Rust library is not built")
class Takeover(unittest.TestCase):
    def test_store_write_replaces_the_file_and_leaves_no_temp(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sub", "queue.json")
            for text in ('{"a": 1}', '{"name": "Señorita 童话"}\n'):
                self.assertTrue(rust_takeover.store_write(path, text, True))
                with open(path, encoding="utf-8") as f:
                    self.assertEqual(f.read(), text)
            self.assertEqual(os.listdir(os.path.dirname(path)), ["queue.json"])
            self.assertFalse(rust_takeover.store_write(os.path.join(path, "under_a_file"), "x", False))

    def test_rust_sends_what_requests_sends(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"
        client = ShutdownRequests()
        client.set_sender(rust_takeover.http_send)
        for name, path, kwargs in (("get", "/a", {"params": {"q": "a b&c"}}), ("post", "/b", {"data": {"k": "é"}}), ("post", "/c", {"json": {"n": 1}}), ("get", "/missing", {})):
            mine = getattr(client, name)(base + path, timeout=5, **kwargs)
            theirs = getattr(requests, name)(base + path, timeout=5, **kwargs)
            self.assertEqual((mine.status_code, mine.ok, mine.json(), mine.text), (theirs.status_code, theirs.ok, theirs.json(), theirs.text), path)
        self.assertEqual(client._active, 0)

    def test_what_rust_does_not_handle_goes_to_requests_and_network_errors_raise(self):
        self.assertIsNone(rust_takeover.http_send(requests, "get", ("http://127.0.0.1:1/",), {"timeout": 1, "headers": {"X": "1"}}))
        self.assertIsNone(rust_takeover.http_send(requests, "get", ("http://127.0.0.1:1/",), {}))
        with self.assertRaises(requests.exceptions.ConnectionError):
            rust_takeover.http_send(requests, "get", ("http://127.0.0.1:1/",), {"timeout": 2})


if __name__ == "__main__":
    unittest.main()
