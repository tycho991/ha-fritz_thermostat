# Tasks

Unabhängig von den übrigen Changes. Browserprüfungen laufen gegen `ha-dev` mit abgefangenen Aufrufen: Es wird nichts auf die Box geschrieben.

## 1. Speichern in der Thermostat-Karte

- [x] 1.1 `samePlan` und `afterSave` in `model.js` (Design-Entscheidungen 1 und 2); prüfen: Tests in `tests/frontend/model.test.mjs` für berührende Blöcke, Verbindung über Sonntag/Montag, Dauerkomfort, verschiedene Pläne sowie jede Zeile der Tabelle in Design-Entscheidung 2
- [x] 1.2 `_awaitingSave`, `_syncDrafts` und `_save` darauf umstellen (Design-Entscheidung 2); prüfen: im Browser mit nachgestellten Sensor-Zuständen die drei Szenarien der Spec (berührende Blöcke, Phasenwechsel, weiter bearbeiten) und normales Speichern
- [x] 1.3 CHANGELOG unter *Unreleased* (*Fixed*); prüfen: Eintrag vorhanden

## 2. Dialog der Regler-Karte

- [x] 2.1 Fehler mit der Zurück-Taste im Browser nachstellen und das Ergebnis in `docs/fritzbox-timer-notes.md` bei der Prüfung der Regler-Karte festhalten; prüfen: Ergebnis (nachstellbar oder nicht) steht dort
- [x] 2.2 `disconnectedCallback`, Fokus nur im Dokument, Abbruch in `_open` (Design-Entscheidung 3); prüfen: im Browser beide Szenarien der Spec, dazu ✕, Escape und Tipp neben den Dialog mit Fokus zurück auf dem Symbol, Breite 360 und 1280 Pixel
- [x] 2.3 CHANGELOG unter *Unreleased* (*Fixed*); prüfen: Eintrag vorhanden

## 3. Integrationsprüfung

- [x] 3.1 `node --test 'tests/frontend/*.test.mjs'`, `.venv/bin/python -m pytest -q`, `ruff check .`, `ruff format --check .` und `openspec validate fix-card-edge-cases --strict`; prüfen: alles grün, keine Fehler in der Browser-Konsole

## Workflow follow-up

- Nach den Prüfungen Test-Dashboard entfernen und `ha-dev` stoppen.
- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
