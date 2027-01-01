"""Regression tests for the actual emitted Wurst City grass and resolution code.

Run: COAST_ACCOUNT_DB=:memory: python -B -m unittest test_wc_runtime_fidelity
Requires Node.js (the bundled Acorn parser is accessed with --expose-internals).
The grass ground sampler is a deterministic synthetic mask; these are CPU/code
regressions, not measured graphics-device FPS or screenshots.
"""
import os
import pathlib
import re
import subprocess
import unittest

os.environ.setdefault("COAST_ACCOUNT_DB", ":memory:")
from server import HTML, PEACEFUL_HTML

ROOT = pathlib.Path(__file__).resolve().parent


class RuntimeFidelityTests(unittest.TestCase):
    def check_runtime(self, html):
        js = max(re.findall(rb"<script(?: [^>]*)?>(.*?)</script>", html, re.S), key=len)
        subprocess.run(["node", "--check"], input=js, cwd=ROOT, check=True)
        for script in ("test_wc_grass_fidelity.cjs", "test_wc_resolution_fidelity.cjs"):
            subprocess.run(
                ["node", "--expose-internals", str(ROOT / script)],
                input=js,
                cwd=ROOT,
                check=True,
                timeout=180,
            )

    def test_main(self):
        self.check_runtime(HTML)

    def test_peaceful(self):
        self.check_runtime(PEACEFUL_HTML)


if __name__ == "__main__":
    unittest.main()
