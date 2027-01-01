"""Actual local game-server relaunch regression (no WebGL/Windows claim).

Run from a complete repository checkout with Python:
    python -m unittest -v test_offline_origin_integration
"""
import http.client
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from offline.local_origin import ORIGIN_FILE

ROOT = Path(__file__).resolve().parent


class GameServer:
    def __init__(self, data, stable):
        self.queue = queue.Queue()
        self.process = subprocess.Popen(
            [sys.executable, "-u", str(ROOT / "offline" / "start_local.py")],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", errors="replace", env={
                **os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                "WC_DATA_DIR": str(data),
                "WC_OFFLINE_STABLE_ORIGIN": "1" if stable else "0",
            },
        )
        def read():
            try:
                for line in self.process.stdout:
                    self.queue.put(line)
            finally:
                self.queue.put(None)
        self.thread = threading.Thread(target=read, daemon=True)
        self.thread.start()

    def result(self):
        tail = []
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            try:
                line = self.queue.get(timeout=1)
            except queue.Empty:
                continue
            if line is None:
                break
            tail.append(line.rstrip())
            tail = tail[-16:]
            match = re.fullmatch(r"WC_OFFLINE_READY (\d{1,5})", line.strip())
            if match:
                return int(match.group(1)), None
            if line.startswith("WC_OFFLINE_ERROR "):
                return None, line.removeprefix("WC_OFFLINE_ERROR ").strip()
        raise AssertionError("Server produced no readiness/error marker:\n" + "\n".join(tail))

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        self.thread.join(timeout=3)
        self.process.stdout.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def get(port, path):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


class GameOriginIntegration(unittest.TestCase):
    def test_game_entry_relaunch_collision_and_ephemeral(self):
        with tempfile.TemporaryDirectory() as d:
            data = Path(d)
            with GameServer(data, True) as first:
                p, error = first.result()
                self.assertIsNone(error)
                marker = (data / ORIGIN_FILE).read_bytes()
                self.assertEqual(int(marker), p)
                for path in ("/?offline=1", "/?world=newcity&offline=1",
                             "/peaceful?world=newcity&offline=1",
                             "/api/wc-new-city/meta", "/health"):
                    status, body = get(p, path)
                    self.assertEqual(status, 200, path)
                    self.assertTrue(body, path)
                with GameServer(data, True) as duplicate:
                    port, collision = duplicate.result()
                    self.assertIsNone(port)
                    self.assertIn("Spielport", collision)
                    self.assertIn("belegt", collision)
                    self.assertNotEqual(duplicate.process.wait(timeout=10), 0)
                self.assertEqual((data / ORIGIN_FILE).read_bytes(), marker)
                with GameServer(data, False) as standalone:
                    other, err = standalone.result()
                    self.assertIsNone(err)
                    self.assertNotEqual(other, p)
                    self.assertEqual(get(other, "/health")[0], 200)
                self.assertEqual((data / ORIGIN_FILE).read_bytes(), marker)
            with GameServer(data, True) as second:
                port, err = second.result()
                self.assertIsNone(err)
                self.assertEqual(port, p)
                self.assertEqual(get(port, "/?offline=1")[0], 200)
                self.assertEqual((data / ORIGIN_FILE).read_bytes(), marker)


if __name__ == "__main__":
    unittest.main()
