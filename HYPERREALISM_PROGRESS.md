# COAST CITY – HYPERREALISM
ONE WORLD. INFINITE POSSIBILITIES.

Basis: `17c8dd6a0a2daedd452266a62860390a05dec3fe` (V49.1). Nur Entwicklungsbranch; kein Deploy. Keine neuen Assets oder Kosten. Commit: siehe Git-Historie dieses Eintrags.

| Nr. | Anforderung | Status (Remaster) |
|---|---|---|
| 1 | V49-Basis erhalten | Basis erhalten; Regression offen |
| 2 | PBR/Rendering | Teilimplementierung: prozeduraler GGX/Schlick-Materialpass, Mikro-Normalen, nasse Rauheit, fensterweise Lichtzustände und Glas-/Vorhangstruktur; Browserprüfung offen |
| 3 | Höhen/Tiefen und Straßenebenen | Offen |
| 4 | Stadtviertel | Teilimplementierung: drei Außenstadt-Architekturstile, vierseitige Fenster/Fassaden, Fußabdruck-/Küstenprüfung; Spieltest offen |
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
| 23 | Bugfixes | Teilimplementierung: Browser-Lebenszyklus und sicherer Solo-Checkpoint; Gerätetest offen |
| 24 | Tests | Teiltest: 200 Fenstervarianten geprüft; Browser ohne WebGL-Kontext |
| 25 | Gesamtwelt | Offen |

**Colliderpflicht:** offen; in diesem Commit keine Geometrie- oder Kollisionsänderungen. Bestehende Hitboxen bleiben unverändert.

**Assetquellen/Lizenzen:** keine externen Dateien hinzugefügt; prozeduraler eigener Code. Bestehende Assets nicht neu auditiert.

**Testbefund:** lokale Python-Syntax und Anker-Fixture der Materialpass-Implementierung bestanden; Chromium-Test hatte Timeout, kein vollständiger Serverimport oder Spieltest. WebGL-Shaderkompilierung, Solo, Online, Spawn, Tanz, Touch, FPS, Kollisionen ausstehend. Rückfall auf Originalshader bei Compilerfehler, alternativ `?materials=legacy`. Nicht veröffentlicht.

## PROJECT LIVING METROPOLIS – Iteration 1

- Bestehende physische Fensterflächen erhalten deterministische Materialvarianten je Fenster und Fassadenachse; kein neuer Collider oder Eingriff in Türen. Neue Shader-Berechnung: warmes/kühles Licht mit unterschiedlich gestaffelter Aktivierung, Fresnel-Skyreflexion, dezente Verschmutzung und angedeutete Vorhänge/Jalousien. Keine echten Innenräume; diese bleiben offen. Legacy-Modus bleibt verfügbar.
- Quellen: eigener prozeduraler Code, keine Downloads, keine neuen Kosten.
- Verifiziert: Original-HTML enthält zwei Glazing-Anker und einen Setup-Anker; der Fenster-Shader-Anker stammt aus dem vorhandenen Serverpatch 27. JS-Test mit 200 Fenstervarianten: alle im vorgesehenen Materialbereich, 200 unterschiedliche Werte. Lokaler Chromium-Versuch: WebGL1 und WebGL2-Kontext nicht verfügbar. Kein Render-/Spieltest, keine FPS-Messung, keine Freigabe. Frühere Testangaben sind nicht durch ein vollständiges Testprotokoll belegt.
- Commit: siehe Git-Historie; öffentliche Branches unverändert. Restliche Living-Metropolis-Anforderungen (vollständiges Referenzviertel, echte Höhen, neue Geometrie, Verkehr, Einwohner, Streaming und Synchronisierung) offen.

## Living Metropolis – Iteration 2: Außenstadt-Fassaden

- Bestehender cc41Build-Generator nutzt cc50CityBuilding: drei Material-/Fassadenstile, vierseitige Fenster mit individuellen Materialwerten, Rahmen, Fensterbänke, Sockel, horizontale Gesimse und Eckprofile. Keine neuen Gebäudegruppen oder Innenräume. Alle Bauteile bleiben im bisherigen Gebäude-AABB; Höhen- und Fußabdruck-Collider werden gemeinsam erzeugt. Zusätzliche Straßenabstands- und Küsten-Eckprüfung vor dem Bau. Tür nur Fassade, nicht als betretbar gekennzeichnet.
- Keine externen Assets oder Kosten. Commit siehe Git-Historie. Ankerprüfung vor Änderung bestanden. Browser-/Kollisionstest noch offen; nicht veröffentlicht. Berge/Tunnel, Verkehr, vollständiges Referenzviertel und fiktive Militärbasis bleiben offen.

## Living Metropolis – Iteration 3: KAYA KICKS und Musik

- Zusätzlicher Schuhladen auf geeignetem, ungenutztem Bestandsgebäude pro Region (wenn verfügbar), fünf kaufbare Artikel über bestehende Waren-/Kassensysteme, eigenes Schild, Innenausstattung mit Schuhmodellen, Sitzbänken und Ladentheke. Keine bestehenden Läden ersetzt. Möbelgrundflächen registriert; keine separate physische Einzelkollision für Ware auf Regalen.
- Unterschiedliche Bodenmaterialfarben für bestehende Ladentypen; keine vollständige individuelle Architektur. Musikmodus folgt Rennen, Flug, Verfolgung, schneller Fahrt, Küste, Industrie und Ladentypen; vorhandenes Radio und Stummschaltung bleiben erhalten. Eigene prozedurale Geometrie und vorhandener Synthesizer, keine externen Assets oder Kosten.
- Geprüft: acht exakte Anker jeweils einmal im unveränderten index.html vorhanden, keine direkten identischen Anker in server.py. Bei Inkompatibilität bleibt vorheriger HTML-Stand unverändert. Kein Browser-/Audio-/Kollisionstest, kein Deploy. Echtes Durchsichtglas, neue Automodelle und Classic-Flugauto, alle übrigen Stadtziele offen.

## Iteration 4 – Browser-Lebenszyklus

- Bestehendes Spiel speichert bei visibilitychange/pagehide einen sicheren lokalen Solo-Spielstand über releaseSave; keine Online-Snapshots. Versteckte Frames überspringen Simulation/Rendering; bei Rückkehr werden Zeitakkumulator, FPS-Fenster und Eingaben zurückgesetzt. Bei WebGL-Verlust wird die Schleife angehalten und ein sicherer Checkpoint versucht; bei Wiederherstellung Neustart der Seite statt Verwendung ungültiger GPU-Ressourcen. Fortsetzen über vorhandenen Continue-Menüpunkt, nicht automatisch; aktive Missionen und Online-Zustand sind nicht vollständig wiederherstellbar. Keine neuen Assets/Kosten.
- Test: JS-Mock für zwei Checkpoint-Ereignisse, zwei Timing-Resets und Online-Ausschluss bestanden. Exakte Anker geprüft. Safari/WebGL, Ladezeiten, Screenshots und vollständige Regression weiterhin offen; keine Veröffentlichung. Commit siehe Git-Historie.

## Iteration 5 – Sportwagen-Räder

- Commit `11ecc19493c20fbc28e75391f0708b6edfcc1664`: prozedurale Bremsscheiben, farbige Bremssättel und fünf Radbefestigungen für beide bestehenden Sportwagenmodelle. Einmaliger Mesh-Aufbau im bestehenden Cache; keine zusätzlichen Draw Calls beabsichtigt. Keine Änderung an Fahrphysik oder Collider; Details innerhalb der bestehenden Radbreite. Keine externen Assets/Kosten.
- Prüfung: Quellanker jeweils eindeutig; Laufzeitpatch überspringt bei abweichendem HTML-Anker. Kein Serverstart, WebGL- oder Fahrtest durchgeführt; Sichtbarkeit der Details und tatsächliche Performance offen. Keine Veröffentlichung. Punkt 2/10 teilweise bearbeitet, keine vollständige Abnahme.

## Iteration 6 – Straßenrandbebauung, Verkehr und Tageszyklus

- Code-Commit `7bd2469c006b44f7b0002a135fb50d8ba2e58634`: bis zu 96 zusätzliche prozedurale Gebäude in zuvor überwiegend baumbestandenen Außenstadt-Chunks entlang vorhandener Straßen; Platzierungsprüfung für Land, Küste, Straßenabstand, Gebäudeabstand und Stuntpark; Mesh und Gebäude-AABB gemeinsam registriert. Keine vollständige Randbebauung und keine München-Daten importiert.
- Nahverkehrsziel 30 → 38, ohne höheres globales Fahrzeuglimit; Start zunächst 30, Nachfüllen über vorhandenen Refresh. Tagesphase 1080 von 1440 Sekunden, Nachtphase 360 Sekunden; gemeinsame realHour-Funktion für Uhr und Beleuchtung. Bestehende Wettermodi bleiben erhalten. Keine neuen Assets oder Kosten.
- Quellanker eindeutig und Commit erneut gelesen; reine Zeitformel für Wertebereich, Anfangszeit und Periodizität geprüft. Kein Serverstart, keine WebGL-, Kollisions-, Netzwerk-, Safari- oder Ladezeitmessung. Zahl tatsächlich platzierter Gebäude ungemessen. Keine öffentliche Freigabe. München-Import, Jahreszeiten, weitere Wunschzettel-Funktionen offen.

## Iteration 7 – Fassaden-Geometrie und Fenster-Tiefen

- Code-Commit `896eea2dae2855e650cd5a19ab41ec6bad27bc79`: vorhandener `cc50CityBuilding`-Generator mit gestaffelten Rahmen-, Glas- und Strebenebenen statt deckungsgleicher Vorderflächen; zusätzliche Sockelleisten, Fensterstürze für Stil 0, horizontale Fensterstreben für Stil 2 und Dachprofile für Stil 0/1. Gebäudepositionen und registrierte AABB unverändert; geschlossene Fassadentüren bleiben geschlossen.
- 45 JS-Geometrie-Fixtures über 3 Stile, 5 Höhen und 3 Breiten mit Tiefe 16 geprüft: alle Quader positiv, endlich und innerhalb der bisherigen Gebäude-AABB; max. 739 Quader in einer Fixture. Dies ist kein Bewegungs-/Kollisionstest. Separater lokaler VTK/EGL-Render von drei Gebäuden aus der Generatorgeometrie erstellt (mit vereinfachten Materialien und neutraler Präsentationsstraße); kein Gameplay-Screenshot. Chromium-WebGL2 weiterhin nicht verfügbar. Serverstart, Shader-, FPS-, Kollision-, Safari- und Multiplayer-Tests offen; keine Freigabe. Keine externen Assets oder Kosten.

## Iteration 8 – Vegetation und Gebäudeabstände

- Commit `69c8259effcdc290ad2485eb1bdfdc5d1326c750`: mehrschichtige asymmetrische Baumkronen im Außenstadtgenerator; Stamm-Collider unverändert. Quellstand erneut gelesen; Rendering und Performance offen.
- Commit `1208530b13f97209864e722bfd7dde6a6bdb4955`: zusätzlicher AABB-Abstandstest berücksichtigt die tatsächliche Breite und Tiefe des neuen Gebäudes sowie 2 m Abstand zu bestehenden registrierten Hindernissen. Vorherige Platzierungsregeln bleiben erhalten. Kann die Bebauungsdichte reduzieren; tatsächliche Gebäudezahl und Fahrbarkeit noch nicht gemessen.
- 144 synthetische JS-Prüffälle für den neuen Abstandstest bestanden; kein vollständiger Weltgenerator-, Browser-, Safari-, Multiplayer- oder FPS-Test. Keine externen Assets, keine Kosten, keine öffentliche Freigabe. Punkte 4, 6 und Hitboxpflicht teilweise bearbeitet, nicht abgenommen.

## Iteration 9 – Straßennahe Häuserzeilen (Grafikpriorität)

- Code-Commit `0ecc4dc7edd87fab67dea300440a77afc23b33a9`: deterministische zusätzliche Häuser entlang bestehender Straßen in North West, North Coast und Coral North (max. 40 je Viertel, 120 insgesamt), drei bestehende Fassadentypen mit unterschiedlichen Höhen, gruppierte 64-m-Mesh-Chunks. Küsten-Eckprüfung, konservativer Straßenabstand, Reservierungen (Flughafen, Park, Strand, Stuntpark) und Abstände zu vorhandenen AABB; Mesh und Gebäude-AABB gemeinsam registriert. Keine neuen Innenräume oder externen Assets, keine Kosten. Keine Änderung an Karte, Steuerung oder Netzwerkcode.
- Synthetischer JS-Test mit drei geraden Straßen: 114 Gebäude in 48 Chunks, bei gesperrter Straßenseite 57; deterministische Wiederholung, Abstand/Reservierung und 29.036 erzeugte Quader innerhalb zugehöriger Gebäude-AABB geprüft. Kein vollständiger Weltgeneratorlauf, kein Serverstart und kein WebGL-/Fahr-/FPS-Test in diesem Durchlauf. Tatsächliche Anzahl auf der Karte und Performance offen; keine öffentliche Freigabe. Fotorealismus nicht erreicht.

## Iteration 10 – Unterschiedliche Dachformen und Stadtarchitektur

- Code-Commit `4c198faf6c980d173afcaba1d5a4422048b38709`: bestehender Stadtgebäude-Generator erzeugt nun geneigte Satteldächer mit Giebelflächen, Flachdächer mit Attika und Dachtechnik sowie moderne Dachaufbauten; Stilindex auf drei gültige Varianten normalisiert (auch spätere Stadtteile). Alle neuen Dachflächen innerhalb bisheriger Gebäude-AABB, keine neue begehbare Dachebene. Eigenständige prozedurale Geometrie, keine externen Assets oder Kosten.
- 324 synthetische JS-Geometrie-Fixtures (9 Stilindizes, 6 Höhen, 3 Breiten, 2 Tiefen) bestanden; positive Quadermaße und Dachvertices innerhalb Gebäudegrenzen geprüft. Kein Server-/WebGL-/FPS-/Fahrtest. Kein Screenshot, keine öffentliche Freigabe. GTA Vice City (Original) als visuelles Mindestziel, GTA VI als langfristige Qualitätsreferenz; nicht als erreicht bewertet, keine fremden Spielassets übernommen.

## Iteration 11 – Sportwagen-Kabinen und Verglasung

- Code-Commit `fa65179ac0c5a2b41c1d1670a584707a6bba8cbc`: beide vorhandenen Sportwagen-Kabinen mit nach außen gerichteten Flächennormalen an Dach und Scheiben, integrierten schmalen dunklen Fensterpfosten und eigenständiger Fahrzeugverglasung (Material 4.0 statt Gebäudefenster 4.2). Keine Änderung am Kabinenumriss, Collider, Fahrverhalten oder Fahrzeug-Spawn. Eigener prozeduraler Code, keine externen Assets/Kosten.
- Synthetischer JS-Test beider Kabinen: 26 Quads auf endliche Koordinaten und nach außen gerichtete Normalen geprüft; je vier Glasflächen. Kein tatsächlicher Shader-/Render-/Fahrtest. Kein Screenshot, keine öffentliche Freigabe. Beta weiterhin nur bei bestandenen einschlägigen Tests; Grafikvergleich mit Classic offen.

## Iteration 12 – Fassadeneingänge

- Commit `fcba8b9ffccb43b1828f39a9c41661cf6bc6f74c`: geschlossene architektonische Eingänge mit zurückgesetztem Türblatt, seitlichen Rahmen, Sturz, Schwelle, Griff und Glasdetail bei modernem Stil. Keine neuen Interaktionen oder Collider; Geometrie innerhalb bisheriger AABB. Eigenständige prozedurale Geometrie, keine externen Assets/Kosten.
- 108 synthetische JS-Gebäudeprüfungen mit drei Stilen, sechs Höhen, drei Breiten und zwei Tiefen bestanden (positive Quadermaße, endliche Koordinaten, AABB-Grenzen). Kein WebGL-/Server-/Fahrtest, kein Screenshot, keine Freigabe. Punkte 2/4 teilweise implementiert, nicht abgenommen.


## Iteration 13 – lokale Spielstand-Sicherung

- Code-Commit `e342dd72e7ffae69fbba3008802973771b301e46`: sichere Solo-Spielstände alle fünf realen Sekunden statt 45 Spielsekunden, zusätzlicher Speicheraufruf nach Fahrzeugkauf und Pause; vorhandene Speicherkennung bleibt erhalten. Vorherigen gültigen Speicherstand als lokale Backup-Kopie behalten und bei ungültigem Hauptstand laden. Schreibfehler werden gemeldet; bestehende Sicherheitsbedingungen (keine laufenden Aufträge/Online-Sitzungen) bleiben erhalten. Kein serverseitiger Online-Spielstand und keine geräteübergreifende Synchronisierung.
- Sieben JS-Mock-Prüfungen bestanden: erster Speicherpunkt, Intervallgrenze, erneutes Speichern, Backup, unsicherer Spielzustand, Speicherfehler, Wiederherstellung. Sieben eindeutige Anker im Basis-HTML geprüft. Tatsächlicher Server-/Browser-/Reload-Test nicht möglich (lokale Umgebung ohne Netzwerkzugriff); Laufzeitanker nach historischer Patchkette noch unbestätigt. Keine öffentliche Freigabe dieses Commits. Eigener Code, keine externen Assets/Kosten; keine Geometrie-/Collideränderungen. Punkte 23/24 teilweise bearbeitet.


## Iteration 14 – lokaler Online-Geldstand (Hotfix)

- Code-Commit `4fb85b60367fec50ba69c7c072dcb928c9ddda01`: Bargeld, Bankguthaben, Garagenbesitz und eingelöste Meilensteine werden bei Online-Gastspiel mit demselben Namen im selben Browser wiederhergestellt. Geänderte Werte werden im Spiel spätestens beim nächsten 500-ms-Prüfintervall, beim Speicheraufruf, Verlassen, Verbindungsreset und pagehide/visibilitychange lokal geschrieben; vorherige gültige Daten als Backup. Kein serverseitiges Konto, keine geräteübergreifende Synchronisierung, keine Wiederherstellung laufender Online-Welt oder nicht gespeicherter Altbeträge. Solo-Speichermechanismus aus Iteration 13 speichert finanzielle Änderungen frühzeitig am sicheren Spielpunkt; negative Geldbeträge beim Laden nicht mehr auf null geklemmt.
- Zehn JS-Mock-Prüfungen bestanden: Solo unverändert, erster Online-Join, Bargeld/Bank/Garage, pagehide mit negativem Kontostand, erneuter Join mit gleichem Namen, Disconnect, abweichender Name, expliziter Speicheraufruf, Backup-Fallback, Speicherfehler. Basis-HTML-Anker geprüft. Keine echten Browser-/Mehrspieler-/Hardware-Tests, keine gemessene Speicherlatenz. Eigener Code, keine externen Assets/Kosten; keine Karten-/Collideränderungen. Punkte 16/23/24 teilweise bearbeitet.

## Iteration 15 – Fassaden-Serviceelemente

- Code-Commit `afbdde3c34c66f9abeb29e9fec07e74e35151c6f`: seitliche Regenfallrohre und Lüftungsgitter mit Lamellen im bestehenden cc50CityBuilding-Generator. Neue Geometrie innerhalb der bisherigen AABB beabsichtigt; Collider unverändert. Eigener Code, keine externen Assets oder Kosten.
- Eindeutiger Quellanker vor Commit geprüft. Kein Serverstart, keine Browser-, Geometrie- oder FPS-Tests durchgeführt. Keine Freigabe; GTA-IV-Niveau nicht nachgewiesen.
