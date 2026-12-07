# Tasks

Unabhängig von anderen Changes. Browserprüfungen laufen gegen `ha-dev` mit abgefangenen Aufrufen: Es wird nichts auf die Box geschrieben. Uhrzeiten werden im Browser mit einer überschriebenen `Date.now` nachgestellt.

## 1. Zeit in der Zeitzone

- [x] 1.1 `weekdayMinute(ms, timeZone)` in `model.js` (Design-Entscheidung 1); prüfen: Tests in `tests/frontend/model.test.mjs` für Berlin (Montag 00:00, Sonntag 23:59, Zeitumstellung im März), New York gegen Berlin und UTC

## 2. Anzeige im Raster

- [x] 2.1 Feste Zeilen im Raster, Band und Klasse `today` mit `aria-current="date"` (Design-Entscheidungen 2 und 3); prüfen: im Browser ist nur die heutige Zeile hervorgehoben, Zeilen und Blöcke stehen wie vorher, auch bei leerem und deaktiviertem Plan und mit ungespeicherten Änderungen
- [x] 2.2 Linie je Spur, Marke in der Achse, `_placeNow()` mit `--now` und Ausblenden der Achsenzahlen (Design-Entscheidungen 2, 3 und 5); prüfen: Szenarien *Uhrzeit anzeigen*, *Achsenzahl unter der Uhrzeit* und *Block unter der Linie*, in hellem und dunklem Theme, Breite 360 und 1280 Pixel
- [x] 2.3 Minutentakt mit `setTimeout`, `visibilitychange` und Aufräumen in `disconnectedCallback`, Tageswechsel nicht während des Ziehens (Design-Entscheidung 4); prüfen: Szenarien *Linie rückt weiter*, *Mitternacht*, *Ziehen über einen Minutenwechsel*, *Fokus bleibt*, *Ziehen über Mitternacht* und *Seite war im Hintergrund*; nach dem Schließen des Dialogs der Karte mit Regler rechnet die Karte im Takt nichts mehr

## 3. Doku und Integrationsprüfung

- [x] 3.1 README (en/de) unter *Funktionen*, `docs/cards.md` und `docs/cards.de.md` beim Wochenraster, CHANGELOG unter *Unreleased* (*Added*); prüfen: Einträge vorhanden, Texte de/en gleichbedeutend
- [x] 3.2 Dialog der Karte mit Regler in `ha-dev`; prüfen: Szenario *Dialog der Karte mit Regler*, keine Fehler in der Browser-Konsole
- [x] 3.3 `node --test 'tests/frontend/*.test.mjs'`, `.venv/bin/python -m pytest -q`, `ruff check .`, `ruff format --check .` und `openspec validate add-today-in-schedule --strict`; prüfen: alles grün

## Workflow follow-up

- Screenshots `assets/card*.png` und `assets/guide/*` bei Gelegenheit neu aufnehmen, damit sie die Hervorhebung zeigen.
- Nach den Prüfungen Test-Dashboard entfernen und `ha-dev` stoppen.
- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
