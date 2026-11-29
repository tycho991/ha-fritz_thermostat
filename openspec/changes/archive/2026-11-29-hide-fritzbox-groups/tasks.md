# Tasks

Baut auf `add-schedule-entities` auf (Branch `feature/weekly-schedule`). Alle Gruppen lassen sich ohne Zugriff auf die Fritzbox umsetzen, nur 4.2 braucht die echte Box.

## 1. Gruppen in der API erkennen

- [x] 1.1 `get_units()`, `thermostats_from_units()` und `groups_from_units()` in `api.py`, `get_thermostats()` darauf umstellen (Design-Entscheidung 1); prüfen: Tests in `tests/test_api.py` mit einer Antwort aus Regler, Gruppe (`isGroupUnit`), Gruppe nur mit `unitType: thermostatGroup` und Steckdose: nur der Regler ist Thermostat, beide Gruppen stehen mit Namen in den Gruppen; bestehende API-Tests bleiben grün
- [x] 1.2 `ThermostatPresetsCoordinator` nutzt `get_units()` und hält die Gruppennamen in `groups`, auch beim Behalten des letzten Stands (Design-Entscheidung 2); `conftest.py` mockt `get_units` mit Regler und Gruppe; prüfen: Test, dass für die Gruppe kein Gerät und keine Entität entsteht (Spec-Szenario „Box mit Gruppen“), Config-Flow-Test mit Gruppe in der Antwort grün, gesamte Suite grün

## 2. Geräte aufräumen

- [x] 2.1 Beim Setup Geräte gemeldeter Gruppen vom Config-Entry lösen (Design-Entscheidung 3); prüfen: Test mit vorab registriertem Gruppen-Gerät samt Entität: nach dem Setup sind Gerät und Entität weg, das Regler-Gerät mit seinen Entitäten besteht
- [x] 2.2 `async_remove_config_entry_device` (Design-Entscheidung 4); prüfen: Tests, dass das Löschen für ein nicht gemeldetes Gerät (gelöschter Regler, gelöschte Gruppe) klappt und für einen gemeldeten Regler abgelehnt wird

## 3. Attribut und Dokumentation

- [x] 3.1 Attribut `fritzbox_group` am Sensor *Zeitplan*, Übersetzung des Attributnamens de/en (Design-Entscheidung 5); prüfen: Tests in `tests/test_sensor.py` für Regler mit Gruppe (Name) und ohne (`None`), hassfest ohne Befund
- [x] 3.2 Gruppennamen in den Diagnostics; prüfen: Diagnostics-Test enthält die Gruppe
- [x] 3.3 README (en/de): Abschnitt zu Fritzbox-Gruppen (nicht als Geräte, Mitglieder eigenständig, Fritzbox-Oberfläche zeigt den Plan der Gruppe, Räume über Bereiche und `set_schedule` mit `area_id`, *Gerät löschen*); CHANGELOG mit **Breaking** unter *Changed* und den Ergänzungen unter *Added*; prüfen: Attributname und Beispiel im README stimmen mit den Tests überein

## 4. Integrationsprüfung

- [x] 4.1 Gesamte Testsuite, Linting, hassfest und `openspec validate hide-fritzbox-groups --strict`; prüfen: alles grün, CI-Workflows `Tests` und `Validate` auf dem Branch grün (HACS-Job erst bei öffentlichem Repo)
- [x] 4.2 Echttest in `ha-dev` (Gruppen waren auf der Box schon gelöscht; das automatische Entfernen gemeldeter Gruppen deckt nur der Unit-Test aus 2.1 ab): nach dem Update verschwinden die Gruppen-Geräte, die die Box noch meldet; auf der Box gelöschte Gruppen lassen sich über *Gerät löschen* entfernen; `fritzbox_group` stimmt mit der Fritzbox überein; prüfen: Geräteliste in `ha-dev` zeigt nur Regler, Ergebnis in `docs/fritzbox-timer-notes.md` ergänzt

## Workflow follow-up

- Mit `add-weekly-schedule-actions` und `add-schedule-entities` per Pull Request nach `main` mergen.
- Change mit `/opsx:archive` archivieren; daraus entsteht `openspec/specs/fritzbox-groups/spec.md`.
