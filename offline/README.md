# Wurst City für Windows – Offline
Der vollständige x64-Installer enthält Electron, den Python-Laufzeitordner, den echten Spielserver und alle eingecheckten Spielassets. Nach dem einmaligen Download und der Installation startet die App ohne Browserfenster, Render, Python-Installation oder Internetzugang. Persönliche Spiel-/Kontodaten liegen im Anwendungsdatenordner, nicht im Installationsordner.

**Umfang:** Die lokale Classic-Welt und freies Spiel. Die geografische Miami-Karte lädt Geodaten online; Online-Multiplayer und Radio-Streaming sind in diesem Offline-Paket nicht verfügbar. Es wird keine externe Musik heruntergeladen.

Die GitHub-Action baut den Installer auf Windows, installiert ihn in einem isolierten Runner und prüft das tatsächliche WebGL-Spiel ohne externe Renderer-Requests. Erst nach bestandener Spielprüfung erstellt die Action einen versionsgebundenen Preview-Release. Das Paket ist nicht code-signiert; dies ist eine Testversion, keine als vertrauenswürdig signierte allgemeine Distribution.

Lokal mit Python: `python offline/start_local.py`. Der Server bindet ausschließlich an 127.0.0.1 und gibt seinen zufälligen Port in der Ausgabe aus. Die normale Desktop-App öffnet das Spiel selbst.

## Automatischer Windows-Start
`offline/start-wurst-city.ps1` sucht die neueste vollstaendige, veroeffentlichte Wurst-City-Windows-Preview bei GitHub, auch wenn sie als Pre-release markiert ist. Die EXE wird vor der Installation gegen SHA-256 geprueft. Bei fehlendem Internet oder einem nicht verfuegbaren Update wird das bereits installierte Spiel gestartet. Spielstaende liegen weiterhin im bestehenden Anwendungsdatenordner. Die erste Installation benoetigt Internet.

Neue Kartendaten werden erst nach Integration in den lokalen Spielmodus und einem erfolgreich getesteten neuen Windows-Release automatisch ausgeliefert. Die Veröffentlichung eines beliebigen Code-Commits allein ersetzt den Windows-Release nicht.
