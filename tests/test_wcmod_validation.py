import json
import unittest
from wcmod_validation import validate, ModError

class ValidationTests(unittest.TestCase):
    def test_valid(self):
        for change in [{"kind":"weather","preset":"rain"},{"kind":"vehicle","target":"car","color":"#123456"},{"kind":"skin","target":"jannick","color":"#abcdef"},{"kind":"map","target":"park","label":"Park"},{"kind":"mission","target":"job","title":"Delivery"}]:
            mod = {"version":1,"id":"demo","name":"Demo","changes":[change]}
            self.assertEqual(validate(json.dumps(mod).encode()),mod)
    def test_invalid(self):
        base = {"version":1,"id":"demo","name":"Demo","changes":[{"kind":"weather","preset":"rain"}]}
        for patch in [{"version":True},{"version":2},{"id":"../x"},{"admin":True},{"changes":[]},{"changes":[{"kind":"script","code":"alert(1)"}]},{"changes":[{"kind":"weather","preset":"rain","money":100}]},{"changes":[{"kind":"vehicle","target":"car","color":"url(x)"}]},{"changes":base["changes"]*65}]:
            with self.subTest(patch=patch), self.assertRaises(ModError):
                validate(json.dumps(dict(base,**patch)).encode())
        for raw in [b"", b" "*65537, b"\xff", b'{"a":1,"a":2}', b'NaN', b'[]', b'['*2000+b']'*2000]:
            with self.assertRaises(ModError):
                validate(raw)

if __name__ == "__main__":
    unittest.main()
