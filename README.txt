COAST CITY – DOT KOOP 3.0 / LIVE COOP
=====================================
Vollständiges bestehendes Coast City mit zusätzlicher Dot-Steuerung und Chat.

START (Windows, Python 3.10+)
1. Alten Server schließen. ZIP vollständig in einen neuen Ordner entpacken.
2. START_TEST.bat starten; Serverfenster geöffnet lassen.
3. Im Browser http://localhost:8080/ öffnen, ONLINE SPIELEN drücken.
4. Dot oder einen zweiten Browser auf http://localhost:8080/dot öffnen lassen,
   dann „Als Dot beitreten“ drücken. Falls Dot einen anderen Computer benutzt,
   braucht er die tatsächlich erreichbare Adresse des Spielservers.
5. Chat: oben rechts CHAT öffnen, Nachricht eingeben, Senden oder Enter.
   Nachrichten erscheinen live bei allen verbundenen Spielern in der Lobby.
   Der Server hält nur die letzten 80 Nachrichten im Arbeitsspeicher;
   wenn kein menschlicher Spieler mehr online ist, endet die Lobby.

DOT-STEUERUNG
- 8 Richtungen; Tempo und Dauer wählbar, weich ein- und auslaufend.
- Blick links/rechts/hoch/runter, 180 Grad, zum Spieler schauen; weiche Drehung.
- Auch direkt in der 3D-Welt ziehen, um sich frei umzuschauen, selbst im Auto.
- Folgen versucht lokal um Hindernisse zu laufen und Türen zu erreichen.
  Es gibt keine vollständige Wegfindung; ggf. manuell steuern.
- Benutzen: normale Spielaktion, einschließlich Fahrzeug und Gegenständen.
- Tür / Ausgang: nahe an die Tür gehen, im Gebäude zum grünen Ausgang.
- Mitfahren: nahe zum stehenden Auto des menschlichen Spielers laufen,
  dann Mitfahren drücken. Das vorhandene Fahrer-/Beifahrersystem bleibt erhalten.
- Zusammen essen: beide im selben Café/Diner/Hafenrestaurant, nahe beieinander,
  jeweils mindestens $10, einer lädt ein, der andere bestätigt.
- Boxen, Zielen, Waffenrad, Angreifen: normale Arcade-Spielmechanik.
- Weitere Spielaktionen: Springen, Schubsen, Reden, Karte, Handy, Aktivitäten,
  Umgebungsaktionen, Tiere, Radio. Normale Spieloberfläche bleibt verfügbar.
- STOPP beendet die Bewegung, die Eingabe läuft kurz weich aus.
- Dot benutzt einen separaten lokalen Spielstand.
- Die alte 2D-Karte ist noch unter /dot-map verfügbar, ohne die neuen 3D-Funktionen.

GRENZEN / TESTS
Dot ist ein externer Bediener, keine automatisch im Spiel antwortende KI.
Er muss die Seite tatsächlich erreichen und Text lesen/eingeben können.
Bei einem Cloud-Browser bezeichnet localhost den Cloud-Computer, nicht deinen PC.
Der Server lauscht standardmäßig nur lokal; keine öffentliche Freigabe hinzugefügt.
Die bestehende OneWorld-Synchronisierung umfasst Spieler, Verkehr und Wetter;
NPCs, Story und viele Nebenaktivitäten sind weiterhin lokal pro Client.
Nicht alle Solo-Funktionen sind gemeinschaftlich synchronisiert.
Python- und JavaScript-Syntax sowie Server-Chat (beide Richtungen, Rollen,
Duplikate, Chat-Löschung bei Lobbyende) geprüft. Ein vollständiger 3D-Browsertest
war durch die Browser-Richtlinie der Testumgebung blockiert. Die Bewegung,
Türen, Fahrzeuge, Kämpfe, Café-Abläufe und Dot-Zugriff müssen im Zielbrowser
praktisch getestet werden. Kein Anspruch auf garantierte Kompatibilität.

HUMAN REALISM UPDATE
- Verfeinerte Figurenmodelle, Gesichtskonturen, Augen, Kleidung und Schuhe.
- Bewegungsabhängige Schrittzyklen und weiche Übergänge zwischen Stehen, Gehen und Laufen.
- Zeitbasierte Interpolation der Online-Figuren (auch Dot).
- Night Visibility und bisherige Spiel-/Chatfunktionen bleiben erhalten.
- JavaScript-Syntax geprüft; visuelle Prüfung im Spiel steht aus.

GAMEPLAY POLISH UPDATE
- Stufenlose Bewegungsvektoren: sanftes Beschleunigen, Abbremsen und Richtungswechsel.
- Blockierte Bewegungsachsen werden abgebremst; keine zusätzliche Bewegung durch Wände.
- Kamera weicht Hindernissen sofort aus und fährt anschließend weich zurück.
- Auch der menschliche Spieler kann sich im Auto per Maus umsehen; automatische Rückkehr nach 1,7 Sekunden.
- Reduzierte Lenksensibilität bei hohem Tempo und schnelleres Zentrieren.
- Neuer Geschwindigkeitstacho (km/h).
- Night Visibility, Human Realism, Multiplayer und Chat bleiben enthalten.
- Syntaxprüfung und isolierte Tests der Bewegungs-/Kamera-Logik bestanden; kein visueller WebGL- oder vollständiger Multiplayer-Test.

POLICE & SIREN UPDATE
- NPC-Fahrzeugkollisionen erzeugen keine neuen Fahndungssterne, auch nicht zeitverzoegert. Bestehende Fahndung und sonstige Ausloeser bleiben erhalten.
- Synthetische Sirene mit mehreren Obertoenen, Wail/Yelp-Frequenzverlauf, Entfernungsabfall, Stereo-Richtung, leichtem Dopplereffekt und Daempfung im Auto.
- Sirene folgt der naechsten aktiven Polizeieinheit; kein Sirenenton ohne aktive Einheit.
- Bestehende Lautstaerke- und Stummschaltung gelten weiterhin. Kein Audio-Download notwendig.
- Dot nutzt dieselbe Spielengine. Keine Aenderung am Server oder Multiplayerprotokoll.
- Syntax und isolierte Logiktests; keine visuelle oder akustische Live-Pruefung im Browser.

COAST CITY 6.0 - REALISMUS
- Filmische Farbabstimmung und leichte Randabdunklung.
- Reifenhaftung (bei Naesse weniger), Untersteuern, Handbremsen-Drift, 6-Gang-Automatik.
- Neuer Motorklang, Reifenquietschen, Gang-/Drehzahlanzeige.
- Kamerawackeln bei Aufprall und Tempo, Schrittbewegung zu Fuss.
- Headless-Browsertest (Solo). Ton nicht angehoert, Multiplayer nicht neu getestet.

COAST CITY 6.3
- Direktere Lenkung, drehende und einlenkende Raeder.
- Passanten weichen Autos aus, fliehen vor Schuessen und gruessen je nach Wetter/Uhrzeit (Regeln, kein Sprachmodell).
- ONLINE: braucht Python-Hosting (server.py, render.yaml). Umgebungsvariable LOBBY_PASSWORD setzt ein Passwort
  (Benutzername im Anmeldefenster beliebig). Statisches Hosting wie Tiiny Host: nur Solo.
- Dot: Adresse mit /dot oeffnen, "Als Dot beitreten". Ein Mensch muss zuerst online und im Freien sein.

COAST CITY 6.4
- Knopf AUSSEHEN: eigene Figur gestalten (zu Fuss; Mitspieler sehen die Auswahl noch nicht).
- 18 neue Passanten-Looks mit Kappen, Brillen, Rucksaecken, Schals, Taschen, kurzen Hosen.
- Passanten winken, schauen aufs Handy, helfen Verletzten, eilen bei Regen.


COAST CITY 6.5 - ONLINE POLISH
- Outfit/Standard-Avatar wird zwischen 3D-Spielern und Dot synchronisiert. Remote-Modelle werden pro Teilnehmer und LOD zwischengespeichert, beim Verlassen aufgeräumt.
- Dot und normaler Spieler haben getrennte lokale Look-Speicher; Standard-Look wiederherstellbar.
- Der Figuren-Editor pausiert Bewegungseingaben.
- Dot-Folgen prüft mehrere Wegpunkte und stabilisiert die Laufrichtung, keine vollständige Wegfindung.
- Netzwerk: 60 Sekunden Sitzungs-TTL, begrenzte Wiederholungen mit Wartezeit, Status im Chat. Bei abgelaufener Sitzung erneut beitreten.
- Render: kostenloser Webdienst, Frankfurt, Healthcheck /health. LOBBY_PASSWORD bleibt optional per Umgebung einstellbar.

COAST CITY 7.0 - HORIZONS EXPANDED
==================================
Aufbauend auf 6.5; bisherige Karten, Story, Fahrzeuge, Flugreisen, Polizei,
Charaktereditor, Chat und Dot-Protokoll bleiben im Code enthalten.
- V / KAMERA: Standard, weit, nah, Ego, Kino. Im Auto stilisierte Cockpit-Anzeige
  mit Tempo, Gang und Tank; kein vollstaendiges 3D-Cockpit.
- B / TEMPO: normal, gehen, schleichen (langsames Gehen), sprinten. Shift = Sprint.
  Ausdauer begrenzt Sprintdauer. Keine neue Kampf- oder Tarnmechanik.
- J / STADTFUEHRER: erreichbare Aussichtspunkte in den vier vorhandenen Regionen,
  GPS, $40 pro erstmalig besuchtem Ort, 7-Minuten-Tour mit $350 Abschlussbonus.
- Ocean Pier: animiertes Riesenrad, lokale virtuelle Rundfahrt per Kamera ($15).
- Zusaetzliche Hintergrundkulissen: Berge, Windraeder, Containerschiff.
- Golf-Putting und Darts als 2D-Minispiele im Stadtfuehrer, mit lokalen Rekorden.
- Wind-/Stadt-/Kuesten-Geraeusche, synthetische Vogel- und Nachtgeraeusche,
  kurze Blitze und Donner bei starkem Regen. Bestehende Audioeinstellungen bleiben.
- Dot sieht dieselbe Engine und hat die neuen Knoepfe. Dot muss weiterhin selbst
  durch einen erreichbaren Browser bedient werden. Keine automatische KI enthalten.
- Tourfortschritt und Rekorde sind lokal gespeichert; Tour, Riesenrad und Sport
  sind keine neu synchronisierten Mehrspieler-Aktivitaeten.
- JS-Syntax fuer alle Skripte und Python-Syntax geprueft. Isolierte JS-Tests
  fuer Kamera, Ausdauer, Tour, Speicherwerte, Golf, Darts und Riesenradbewegung;
  Server-Tests fuer Lobby, Dot-Beitritt, Chat und Outfits erfolgreich.
  Browsernavigation wurde mit ERR_BLOCKED_BY_ADMINISTRATOR abgelehnt.
  Kein echter 3D-Bild-, Klang- oder FPS-Test; nicht der vollstaendige GTA-V-Umfang.
