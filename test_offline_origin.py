"""Offline port identity regression: actual TCP servers, no graphical runner.

Run: python -m unittest test_offline_origin
"""
import concurrent.futures
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socket
from pathlib import Path
import tempfile
import threading
import unittest

from offline.local_origin import bind_offline_server, OfflineOriginError, ORIGIN_FILE


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Wurst City")
    def log_message(self, *_):
        pass


def get_origin(server):
    host, port = server.server_address
    return f"http://{host}:{port}"


class OfflineOriginTest(unittest.TestCase):
    def test_real_request_and_relaunch(self):
        with tempfile.TemporaryDirectory() as d:
            data = Path(d)
            with bind_offline_server(ThreadingHTTPServer, Handler, data, True) as s:
                origin = get_origin(s)
                port = s.server_address[1]
                self.assertEqual(s.server_address[0], "127.0.0.1")
                self.assertEqual((data / ORIGIN_FILE).read_text().strip(), str(port))
                t = threading.Thread(target=s.serve_forever)
                t.start()
                try:
                    c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                    try:
                        c.request("GET", "/?offline=1")
                        r = c.getresponse()
                        self.assertEqual(r.status, 200)
                        self.assertEqual(r.read(), b"Wurst City")
                    finally:
                        c.close()
                finally:
                    s.shutdown()
                    t.join()
            with bind_offline_server(ThreadingHTTPServer, Handler, data, True) as second:
                self.assertEqual(get_origin(second), origin)
                self.assertEqual((data / ORIGIN_FILE).read_text().strip(), str(port))

    def test_occupied_origin_is_not_changed(self):
        with tempfile.TemporaryDirectory() as d:
            data = Path(d)
            with bind_offline_server(ThreadingHTTPServer, Handler, data, True) as first:
                raw = (data / ORIGIN_FILE).read_bytes()
                with self.assertRaisesRegex(OfflineOriginError, "Spielport.*belegt"):
                    bind_offline_server(ThreadingHTTPServer, Handler, data, True, 0)
                self.assertEqual((data / ORIGIN_FILE).read_bytes(), raw)
            with bind_offline_server(ThreadingHTTPServer, Handler, data, True) as recovered:
                self.assertEqual(get_origin(recovered), get_origin(first))

    def test_external_port_collision_fails_closed(self):
        with tempfile.TemporaryDirectory() as d, socket.socket() as other:
            data = Path(d)
            other.bind(("127.0.0.1", 0))
            other.listen()
            raw = f"{other.getsockname()[1]}\n".encode()
            (data / ORIGIN_FILE).write_bytes(raw)
            with self.assertRaises(OfflineOriginError):
                bind_offline_server(ThreadingHTTPServer, Handler, data, True, 0)
            self.assertEqual((data / ORIGIN_FILE).read_bytes(), raw)

    def test_invalid_marker_preserved_and_standalone_ephemeral(self):
        with tempfile.TemporaryDirectory() as d:
            data = Path(d)
            for raw in (b"", b"65536", b"127.0.0.1:8080", b"123456"):
                (data / ORIGIN_FILE).write_bytes(raw)
                with self.assertRaisesRegex(OfflineOriginError, "unlesbar"):
                    bind_offline_server(ThreadingHTTPServer, Handler, data, True, 0)
                self.assertEqual((data / ORIGIN_FILE).read_bytes(), raw)
            with bind_offline_server(ThreadingHTTPServer, Handler, data, False) as a:
                with bind_offline_server(ThreadingHTTPServer, Handler, data, False) as b:
                    self.assertNotEqual(get_origin(a), get_origin(b))
            self.assertEqual((data / ORIGIN_FILE).read_bytes(), raw)
            (data / ORIGIN_FILE).unlink()
            with bind_offline_server(ThreadingHTTPServer, Handler, data) as s:
                self.assertGreater(s.server_address[1], 0)
            self.assertFalse((data / ORIGIN_FILE).exists())

    def test_concurrent_first_start_never_overwrites_marker(self):
        with tempfile.TemporaryDirectory() as d:
            data = Path(d)
            barrier = threading.Barrier(2)
            def try_open():
                barrier.wait(timeout=2)
                try:
                    return bind_offline_server(ThreadingHTTPServer, Handler, data, True, 0)
                except OfflineOriginError:
                    return None
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                results = list(pool.map(lambda _: try_open(), range(2)))
            try:
                winners = [s for s in results if s is not None]
                self.assertEqual(len(winners), 1)
                self.assertEqual((data / ORIGIN_FILE).read_text().strip(),
                                 str(winners[0].server_address[1]))
                self.assertEqual(list(data.glob(".origin-port-*")), [])
            finally:
                for s in results:
                    if s is not None:
                        s.server_close()


if __name__ == "__main__":
    unittest.main()
