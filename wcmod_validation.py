"""Strict declarative WCMod v1 parser. No execution or activation."""
import json
import re
import unicodedata

MAX_BYTES = 65536
MAX_CHANGES = 64
ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}", re.ASCII)
COLOR = re.compile(r"#[0-9a-fA-F]{6}")

class ModError(ValueError):
    pass

def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ModError("duplicate key")
        result[key] = value
    return result

def reject_constant(value):
    raise ModError("nonfinite number")

def fields(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ModError("unexpected or missing fields")

def string(value, limit):
    if type(value) is not str or not 1 <= len(value) <= limit or not value.strip() or any(unicodedata.category(c) in ("Cc", "Cf", "Cs") for c in value):
        raise ModError("invalid text")

def identifier(value):
    if type(value) is not str or not ID.fullmatch(value):
        raise ModError("invalid identifier")

def color(value):
    if type(value) is not str or not COLOR.fullmatch(value):
        raise ModError("invalid color")

def validate(raw):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_BYTES:
        raise ModError("invalid file size")
    try:
        mod = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ModError("invalid JSON") from exc
    fields(mod, ("version", "id", "name", "changes"))
    if type(mod["version"]) is not int or mod["version"] != 1:
        raise ModError("unsupported version")
    identifier(mod["id"])
    string(mod["name"], 80)
    changes = mod["changes"]
    if type(changes) is not list or not 1 <= len(changes) <= MAX_CHANGES:
        raise ModError("invalid change count")
    seen = set()
    for change in changes:
        if type(change) is not dict:
            raise ModError("invalid change")
        kind = change.get("kind")
        if kind == "weather":
            fields(change, ("kind", "preset"))
            if change["preset"] not in ("clear", "rain", "fog"):
                raise ModError("invalid weather")
        elif kind in ("vehicle", "skin"):
            fields(change, ("kind", "target", "color"))
            identifier(change["target"])
            color(change["color"])
        elif kind == "map":
            fields(change, ("kind", "target", "label"))
            identifier(change["target"])
            string(change["label"], 80)
        elif kind == "mission":
            fields(change, ("kind", "target", "title"))
            identifier(change["target"])
            string(change["title"], 80)
        else:
            raise ModError("unsupported change")
        key = (kind, change.get("target", ""))
        if key in seen:
            raise ModError("duplicate change target")
        seen.add(key)
    return mod
