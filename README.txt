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
