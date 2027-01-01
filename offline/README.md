# Wurst City für Windows – Offline
Der vollständige x64-Installer enthält Electron, den Python-Laufzeitordner, den echten Spielserver und alle eingecheckten Spielassets. Nach dem einmaligen Download und der Installation startet die App ohne Browserfenster, Render, Python-Installation oder Internetzugang. Persönliche Spiel-/Kontodaten liegen im Anwendungsdatenordner, nicht im Installationsordner.

**Umfang:** Die lokale Classic-Welt und freies Spiel. Die geografische Miami-Karte lädt Geodaten online; Online-Multiplayer und Radio-Streaming sind in diesem Offline-Paket nicht verfügbar. Es wird keine externe Musik heruntergeladen.

Die GitHub-Action baut den Installer auf Windows, installiert ihn in einem isolierten Runner und prüft das tatsächliche WebGL-Spiel ohne externe Renderer-Requests. Erst nach bestandener Spielprüfung erstellt die Action einen versionsgebundenen Preview-Release. Das Paket ist nicht code-signiert; dies ist eine Testversion, keine als vertrauenswürdig signierte allgemeine Distribution.

Lokal mit Python: `python offline/start_local.py`. Der Server bindet ausschließlich an 127.0.0.1 und gibt seinen zufälligen Port in der Ausgabe aus. Die normale Desktop-App öffnet das Spiel selbst und speichert ab dieser Version ihren einmal gewählten Port in `save/origin-port-v1.txt`. Browser-Spielstände und Einstellungen verwenden dadurch auch nach Neustarts dieselbe lokale Adresse. Der Installations- und Updatevorgang darf den Anwendungsdatenordner nicht ersetzen.

Ist der gewählte Port belegt oder die Datei ungültig, bricht der Start verständlich ab, statt still zu einer neuen Adresse ohne sichtbaren Spielstand zu wechseln. Die Datei nicht löschen und die Spieldaten nicht zurücksetzen. Ältere Offline-Versionen nutzten wechselnde Ports; bereits früher angelegte Browser-Spielstände an anderen lokalen Adressen werden durch diese Änderung nicht automatisch übertragen. Sie bleiben im bestehenden App-Profil, sofern sie dort noch vorhanden sind; sichere den gesamten Anwendungsdatenordner vor einem gezielten Wiederherstellungsversuch.

## Automatischer Windows-Start
`offline/start-wurst-city.ps1` sucht die neueste vollstaendige, veroeffentlichte Wurst-City-Windows-Preview bei GitHub, auch wenn sie als Pre-release markiert ist. Die EXE wird vor der Installation gegen SHA-256 geprueft. Bei fehlendem Internet oder einem nicht verfuegbaren Update wird das bereits installierte Spiel gestartet. Spielstaende liegen weiterhin im bestehenden Anwendungsdatenordner. Die erste Installation benoetigt Internet.

Neue Kartendaten werden erst nach Integration in den lokalen Spielmodus und einem erfolgreich getesteten neuen Windows-Release automatisch ausgeliefert. Die Veröffentlichung eines beliebigen Code-Commits allein ersetzt den Windows-Release nicht.
