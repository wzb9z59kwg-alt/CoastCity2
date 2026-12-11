# München – 11.12.2026

Offline-Importer vorhanden. Neuer räumlicher Index mit 256-m-Zellen, Straßenabschnitten, gemeinsamen Knoten bei identischen Koordinaten und gleicher Ebene, Gebäudegrundriss-Referenzen über Zellgrenzen. Test mit synthetischen Daten: 6 Knoten, 4 Kanten, getrennte Brückenebene, negative Koordinaten und Gebäude über Zellgrenze bestanden. Keine echten München-Daten im Test. Keine vollständige OSM-Knotenidentität, keine Fahrtrichtungslogik, keine Polygonkollision oder Renderer-Anbindung; Chunk-Index ist noch kein Laufzeit-Streaming.

Datenzugriff: Geofabrik Oberbayern, Overpass und Geoportal München per HTTPS versucht; alle DNS-Auflösung fehlgeschlagen. Vorgesehene OSM-Lizenz ODbL 1.0, https://www.openstreetmap.org/copyright. Keine Google-Daten. Kein Spielstart, keine Befahrbarkeitsprüfung, keine Veröffentlichung. Nur munich-map-import geändert, keine neuen Kosten.
