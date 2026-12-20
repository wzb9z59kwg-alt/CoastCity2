import json
import re
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from wcmod_preview import make_server


class PreviewSecurityTests(unittest.TestCase):
    def setUp(self):
        self.server = make_server(0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_only_local_host_and_token(self):
        with urlopen(self.base + "/") as resp:
            page = resp.read().decode()
            self.assertIn("frame-ancestors 'none'", resp.headers["Content-Security-Policy"])
        self.assertIn("Wurst City Workshop", page)
        for headers in ({}, {"Origin": "https://example.com"}, {"Host": "example.com"}):
            with self.assertRaises(HTTPError) as err:
                urlopen(Request(self.base + "/import", data=b"{}", headers=headers))
            self.assertEqual(err.exception.code, 403)
        with urlopen(self.base + "/state") as resp:
            self.assertEqual(json.load(resp), {"mods": [], "overlay": []})

    def test_http_lifecycle(self):
        with urlopen(self.base + "/") as resp:
            token = re.search(r'const token="([0-9a-f]{64})"', resp.read().decode()).group(1)
        headers = {"Origin": self.base, "X-Workshop-Token": token}
        def post(path, raw):
            with urlopen(Request(self.base + path, data=raw, headers=headers)) as resp:
                return json.load(resp)
        raw = json.dumps({"version": 1, "id": "rain", "name": "Rain <b>test</b>",
                          "changes": [{"kind": "weather", "preset": "rain"}]}).encode()
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(self.base + "/import", data=raw,
                            headers={**headers, "Origin": "https://example.com"}))
        self.assertEqual(err.exception.code, 403)
        state = post("/import", raw)
        self.assertFalse(state["mods"][0]["active"])
        self.assertEqual(state["overlay"], [])
        self.assertEqual(post("/activate", b"rain")["overlay"],
                         [{"kind": "weather", "preset": "rain"}])
        with urlopen(self.base + "/export?id=rain") as resp:
            self.assertEqual(resp.read(), raw)
            self.assertIn("rain.wcmod", resp.headers["Content-Disposition"])
        self.assertEqual(post("/deactivate", b"rain")["overlay"], [])
        self.assertEqual(post("/remove", b"rain")["mods"], [])
        with self.assertRaises(HTTPError) as err:
            post("/import", b'{"version":1,"version":2}')
        self.assertEqual(err.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
