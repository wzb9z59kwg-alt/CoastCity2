# Wurst City V14 — Boston-inspirierte Gesamtkarte (archiviert)

Wiederhergestellter Spielstand vom 31.12.2026: der **eigene** 50 × 40 km große, von Boston inspirierte Wurst-City-Straßenplan (kein maßstabsgetreuer Boston-Import). Auf Nutzerwunsch vom 31.12. wird diese Karte nicht mehr im Menü angeboten. Alte Links leiten auf die ursprüngliche spielbare Inselwelt um. Dateien und bisherige Arbeit bleiben als Archiv erhalten.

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


## Originalmaterialien und Nahbereichsgeometrie (V14 Material-Update)

Die neue Pipeline gilt für **jede** 512-m-Kachel der gesamten Karte, nicht für ein gesondertes Testviertel. Das wieder verfügbare, vom Nutzer gelieferte unreduzierte Original-GLB enthält passende Geometrie für 383 der 389 tatsächlich verwendeten Modelle. 1.718.384 Originaldreiecke sind in sieben komprimierten Detail-Packs (ca. 8,2 MB) mit Originalfarben und Materialkennzeichnungen enthalten. Die 1-cm-Quantisierung nutzt die bereits bestehenden Modellabmessungen (Skalenabweichung unter 0,001 %); Gelände, Straßen, Gebäudefußabdrücke und Kollisionen bleiben unverändert. Die sechs nicht auffindbaren Modelle behalten ihre bisherigen geometrischen LODs. Vollständige Originaltürme/Häuser werden auf hoher Qualität bis 55 m, mobil bis 32 m gestreamt, danach kommen die kompakten LODs zum Einsatz; ein begrenzter GPU-Cache verhindert unbegrenztes Wachstum. Der Original-GLB enthält keine Texturbilder: Ziegel, Putz/Stein, Glas, Metall, Asphalt und Boden werden mit Originalfarben und den vorhandenen prozeduralen Materialshadern dargestellt.

- Die ursprünglichen Einzelhalme aus dem 10×10-m-Gras-GLB wurden als gemessene 7-Punkt/5-Dreiecke-Blattgeometrie übernommen. Jeder Halm ist einzeln positioniert, gedreht, gefärbt und gebogen. Die Nahbereichs-Dichte wird am Spieler ausgerichtet, ohne Gras auf dem Asphalt, Gehweg, Wasser oder in Gebäuden. Gras enthält adaptive, mobile LODs, nicht alle 250.000 Originalhalme gleichzeitig je 100 m².
- Beidseitige echte Straßenlaternen mit Mast, ausgerichtetem Ausleger, Leuchtenkopf, kleinem Kollisionskreis und nächtlichen additiven Lichtpools, nicht nur aufgemalte Symbole. Baum-/Tür-/Straßenkorridore werden berücksichtigt. Zusätzliche deterministische Originalbäume auf geeigneten Grünflächen. Neue Straßenmaske verwendet den Tile-Halo, damit Gehwege und Gras keine Nachbarstraßen überdecken.
- Detaillierte Gebäudemodelle und Bäume werden auch beim Nahbereichs-Schattenpass berücksichtigt. Alle 389 kompakten Modelle erhalten Oberflächenmaterialien; 258 monochrome Modelle zusätzlich geometrische Fensterdetails als LOD.
- Tests: `python -m unittest -v test_wc_original_detail test_wc_frontages test_wc_landmarks`; `node --expose-internals test_wc_large_world.cjs HTML_assembled.js`; `node --expose-internals test_wc_landscape.js HTML_assembled.js`. Die vollständige WebGL-Spielsession auf Safari und die Bildqualität des tatsächlichen WebGL-Shaders sind weiterhin offen. Ein Offline-Cycles-Rendering verwendet die tatsächlichen exportierten V14-Geometrien und Original-Lookdev-Materialien, ist kein WebGL-Screenshot.

Die tatsächlichen Straßenknoten mit mehreren Zufahrten erhalten eine gemeinsame Asphaltfläche aus den zugeschnittenen Zufahrtskanten. Dadurch werden deckungsgleiche asphaltierte Kreuzungsflächen vermieden und Mittellinien innerhalb von Kreuzungen ausgespart.

## Spielstart und Stadtleben – echte PC-Fehler, 31.12.2026
- Live in der Windows-Offline-Version eb4bff7 gesehen: Straßenrand-Start, transparente/fehlende Fassadendreiecke, frei stehende Dekotüren und keine sichtbaren normalen Verkehrsautos oder Fußgänger.
- Kameraflug deaktiviert: Freies Spiel beginnt ohne Überflug; alter Einführungs-Cut/Sleep wird beim bewussten Spielstart übersprungen.
- Der Start liegt nun auf einem freien Gehweg bei (2646,695; −188,123), Kachel (5,−1). Geprüft: 1,15 m Abstand zur Fahrbahnkante, 287 Gebäude in der Kachel; Start blickt entlang der Straße, nicht auf den Asphalt.
- Die alte Verkehrsregel verlangte mindestens 18 m lange Einzelstücke; beide überprüften Kacheln enthielten **null** solche Straßenstücke. Jetzt werden kurze Stücke und zusammenhängende Gehwegabschnitte berücksichtigt. In der neuen Startkachel erzeugte der tatsächlich zusammengesetzte JS-Runtime-Test 22 Fußgänger innerhalb von 120 m und 15 Verkehrsautos innerhalb von 150 m. Das ist eine Simulations-/Spawn-Prüfung, noch kein neuer Windows-Screenshot.
- Die bereits bereitgestellten 383 vollständigen Originalmodelle haben Vorrang. Beim Laden oder wenn ein Originalmodell fehlt, erscheint im Nahbereich anstelle eines dreieckigen Löcher-LOD eine geschlossene, farbige Ersatzhülle. Die künstlichen freien Dekotüren wurden entfernt; begehbare Gebäude verwenden weiterhin die geprüften, straßenseitigen Eingangspunkte.
- Der vollständige Windows-Spieltest nach Aktualisierung ist der nächste Schritt.
