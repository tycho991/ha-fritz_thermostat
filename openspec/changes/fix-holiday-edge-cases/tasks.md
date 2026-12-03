# Tasks

Unabhängig von den übrigen Changes.

## 1. Regeln

- [x] 1.1 Vorlauf-Regel in `validate_period`, Texte von `holiday_too_far` en/de, README (en/de) zur Prüfung (Design-Entscheidung 1); prüfen: Tests in `tests/test_holiday.py`: 1.–10. Dezember 2027 am 2. Dezember 2026 abgelehnt, Ende genau ein Jahr voraus angenommen, eine Stunde mehr abgelehnt, 29. Februar als Ende, Weihnachten über den Jahreswechsel angenommen; `test_every_holiday_error_is_translated` grün
- [x] 1.2 Beendete Zeiträume aus dem Ergebnis entfernen (Design-Entscheidung 4); prüfen: Tests in `tests/test_holiday_services.py`: fünfter Zeitraum mit einem beendeten angenommen, gleiche Kalendertage im nächsten Jahr mit neuem Jahr gemerkt, `clear_holidays` ohne `start` löscht auch beendete, `end_absence` schreibt nichts

## 2. Genaues Löschen

- [x] 2.1 `clear_holidays` mit Datum und Uhrzeit, Beschreibung en/de, README (en/de) (Design-Entscheidung 2); prüfen: Tests mit zwei Zeiträumen am selben Tag (nur der genannte weg), mit reinem Datum (beide weg), mit nicht passender Uhrzeit (Meldung nennt Datum und Uhrzeit)
- [x] 2.2 *Entfernen* in der Karte sendet den genauen Beginn (Design-Entscheidung 3); prüfen: `node --test 'tests/frontend/*.test.mjs'` grün mit einem Test, der `serviceTime` aus einem Zeitraum in `Europe/Berlin` bildet; im Browser gegen `ha-dev` mit abgefangenen Aufrufen enthält `clear_holidays` `start` mit Uhrzeit
- [x] 2.3 CHANGELOG unter *Unreleased*: *Fixed* für die drei Fehler samt Hinweis auf alte Zeiträume, *Changed* für `clear_holidays`; prüfen: Einträge vorhanden

## 3. Integrationsprüfung

- [x] 3.1 `.venv/bin/python -m pytest -q`, `ruff check .`, `ruff format --check .`, `node --test 'tests/frontend/*.test.mjs'` und `openspec validate fix-holiday-edge-cases --strict`; prüfen: alles grün
- [x] 3.2 Nur mit ausdrücklicher Freigabe des Nutzers für ein benanntes Thermostat: in `ha-dev` zwei Zeiträume am selben Tag anlegen und einen in der Karte entfernen, danach aufräumen; prüfen: auf der Box bleibt genau der andere, Ergebnis in `docs/fritzbox-timer-notes.md`. Ohne Freigabe überspringen und das im Bericht nennen

## Workflow follow-up

- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
