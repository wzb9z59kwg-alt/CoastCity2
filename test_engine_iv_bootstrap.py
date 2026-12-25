"""Regression tests for the extracted bootstrap patch module."""
import unittest
from pathlib import Path
from engine_iv_bootstrap import apply_iv_bootstrap


class BootstrapTests(unittest.TestCase):
    def test_real_game_html(self):
        html = Path(__file__).with_name("index.html").read_bytes()
        result = apply_iv_bootstrap(html)
        self.assertIn(b"function ccIVRim(", result)
        self.assertIn(b"function ccIVRestoreHP(", result)
        self.assertIn(b"hpMax:500", result)
        self.assertNotEqual(html, result)

    def test_missing_legacy_anchor_fails(self):
        with self.assertRaisesRegex(RuntimeError, "IV wheel patch mismatch"):
            apply_iv_bootstrap(b"<html></html>")

    def test_duplicate_wheel_anchor_fails(self):
        html = Path(__file__).with_name("index.html").read_bytes()
        anchor = b"function carMesh(suv,levels=null,entryOpen=false){"
        with self.assertRaisesRegex(RuntimeError, "IV wheel patch mismatch"):
            apply_iv_bootstrap(html + anchor)

    def test_repeated_application_fails(self):
        html = Path(__file__).with_name("index.html").read_bytes()
        with self.assertRaises(RuntimeError):
            apply_iv_bootstrap(apply_iv_bootstrap(html))


if __name__ == "__main__":
    unittest.main()
