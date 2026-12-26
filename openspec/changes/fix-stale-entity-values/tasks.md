# Tasks

## 1. Entitäten

- [x] 1.1 Number lädt ohne Zeiträume neu; prüfen: Test, in dem die Box keine Zeiträume mehr hat und der neue Wert erscheint
- [x] 1.2 Binary Sensor liefert `null` bei veraltetem Stand; prüfen: Test nach Ablauf von 25 Minuten
- [x] 1.3 Karte zeigt „nicht verfügbar“; prüfen: Browser gegen `ha-dev` mit abgefangenen Aufrufen, sonst Syntaxprüfung und `node --test`
- [x] 1.4 `describe_error` in `number.py`; prüfen: Test mit langer Fehlerantwort

## 2. Abschluss

- [x] 2.1 CHANGELOG; prüfen: Einträge vorhanden
- [x] 2.2 `pytest`, `ruff check`, `ruff format --check`, `node --test`, `openspec validate fix-stale-entity-values --strict`; prüfen: alles grün

## Workflow follow-up

- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
