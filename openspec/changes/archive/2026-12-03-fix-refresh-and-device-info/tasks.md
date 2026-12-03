# Tasks

Unabhängig von den übrigen Changes. `harden-box-connection` ändert ebenfalls `ScheduleCoordinator._async_update_data`; den zweiten der beiden auf dem ersten aufsetzen.

## 1. Geräte getrennt lesen

- [x] 1.1 `DeviceCoordinator` mit Registry-Aktualisierung, Setup-Reihenfolge, `RuntimeData`, Diagnostics; `_async_load_devices` aus dem `ScheduleCoordinator` entfernen (Design-Entscheidung 1); prüfen: `tests/test_device_info.py` auf den neuen Coordinator umgestellt und grün, neuer Test: nach 10 Minuten wird gelesen, nach `set_schedule`, Schalter, Urlaubsaktion und Urlaubstemperatur nicht
- [x] 1.2 Hersteller nur über die Registry (Design-Entscheidung 2); prüfen: Tests für „FRITZ!“ über ein Neuladen mit nicht lesbarer Geräteübersicht und für „AVM“ bei neuem Gerät ohne Übersicht
- [x] 1.3 README (en/de) und `bug_report.yml` nennen „FRITZ!DECT 301 (von der Box als FRITZ!Smart Thermo 301 gemeldet)“ in der jeweiligen Sprache; CHANGELOG unter *Unreleased*; prüfen: `grep -rn "Smart Thermo 301"` findet alle drei Dateien

## 2. Aktionen und Number

- [x] 2.1 `device_ains` an allen vier Stellen (Design-Entscheidung 3); prüfen: Test in `tests/test_services.py` mit fremdem Gerät mit dreiteiliger Kennung im Ziel-Bereich, der ohne die Änderung mit `ValueError` scheitert; `tests/test_groups.py` bleibt grün
- [x] 2.2 `async_refresh()` in `ThermostatPresetNumber` (Design-Entscheidung 4); prüfen: Test in `tests/test_number.py` mit zwei Änderungen kurz nacheinander gegen einen Mock, der die Werte speichert: nach dem zweiten Aufruf zeigt die Entität sofort den neuen Wert
- [x] 2.3 CHANGELOG unter *Unreleased* (*Fixed*) für 2.1 und 2.2; prüfen: Einträge vorhanden

## 3. Integrationsprüfung

- [x] 3.1 `.venv/bin/python -m pytest -q`, `ruff check .`, `ruff format --check .` und `openspec validate fix-refresh-and-device-info --strict`; prüfen: alles grün
- [x] 3.2 `ha-dev` starten (nur lesend); prüfen: Geräteseiten zeigen Hersteller, Modell und Firmware nach Start und nach Neuladen unverändert, keine Fehler im Log

## Workflow follow-up

- Per Pull Request nach `main` mergen, sobald der Nutzer das verlangt.
- Change mit `/opsx:archive` archivieren.
