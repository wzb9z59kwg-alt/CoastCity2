"""Ordered pipeline, diagnostic and real-HTML regression tests."""
import unittest
from pathlib import Path
from engine_patch_pipeline import PATCH_STAGES, EnginePatchError, apply_engine_patches


class EnginePipelineTests(unittest.TestCase):
    def test_order(self):
        stages = (("first", lambda data: data + b"A"),
                  ("second", lambda data: data + b"B"))
        self.assertEqual(apply_engine_patches(b"", stages), b"AB")

    def test_fail_closed_and_preserve_cause(self):
        called = []
        def broken(data):
            raise RuntimeError("missing anchor")
        def later(data):
            called.append(True)
            return data
        with self.assertRaisesRegex(EnginePatchError, "broken: missing anchor") as ctx:
            apply_engine_patches(b"", (("broken", broken), ("later", later)))
        self.assertIsInstance(ctx.exception.__cause__, RuntimeError)
        self.assertEqual(called, [])

    def test_reject_invalid_result(self):
        with self.assertRaisesRegex(EnginePatchError, "bad: stage did not return bytes"):
            apply_engine_patches(b"", (("bad", lambda data: None),))

    def test_reject_non_bytes(self):
        with self.assertRaises(TypeError):
            apply_engine_patches("html", ())

    def test_unique_stages(self):
        names = [name for name, _ in PATCH_STAGES]
        self.assertEqual(len(names), 23)
        self.assertEqual(len(names), len(set(names)))

    def test_real_game_matches_sequential_stages(self):
        html = Path(__file__).with_name("index.html").read_bytes()
        expected = html
        for _, stage in PATCH_STAGES:
            expected = stage(expected)
        actual = apply_engine_patches(html)
        self.assertEqual(actual, expected)
        self.assertIn(b"const cc103Shoot=shoot;", actual)
        self.assertIn(b"const ccAlexRingRamp=", actual)


if __name__ == "__main__":
    unittest.main()
