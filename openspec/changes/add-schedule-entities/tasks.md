# Tasks

Baut auf `add-weekly-schedule-actions` auf (Branch `feature/weekly-schedule`). Alle Gruppen lassen sich ohne Zugriff auf die Fritzbox umsetzen, nur 6.2 braucht die echte Box.

## 1. Phase und nächster Wechsel (`schedule.py`)

- [ ] 1.1 Reine Funktion für Phase, nächsten Wechsel (Minute der Woche) und nächste Phase aus Fritz-Liste und Minute der Woche ergänzen (Design-Entscheidung 1); prüfen: neue Tests in `tests/test_schedule.py` decken die Spec-Szenarien ab (innerhalb und außerhalb eines Fensters, Wochenwechsel So→Mo, nächster Wechsel in der Folgewoche, dauerhafter Komfort ohne nächsten Wechsel, unsortierte Liste und Liste mit wiederholtem Preset); der Test „keine HA-Imports“ bleibt grün

## 2. API und gemeinsame Fehlerbeschreibung

- [ ] 2.1 `set_timer(uid, mode, entries | None)` in `api.py` ergänzen, `set_weekly_timer` darauf umstellen (Design-Entscheidung 4); prüfen: Tests in `tests/test_api.py` für die Payload mit und ohne `weekly`, der bestehende Test für `set_weekly_timer` bleibt unverändert grün
- [ ] 2.2 `_describe` aus `services.py` als `describe_error` nach `api.py` verschieben und in `services.py` nutzen; prüfen: `tests/test_services.py` unverändert grün, ein Test in `tests/test_api.py` für `describe_error` mit `FritzRequestError` (gekürzter Text) und anderem `FritzError`

## 3. Gemerkte Pläne

- [ ] 3.1 `Store` im `ScheduleCoordinator`: in `async_setup_entry` vor der ersten Aktualisierung laden, nach jedem Laden gültige, nicht leere, geänderte Listen übernehmen und speichern, `async_remove_entry` löscht die Datei (Design-Entscheidung 5); prüfen: Tests in `tests/test_schedule_coordinator.py` mit `hass_storage`: Plan wird gespeichert, ungültige oder leere Liste wird nicht übernommen, unveränderte Liste löst kein Speichern aus, nach Neustart (neuer Entry-Setup mit vorhandenem Speicher) ist der Plan da, nach Entfernen ist die Datei weg
- [ ] 3.2 Diagnostics um die gemerkten Pläne ergänzen; prüfen: der Diagnostics-Test enthält den gemerkten Plan des Thermostats

## 4. Sensor Zeitplan

- [ ] 4.1 `entity.py` mit gemeinsamer Geräteinformation und Verfügbarkeit (Design-Entscheidung 3), Plattformen `sensor` und `switch` in `__init__.py` registrieren; prüfen: Test, dass Sensor und Schalter am selben Gerät hängen wie die Komfort-/Eco-Entitäten, `tests/test_number.py` unverändert grün
- [ ] 4.2 `sensor.py`: ENUM-Sensor mit Zustand `comfort`/`eco`/`off`, Attributen `schedule`, `next_change`, `next_phase`, `schedule` als nicht aufgezeichnetes Attribut, Timer auf `next_change` (Design-Entscheidung 2); prüfen: Tests in `tests/test_sensor.py` mit `freezer` in `Europe/Berlin`: alle Spec-Szenarien zu Phase und Attributen, Wechsel per `async_fire_time_changed` ohne zusätzlichen Aufruf von `get_unit_config`, neuer Plan nach Coordinator-Aktualisierung, `off` und leere Attribute bei `disabled`, nicht verfügbar ohne Daten, `next_change` an einem Tag mit Zeitumstellung in Wanduhrzeit
- [ ] 4.3 Übersetzungen de/en für den Sensor und seine Zustände, `icons.json`; prüfen: Test prüft den übersetzten Namen bzw. die `entity_id` (`sensor.living_room_schedule`), hassfest ohne Befund

## 5. Schalter Zeitplan aktiv

- [ ] 5.1 `switch.py`: Zustand aus `timerMode`, Ausschalten und Einschalten nach Design-Entscheidungen 4 und 6 (live lesen, Liste wählen, prüfen, senden, sofort neu laden); prüfen: Tests in `tests/test_switch.py` für Ein/Aus aus den Daten; Ausschalten sendet `disabled` mit Liste bzw. ohne Liste, wenn die Box keine gültige hat; Einschalten mit Box-Liste; Einschalten mit gemerktem Plan, wenn die Box keine Liste hat; Sensor zeigt nach dem Schalten den neuen Stand; Komfort/Eco werden nicht gesendet
- [ ] 5.2 Fehlerfälle: kein bekannter Plan (`no_known_schedule`, nichts gesendet), fehlende Rechte (`schedule_missing_rights`), andere Box-Fehler (`switch_schedule_failed` mit Fehlertext); Übersetzungen de/en für Schalter und Meldungen; prüfen: Tests für alle drei Fälle mit unverändertem Schalterzustand, hassfest ohne Befund
- [ ] 5.3 README (en/de): Abschnitt zu Sensor und Schalter mit Zuständen, Attributen, Verhalten beim Wiedereinschalten und den Einschränkungen (Phase laut Plan, gleiche Zeitzone); CHANGELOG unter *Added*; prüfen: Entitäts-IDs und Attributnamen im README stimmen mit den Tests überein

## 6. Integrationsprüfung

- [ ] 6.1 Gesamte Testsuite, Linting, hassfest und `openspec validate add-schedule-entities --strict`; prüfen: alles grün, CI-Workflows `Tests` und `Validate` auf dem Branch grün (HACS-Job erst bei öffentlichem Repo)
- [ ] 6.2 Echttest in `ha-dev` mit der Box, nach Task 2.3 b aus `add-weekly-schedule-actions`: Schalter aus und wieder ein, Plan in der Fritzbox-Oberfläche vergleichen, Sensor-Phase gegen die Uhrzeit prüfen; die Payload für das Ausschalten bei Bedarf an das Ergebnis von 2.3 b anpassen; prüfen: Originalplan ist nach dem Wiedereinschalten unverändert, Ergebnis in `docs/fritzbox-timer-notes.md` ergänzt

## Workflow follow-up

- Nach `add-weekly-schedule-actions` per Pull Request nach `main` mergen.
- Change mit `/opsx:archive` archivieren; daraus entsteht `openspec/specs/schedule-entities/spec.md`.
- Nächste Changes: Urlaub/Abwesenheit (Phase 4, nach der Erkundung an der Box), Lovelace-Karte (Phase 6).
