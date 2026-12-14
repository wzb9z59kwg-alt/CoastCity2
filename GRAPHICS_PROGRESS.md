# Caventra IV — Grafikentwicklung

## 2026-12-14 — Tag 1
- Ausgangspunkt: `8f588066` (ursprünglicher Intro-Kamerapfad, Anti-Flacker-Maßnahmen).
- Grafikcommit: `9a609e9c6f5d669203133e6747adb345f9a3a79a`.
- Neue weltkoordinatenbasierte Fassadenalterung für Mauerwerk und Beton: vertikale Schmutzspuren, unregelmäßige Flecken, dunklere Sockel und verstärkte Verwitterung bei Regen. Entfernungsausblendung 28–95 m; keine neuen Texturen, Meshes oder Draw Calls. Beide Spielvarianten erhalten denselben Shader-Patch.
- Tests: 4.545 numerische Stichproben der Dämpfungsformel, Faktor 0,77887–1; ab 95 m neutral. Einfügeanker im Python-Quelltext geprüft; Laufzeitprüfung verlangt genau einen Anker je HTML-Variante. Kein echter GLSL-Compiler-/Browser-/iPad-Test in diesem Durchlauf; visuelle Wirkung noch nicht bestätigt.
- Render Auto-Deploy ist deaktiviert; keine Veröffentlichung ausgelöst. Map, Intro-Pfad, Multiplayer und Spielstände nicht geändert.
- Offen: vollständige HTML-Assemblierung, WebGL1/2-Shaderkompilierung, Vergleichsaufnahmen, iPad-FPS und Intro-Flackertest; weitere Material-, Licht- und Umgebungsverbesserungen.
