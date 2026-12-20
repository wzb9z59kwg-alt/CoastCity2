"""Session-local WCMod lifecycle; only produces declarative overlays.

Engine integration must supply its real target catalog and trusted approval
hashes, and apply only the returned overlay (never execute uploaded data).
"""
import copy
import hashlib
import threading
from wcmod_validation import validate, ModError

MAX_MODS = 32
TARGET_KINDS = ("vehicle", "skin", "map", "mission")


def key_for(change):
    return change["kind"], change.get("target", "")


class Workshop:
    def __init__(self, targets, approved_digests=()):
        # Catalog and approval list come from trusted engine/server config,
        # not from a mod file or a client request.
        self._targets = {kind: frozenset(targets.get(kind, ())) for kind in TARGET_KINDS}
        self._approved = frozenset(approved_digests)
        self._mods = {}
        self._active = set()
        self._lock = threading.RLock()

    def import_mod(self, raw):
        mod = validate(raw)
        for change in mod["changes"]:
            kind = change["kind"]
            if kind in TARGET_KINDS and change["target"] not in self._targets[kind]:
                raise ModError("unknown target: " + kind + "/" + change["target"])
        digest = hashlib.sha256(raw).hexdigest()
        with self._lock:
            old = self._mods.get(mod["id"])
            if old:
                if old[1] != digest:
                    raise ModError("mod ID already installed; remove it first")
                return self._describe(mod["id"])
            if len(self._mods) >= MAX_MODS:
                raise ModError("mod library full")
            self._mods[mod["id"]] = (mod, digest, raw)
            return self._describe(mod["id"])

    def _get(self, mod_id):
        if type(mod_id) is not str or mod_id not in self._mods:
            raise ModError("unknown mod")
        return self._mods[mod_id]

    def _describe(self, mod_id):
        mod, digest, _ = self._get(mod_id)
        return {
            "mod": copy.deepcopy(mod),
            "digest": digest,
            "active": mod_id in self._active,
            "onlineApproved": digest in self._approved,
        }

    def list_mods(self):
        with self._lock:
            return [self._describe(mid) for mid in sorted(self._mods)]

    def activate(self, mod_id, *, multiplayer=False):
        with self._lock:
            mod, digest, _ = self._get(mod_id)
            if multiplayer and digest not in self._approved:
                raise ModError("mod is not server-approved")
            proposed = self._active | {mod_id}
            self._overlay(proposed, multiplayer=multiplayer)
            self._active = proposed
            return self._describe(mod_id)

    def deactivate(self, mod_id):
        with self._lock:
            self._get(mod_id)
            self._active.discard(mod_id)
            return self._describe(mod_id)

    def remove(self, mod_id):
        with self._lock:
            self._get(mod_id)
            self._active.discard(mod_id)
            del self._mods[mod_id]

    def export(self, mod_id):
        with self._lock:
            return self._get(mod_id)[2]

    def _overlay(self, selected, *, multiplayer):
        result = []
        seen = set()
        for mod_id in sorted(selected):
            mod, digest, _ = self._get(mod_id)
            if multiplayer and digest not in self._approved:
                raise ModError("active mod is not server-approved")
            for change in mod["changes"]:
                key = key_for(change)
                if key in seen:
                    raise ModError("active mods conflict at " + "/".join(key))
                seen.add(key)
                result.append(copy.deepcopy(change))
        return result

    def overlay(self, *, multiplayer=False):
        """Return a fresh overlay or fail closed; engine uses vanilla on error."""
        with self._lock:
            return self._overlay(self._active, multiplayer=multiplayer)
