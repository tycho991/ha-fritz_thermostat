# Tasks

## 1. Teilfehler

- [x] 1.1 `set_schedule`: `previous` und `failed` bei Teilfehler mit Antwort (Design-Entscheidungen 1, 2); prüfen: Tests in `tests/test_services.py` mit und ohne Antwort, sowie alle Ziele gescheitert
- [x] 1.2 `get_schedule`: Teilergebnis mit `failed`; prüfen: Tests mit einem und mit allen Zielen gescheitert

## 2. Gleichzeitiges Schreiben und unerwartete Daten

- [x] 2.1 `timer_lock` in Coordinator, Schalter und `set_schedule`; prüfen: Test, in dem `set_schedule` während des Lesens des Schalters startet und der neue Plan stehen bleibt
- [x] 2.2 `_switches` tolerant; prüfen: Tests in `tests/test_schedule.py` mit Eintrag ohne `time`, Nicht-Objekt und Nicht-Liste

## 3. Abschluss

- [x] 3.1 README (de/en) und CHANGELOG; prüfen: Einträge vorhanden
- [x] 3.2 `pytest`, `ruff check`, `ruff format --check`, `openspec validate fix-schedule-robustness --strict`; prüfen: alles grün

## Workflow follow-up

- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
