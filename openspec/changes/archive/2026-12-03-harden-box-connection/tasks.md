# Tasks

Unabhängig von den übrigen Changes. `fix-refresh-and-device-info` ändert ebenfalls `ScheduleCoordinator._async_update_data`; den zweiten der beiden auf dem ersten aufsetzen.

## 1. API-Client

- [x] 1.1 Anfragen mit einem Lock nacheinander ausführen, Schleife mit zwei Versuchen (Design-Entscheidung 1); prüfen: neuer Test in `tests/test_api.py` mit zwei gleichzeitigen Anfragen nach Ablauf der Sitzung (genau eine neue Anmeldung, beide gelingen), der ohne die Sperre fehlschlägt; vorhandene Tests zu erneuter Anmeldung und fehlenden Rechten bleiben grün
- [x] 1.2 `ValueError` in `_request` und `login` als `FritzConnectionError`, `get_unit_config` verlangt ein Objekt (Design-Entscheidung 2); prüfen: Tests für HTML mit Status 200, ungültige Zeichen, leere Konfiguration und unvollständige Challenge; Config-Flow-Test mit kaputter Challenge ergibt `cannot_connect`
- [x] 1.3 Verhalten der Aufrufer bei unlesbarer Antwort; prüfen: Test in `tests/test_schedule_coordinator.py` (ein Thermostat behält den Stand, das andere ist neu) und in `tests/test_services.py` (zweites Ziel geschrieben, Meldung nennt das erste)

## 2. Fristen und Log

- [x] 2.1 Frist im Presets-Coordinator (Design-Entscheidung 3); prüfen: Tests in `tests/test_number.py`: nach 5 Minuten Ausfall behalten die Entitäten ihren Wert, nach mehr als 10 Minuten sind sie `unavailable`, nach der Rückkehr wieder verfügbar; `test_keep_last_value_on_transient_connection_error` bleibt grün
- [x] 2.2 Frist je Thermostat im `ScheduleCoordinator` (Design-Entscheidung 3); prüfen: Tests mit zwei Thermostaten: nach 20 Minuten behält das gestörte seinen Stand, nach 30 Minuten sind nur dessen Zeitplan-Entitäten nicht verfügbar, nach der Rückkehr wieder verfügbar
- [x] 2.3 Log nur zu Beginn und Ende (Design-Entscheidung 4); prüfen: Test mit fünf Fehlern und einem Erfolg findet genau eine Warnung und eine Meldung zum Ende, für beide Coordinator
- [x] 2.4 README (en/de): Abschnitt zum Verhalten bei Ausfällen; CHANGELOG unter *Unreleased* (*Changed* für die Fristen, *Fixed* für Sitzung und unlesbare Antworten); prüfen: Fristen im Text stimmen mit `const.py` überein

## 3. Integrationsprüfung

- [x] 3.1 `.venv/bin/python -m pytest -q`, `ruff check .`, `ruff format --check .` und `openspec validate harden-box-connection --strict`; prüfen: alles grün
- [x] 3.2 `ha-dev` mit der echten Box nur lesend eine halbe Stunde laufen lassen; prüfen: keine Fehler und keine erneute Anmeldung im Log, Netzwerk des Containers für 12 Minuten trennen macht die Komfort-Entitäten `unavailable`, danach kommen sie zurück

## Workflow follow-up

- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
