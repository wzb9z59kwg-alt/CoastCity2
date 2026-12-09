# COAST CITY – HYPERREALISM
ONE WORLD. INFINITE POSSIBILITIES.

Basis: `17c8dd6a0a2daedd452266a62860390a05dec3fe` (V49.1). Nur Entwicklungsbranch; kein Deploy. Keine neuen Assets oder Kosten. Commit: siehe Git-Historie dieses Eintrags.

| Nr. | Anforderung | Status (Remaster) |
|---|---|---|
| 1 | V49-Basis erhalten | Basis erhalten; Regression offen |
| 2 | PBR/Rendering | Teilimplementierung: prozeduraler GGX/Schlick-Materialpass, Mikro-Normalen und nasse Rauheit; Browserprüfung offen |
| 3 | Höhen/Tiefen und Straßenebenen | Offen |
| 4 | Stadtviertel | Offen |
| 5 | Lizenzierte Assets | Offen |
| 6 | Natur | Offen |
| 7 | Wasser | Offen |
| 8 | Wetter | Offen |
| 9 | Fahrzeugphysik | Offen |
| 10 | Fahrzeugauswahl | Offen |
| 11 | Animationen | Offen |
| 12 | NPCs | Offen |
| 13 | Innenräume und Türen | Offen |
| 14 | Aktivitäten | Offen |
| 15 | Zufallsereignisse | Offen |
| 16 | Wirtschaft | Offen |
| 17 | Multiplayer | Offen |
| 18 | 3D-Audio | Offen |
| 19 | Kamera/Steuerung | Offen |
| 20 | HUD/Map | Offen |
| 21 | Fotomodus | Offen |
| 22 | Performance | Teilimplementierung: Distanz-Fade des neuen Materialpasses; FPS ungemessen |
| 23 | Bugfixes | Offen |
| 24 | Tests | Teiltest: Python-Syntax und Anker-Fixture bestanden; Browser-Test noch ohne Ergebnis |
| 25 | Gesamtwelt | Offen |

**Colliderpflicht:** offen; in diesem Commit keine Geometrie- oder Kollisionsänderungen. Bestehende Hitboxen bleiben unverändert.

**Assetquellen/Lizenzen:** keine externen Dateien hinzugefügt; prozeduraler eigener Code. Bestehende Assets nicht neu auditiert.

**Testbefund:** lokale Python-Syntax und Anker-Fixture der Materialpass-Implementierung bestanden; Chromium-Test hatte Timeout, kein vollständiger Serverimport oder Spieltest. WebGL-Shaderkompilierung, Solo, Online, Spawn, Tanz, Touch, FPS, Kollisionen ausstehend. Rückfall auf Originalshader bei Compilerfehler, alternativ `?materials=legacy`. Nicht veröffentlicht.
