from http.client import HTTPConnection
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest

import demo
import bundle


class TestServer(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            canary = root / "outside" / "sample.md"
            canary.parent.mkdir()
            canary.write_text("decoy-record-619")
            app = root / "app"
            shutil.copytree(Path(demo.__file__).parent / "app", app)
            accessed = []

            def audit(event, args):
                if event == "open" and str(canary.parent) in str(args[0]):
                    accessed.append(args[0])

            sys.addaudithook(audit)
            assets = demo.load_assets(app)
            self.assertTrue(all(b"decoy-record-619" not in data for _, data in assets.values()))
            self.assertNotEqual(assets["/"], demo.load_assets(app)["/"])
            fixture = app / "workspace.mjs"
            fixture.rename(app / "unavailable")
            with self.assertRaises(ValueError):
                demo.load_assets(app)
            fixture.symlink_to(canary)
            with self.assertRaises(ValueError):
                demo.load_assets(app)
            self.assertFalse(accessed)
            self.assertEqual(canary.read_text(), "decoy-record-619")

    def test_http_boundary(self):
        with demo.server() as http:
            thread = threading.Thread(target=http.serve_forever, daemon=True)
            thread.start()
            try:
                for path, code in [("/", 200), ("/workspace.mjs", 200), ("/watch.html", 200), ("/../demo.py", 404),
                                   ("/.git/config", 404), ("/api", 404), ("/?debug=1", 404),
                                   ("/%2e%2e/settings", 404), ("/bad-host", 403)]:
                    client = HTTPConnection(http.host, timeout=3)
                    headers = {"Host": "example.invalid"} if code == 403 else {}
                    client.request("GET", path, headers=headers)
                    reply = client.getresponse()
                    self.assertEqual(reply.status, code, path)
                    if code == 200:
                        self.assertIn("connect-src 'none'", reply.getheader("Content-Security-Policy"))
                    body = reply.read()
                    if path == "/watch.html":
                        self.assertEqual(body, bundle.build().encode())
                        self.assertIn(b"data:audio/mpeg;base64,", body)
                        self.assertNotIn(b"data:video/", body)
                        self.assertIn(b"Read the conversation", body)
                        policy = reply.getheader("Content-Security-Policy")
                        self.assertIn("script-src 'sha256-", policy)
                        self.assertNotIn("unsafe-inline", policy)
                    client.close()
            finally:
                http.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
