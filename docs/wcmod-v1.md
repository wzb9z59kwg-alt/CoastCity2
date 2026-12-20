# WCMod v1 — CORE #17

Local prototype, not a released Workshop. No external dependencies for the Python
validator, Workshop manager or local browser preview.

## Creating a mod

Save UTF-8 JSON with extension `.wcmod`, maximum 64 KiB:

```json
{
  "version": 1,
  "id": "rainy-city",
  "name": "Regen in Wurst City",
  "changes": [
    {"kind": "weather", "preset": "rain"},
    {"kind": "skin", "target": "jannick", "color": "#D98336"}
  ]
}
```

All fields are mandatory; extra fields, duplicate JSON keys, duplicate change
targets, executable data, unknown kinds and non-finite numeric literals fail
validation. IDs: lowercase ASCII letters, digits, underscore or hyphen,
1–48 characters, starting with letter/digit. Names/labels/titles: 1–80 visible
characters (no control/format/surrogate characters, not blank). 1–64 changes.

| Kind | Fields (in addition to kind) |
| --- | --- |
| weather | preset: clear, rain or fog |
| vehicle, skin | target: trusted ID; color: six-digit hex with # |
| map | target: trusted ID; label: text |
| mission | target: trusted ID; title: text |

Prompt for an AI: “Produce only WCMod v1 JSON with the above fields, using
the trusted IDs supplied by Wurst City, no scripts, URLs or additional keys.”

## Local preview

```sh
python -m unittest discover -s tests -v
python wcmod_preview.py
```

Open http://127.0.0.1:8765. The demo catalog is **not** the real game
catalog: it exposes city-car, jannick, central-plaza and welcome. Imported
mods are inactive; activating creates a declarative overlay, deactivating or
removing restores the relevant original layer. Conflicting active targets
are rejected atomically; exports reproduce the validated original bytes.
Session memory is limited to 32 installed mods and resets on process exit.

## Multiplayer and remaining integration

Only SHA-256 digests explicitly approved by trusted server configuration
can be used in a multiplayer overlay. A changed file needs fresh approval.
A multiplayer overlay fails closed if any active mod is unapproved.
The engine must use the vanilla state on failure, not a previous untrusted
overlay. The loopback demo has no approval list and no public endpoints.
It is intended for a single developer session, not a shared hosting service.

Still required: integration into the real game/target catalog and HUD,
per-player durable storage and save compatibility, server-side online
authorization and moderation/publication/reporting workflow, gameplay
and real-device tests. Do not mount the preview in production. No deployment
or merge until review and studio approval.
