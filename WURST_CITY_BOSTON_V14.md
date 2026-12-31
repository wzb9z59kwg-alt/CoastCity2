# Wurst City V14 — Boston-inspirierte Gesamtkarte

Wiederhergestellter Spielstand vom 31.12.2026: der **eigene** 50 × 40 km große, von Boston inspirierte Wurst-City-Straßenplan (kein maßstabsgetreuer Boston-Import). Aufruf im Spielmenü über „WURST CITY - GESAMTKARTE (50 x 40 km)“ oder `/?world=wurst`.

Die unveränderte Original-Kartendatei enthält 123.454 Straßenrandgebäude, 389 verwendete Gebäudemodellvarianten, 84.226 Straßensegmente und 250 Landdreiecke. 22 falsch orientierte Gebäude wurden gedreht; 24 Fassadenorientierungen bleiben ungeklärt. Das Flughafenmodell V4 ist in 32 Streaming-Kacheln enthalten; Straßenanbindung ist im Kartendatensatz vorhanden. Der lokale Tile-Server verwendet die vorhandenen user-eigenen Modelle in vereinfachten Streaming-LOD-Paketen, nicht das vollständige Original-GLB mit unveränderten hochauflösenden Texturen.

Die bestehende Classic-Welt bleibt erhalten; die Gesamtkarte startet als separates freies Spiel. Die neue Karte ist **noch nicht für Multiplayer freigegeben**. Original-Ovalhafen und Original-Stuntpark sind als farbige, gekachelte GLB-Geometrie ergänzt: Hafen an der östlichen Küste (18600, −2133,33 m), Stuntpark auf der Nordostinsel (15000, −8200 m). Zufahrten verlängern vorhandene Straßen bis zu den Originalmodell-Eingängen. Das Hafenbecken wird von der Landfläche ausgespart. Kollisionsphysik für die neuen Spezialobjekte und Stuntrampen erfordert noch einen WebGL-Spieltest. Eine vollständige WebGL-Spielsession auf Safari/iPad und Ghostwall-Prüfung aller Gebäude sind noch offen.

## Regressionstests

- `python -m py_compile server.py wc_world_data.py`
- `python -m unittest -v test_wc_world_data test_wc_world_http`
- `node --check` der zusammengesetzten Haupt- und Friedlich-JavaScript-Dateien
- `node --expose-internals test_wc_large_world.cjs HTML.js` mit dem aus `server.HTML` extrahierten Hauptscript (drei repräsentative Kacheln).

Keine externen Karten-API-Anfragen notwendig; die Welt lädt ihre metrischen Kacheln vom Wurst-City-Server.


## Dichte beidseitige Stadtfronten

Die zusätzliche, deterministisch aus dem Original-Straßennetz generierte Datei `wc_world_frontages.json.gz` ergänzt 169.747 Gebäude aus vorhandenen Originalmodellvarianten. Häuser, Straßen und Inselkonturen der Basiskarte bleiben unverändert. Gesamt: 293.201 Gebäude. 75.486 von 76.557 ursprünglich bebauten Straßenabschnitten (98,6 %) weisen Gebäude auf beiden Seiten auf (vorher 149). Abgelehnte Grundstücke bleiben insbesondere an Kreuzungen, Hindernissen und Küsten frei. Die Generierung prüft rotierte Gebäudegrundrisse gegen vorhandene und neu gesetzte Gebäude, Straßen-/Gehwegkorridore sowie Landgrenzen. Die Laufzeit lädt nur die Kacheln in der Umgebung. Neue Häuser landen im gleichen Kollisionsindex wie die Originalgebäude; korrekte Vorderseiten zeigen zur Straße.

Beidseitige 2-m-Gehwege mit 15-cm-Bordstein, unterbrochen an Kreuzungen, Original-Straßenbäume mit Stamm-Kollisionsfläche und gebündelten Fern-LOD-Silhouetten und Bodenmaske für einzelne kameranahe Grashalme. Die V14-Grasmaske berücksichtigt Straßen, Gehwege, Gebäude, Wasser und reservierte Anlagen auch an Kachelgrenzen. Vollständige Spielfahrt und iPad-Performance sind weiterhin separat zu prüfen.
