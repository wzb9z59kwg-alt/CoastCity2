import hashlib
import json
import unittest

from wcmod_validation import ModError
from wcmod_workshop import Workshop, MAX_MODS


def raw(mid="weather", changes=None, name="Test mod"):
    return json.dumps({"version": 1, "id": mid, "name": name,
                       "changes": changes if changes is not None else
                       [{"kind":"weather","preset":"rain"}]}).encode()


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {"vehicle": ["car"], "skin": ["jannick"],
                        "map": ["park"], "mission": ["delivery"]}
        self.ws = Workshop(self.catalog)

    def test_import_preview_no_implicit_activation(self):
        data = raw()
        item = self.ws.import_mod(data)
        self.assertFalse(item["active"])
        self.assertEqual(self.ws.overlay(), [])
        self.assertEqual(self.ws.export("weather"), data)
        item["mod"]["changes"].clear()
        self.assertEqual(len(self.ws.list_mods()[0]["mod"]["changes"]), 1)

    def test_activation_deactivation_removal(self):
        self.ws.import_mod(raw())
        self.ws.activate("weather")
        self.assertEqual(self.ws.overlay(), [{"kind":"weather","preset":"rain"}])
        self.ws.overlay()[0]["preset"] = "fog"
        self.assertEqual(self.ws.overlay()[0]["preset"], "rain")
        self.ws.deactivate("weather")
        self.assertEqual(self.ws.overlay(), [])
        self.ws.activate("weather")
        self.ws.remove("weather")
        self.assertEqual(self.ws.list_mods(), [])
        self.assertEqual(self.ws.overlay(), [])

    def test_conflict_is_atomic(self):
        self.ws.import_mod(raw("one"))
        self.ws.import_mod(raw("two", [{"kind":"weather","preset":"fog"}]))
        self.ws.activate("one")
        with self.assertRaises(ModError):
            self.ws.activate("two")
        self.assertTrue(self.ws.list_mods()[0]["active"])
        self.assertFalse(self.ws.list_mods()[1]["active"])
        self.assertEqual(self.ws.overlay()[0]["preset"], "rain")

    def test_online_requires_server_approved_exact_file(self):
        data = raw()
        self.ws.import_mod(data)
        with self.assertRaises(ModError):
            self.ws.activate("weather", multiplayer=True)
        self.ws.activate("weather")
        with self.assertRaises(ModError):
            self.ws.overlay(multiplayer=True)
        approved = Workshop(self.catalog, [hashlib.sha256(data).hexdigest()])
        approved.import_mod(data + b" ")
        with self.assertRaises(ModError):
            approved.activate("weather", multiplayer=True)
        approved.remove("weather")
        approved.import_mod(data)
        approved.activate("weather", multiplayer=True)
        self.assertEqual(len(approved.overlay(multiplayer=True)), 1)

    def test_compatibility_and_duplicate_ids(self):
        with self.assertRaises(ModError):
            self.ws.import_mod(raw(changes=[{"kind":"skin","target":"missing","color":"#000000"}]))
        self.ws.import_mod(raw())
        self.assertEqual(self.ws.import_mod(raw()), self.ws.list_mods()[0])
        with self.assertRaises(ModError):
            self.ws.import_mod(raw(name="Changed"))

    def test_capacity(self):
        for i in range(MAX_MODS):
            self.ws.import_mod(raw("mod-"+str(i)))
        with self.assertRaises(ModError):
            self.ws.import_mod(raw("overflow"))
        self.assertEqual(len(self.ws.list_mods()), MAX_MODS)

    def test_invalid_leaves_state_unchanged(self):
        for data in [b"{}", raw(changes=[{"kind":"weather","preset":"rain"}]*2),
                     raw(name="  "), raw(name="direction\u202e"),
                     raw(changes=[{"kind":"weather","preset":"rain","admin":True}])]:
            with self.assertRaises(ModError):
                self.ws.import_mod(data)
        self.assertEqual(self.ws.list_mods(), [])

    def test_multiple_kinds(self):
        changes = [{"kind":"vehicle","target":"car","color":"#123456"},
                   {"kind":"skin","target":"jannick","color":"#abcdef"},
                   {"kind":"map","target":"park","label":"Testpark"},
                   {"kind":"mission","target":"delivery","title":"Testauftrag"}]
        for c in changes:
            self.ws.import_mod(raw(c["kind"], [c]))
            self.ws.activate(c["kind"])
        self.assertCountEqual([c["kind"] for c in self.ws.overlay()], [c["kind"] for c in changes])


if __name__ == "__main__":
    unittest.main()
