# Tasks

Grundlage ist `main` ab 0.2.0. Gruppe 1 braucht die echte Box. Vor jedem Schreibzugriff fragt Claude nach Freigabe und nach dem Thermostat; eine frühere Freigabe gilt nicht. Alle übrigen Gruppen lassen sich ohne Box umsetzen.

## 1. Echttest an der Box (Design-Entscheidung 8)

- [x] 1.1 Nach Freigabe und mit benanntem Thermostat Unit-Konfiguration sichern. Danach per Skript im Scratchpad prüfen:
  - (a) `PUT` mit `holidayPeriods` (Temperatur und ein künftiger Zeitraum): Komfort, Eco, Timer und Sommerzeitraum bleiben unverändert.
  - (b) `PUT` nur mit `periods` bei hinterlegter Temperatur: Wird die Temperatur behalten oder verworfen?
  - (c) Temperatur mit `periods: []`: Wird sie gespeichert?
  - (d) Zeitraum ab der laufenden vollen Stunde: `isHolidayActive` und Solltemperatur sofort? `isLockedDeviceLocal` während des Urlaubs?
  - (e) Laufenden Zeitraum entfernen: Kehrt das Thermostat sofort zum Plan zurück?
  - (f) Überschneidung, Zeitraum am Folgetag eines anderen und Zeitraum angrenzend an den Sommerzeitraum: Fehlercodes und Antwort der Box.
  - (g) Optional über Nacht: Behält die Box einen Zeitraum, der heute endet?

  Zum Schluss die Sicherung zurückspielen.

  Prüfen:
  - Die Konfiguration nach der Rücksicherung gleicht der Sicherung (außer Statistik).
  - Ergebnisse stehen als Tabelle „Holiday periods“ in `docs/fritzbox-timer-notes.md`, Quelle „Own box“.
  - Weicht ein Ergebnis von den Annahmen in proposal.md ab, sind design.md und die Specs angepasst, bevor Gruppe 3 beginnt.
- [x] 1.2 Echte `holidayPeriods` mit einem Zeitraum als zweites Fixture anonymisiert unter `tests/fixtures/` ablegen und in `tests/fixtures/README.md` beschreiben. Prüfen: Das Fixture enthält keine echte UID, AIN und keinen Namen.

## 2. Reines Modul `holiday.py` (Design-Entscheidungen 1, 2 und 6)

- [x] 2.1 Jahresminuten aus dem Schaltjahr-Referenzkalender, Rückweg zu Datum und Uhrzeit für ein Jahr, `Period`, `is_running` und `has_ended`.
  - Prüfen: Tests in neuer `tests/test_holiday.py` decken die Spec-Szenarien ab: 20. Dezember 08:00 → 510240, 4. Januar 00:00 → 4320, 1. März 2027 → 86400, Ende als genaue Uhrzeit (480540–480600 = 29. November 17:00–18:00).
  - Zusätzlich prüfen: der Zeitraum über Silvester, ein Zeitraum am selben Tag mit `startTime > endTime` (gilt als Jahreswechsel), 29. Februar im Nicht-Schaltjahr und ein Tag mit Zeitumstellung.
  - Ein Test stellt sicher, dass `holiday.py` nichts aus `homeassistant` importiert.
- [x] 2.2 Jahreszuordnung `assign` (laufendes, sonst nächstes Vorkommen) und Abgleich einer Box-Liste mit gemerkten Einträgen.
  - Prüfen: Tests für die Szenarien „eigener Zeitraum“, „fremder Zeitraum in der Zukunft“ und „fremder Zeitraum läuft gerade“.
  - Außerdem testen: wegfallende Paare und ein Zeitraum über den Jahreswechsel, der gerade läuft.
- [x] 2.3 `validate` mit `HolidayError(translation_key, placeholders)` in der Regelreihenfolge aus Entscheidung 6.
  - Prüfen: je ein Test für Beginn und Ende zur vollen Stunde, Ende nicht nach jetzt, Ende nicht nach Beginn, Dauer ab einem Jahr, Beginn mehr als ein Jahr voraus, Temperatur außerhalb der Grenzen, nicht im 0,5er-Raster und fehlend.
  - Ebenso je ein Test für: fünfter Zeitraum, Überschneidung, aneinandergrenzende Zeiträume erlaubt, Überschneidung mit aktivem Sommerzeitraum 218880–349920, deaktivierter Sommerzeitraum ohne Prüfung.
  - `to_fritz` sendet nur `startTime` und `endTime`.

## 3. API und Speicher (Design-Entscheidungen 2, 3 und 4)

- [x] 3.1 `set_holiday_periods(uid, periods, temperature=None)` in `api.py` ergänzen, wie in Entscheidung 4.
  - Prüfen: Tests in `tests/test_api.py` für die Payload mit und ohne Temperatur und mit leerer Liste.
  - Ein Fehlertext der Box mit Feld `holidayPeriods->…` erscheint über `describe_error` lesbar.
- [x] 3.2 Sperre je Config-Entry (`ScheduleCoordinator.holiday_lock`). Speicher `….holidays` (Jahreszuordnung und letzte Temperatur) laden: in `async_setup_entry` vor der ersten Aktualisierung. Abgleich nach jedem Laden, letzte Temperatur aus `mode: temperature` übernehmen, speichern nur bei Änderung. `async_remove_entry` löscht auch diese Datei.
  - Prüfen: Tests in `tests/test_schedule_coordinator.py` mit `hass_storage`: Zuordnung wird gespeichert und nach erneutem Setup wiederverwendet.
  - Außerdem: Unveränderte Daten lösen kein Speichern aus. Nach dem Entfernen der Integration ist die Datei weg.
- [x] 3.3 Aufräumen beendeter Zeiträume im `ScheduleCoordinator` unter der Sperre (Entscheidung 3).
  - Prüfen: Tests mit `freezer`:
    - Zeitraum endet am 4. Januar 00:00, Abfrage am 4. Januar 00:10 → `set_holiday_periods` mit den übrigen Zeiträumen und anschließend neues Lesen.
    - Abfrage am 3. Januar 23:50 → nichts geschrieben.
    - Letzter Zeitraum gelöscht → letzte Temperatur bleibt im Speicher.
    - Neustart nach dem Ende (Speicher vorhanden) → gelöscht.
  - Box-Fehler beim Löschen: eine Warnung, beim nächsten Lauf neuer Versuch.
  - Thermostat mit alten Daten wegen Ladefehler → nichts geschrieben.

## 4. Aktionen (Design-Entscheidungen 5 und 6)

- [x] 4.1 `set_holiday` und `start_absence` in `holiday_services.py` (eigenes Modul, nutzt Zielauflösung und Fehlerbündelung aus `services.py`) mit Ablauf lesen, planen, prüfen, schreiben unter der Sperre. Danach einmal je Config-Entry `schedule.async_refresh()` und `presets.async_refresh()`. Felder in `services.yaml`.
  - Prüfen: Tests in neuer `tests/test_holiday_services.py`:
    - Hinzufügen zu bestehendem Zeitraum; volle Stunde.
    - Abwesend ab 14:20 → Beginn 14:00; `until` als Datum (bis 00:00 des Folgetags) und als Uhrzeit (18:00); Ende als Datum bei `set_holiday`.
    - Laufender Urlaub wird verlängert, nicht ergänzt.
    - Temperatur gilt für alle Zeiträume; ohne Angabe wird bei Box ohne Temperatur die letzte bekannte gesendet; nie bekannte Temperatur → Ablehnung mit Thermostatnamen.
    - Zwei Ziele, eines mit 4 Zeiträumen → nichts geschrieben.
    - Ziel über Bereich; Ziel ohne Thermostat abgelehnt.
    - Komfort, Eco und Timer werden nicht gesendet.
- [x] 4.2 `end_absence` und `clear_holidays`.
  - Prüfen: Tests für frühere Rückkehr (nur der laufende Zeitraum fällt weg) und „nichts läuft“ (kein `PUT`, kein Fehler).
  - Außerdem: alle löschen, einen Zeitraum per `start` löschen, kein passender `start` bei keinem Ziel (Ablehnung mit Datum).
- [x] 4.3 Fehlermeldungen:
  - Neue Übersetzungsschlüssel `holiday_missing_rights` und `set_holiday_failed` sowie je einer für jede Regel aus 2.3, de/en.
  - Box-Fehler gebündelt wie bei `set_schedule`.
  - Prüfen: Tests für fehlende Rechte (Meldung nennt Thermostat und Recht) und HTTP 400 (Meldung nennt Thermostat und Text der Box). Für jeden Schlüssel gibt es eine Übersetzung; hassfest meldet nichts.
- [x] 4.4 README (en/de):
  - Abschnitt „Urlaub und Abwesenheit“ mit den vier Aktionen und YAML-Beispielen (`start_absence` für einen Bereich).
  - Darin auch: Regeln, automatisches Löschen beendeter Zeiträume samt Grenzfall „vorbei, bevor Home Assistant ihn sah“, gleiche Zeitzone, nötiges Recht.
  - Prüfen: Feldnamen und Beispiele stimmen mit `services.yaml` und den Tests überein.

## 5. Entitäten (Design-Entscheidung 7)

- [x] 5.1 Gemeinsame `DeviceInfo`-Hilfsfunktion für `number.py`, `entity.py` und `binary_sensor.py`.
  - `binary_sensor.py` mit *Urlaub aktiv*: Zustand aus `isHolidayActive`, Attribute `periods` (nicht aufgezeichnet) und `temperature`, Listener auf beide Coordinators.
  - Plattform in `__init__.py` registrieren.
  - Prüfen: Tests in neuer `tests/test_binary_sensor.py`:
    - an, aus, unbekannt ohne `isHolidayActive`.
    - `periods` mit `start` 2026-12-20T08:00:00+01:00 und `end` 2027-01-04T00:00:00+01:00; leere Liste und leere Temperatur.
    - Zustand ändert sich nach einer Aktualisierung der Übersicht.
    - Gleiches Gerät wie die Komfort-Entitäten.
  - `tests/test_number.py`, `tests/test_sensor.py` und `tests/test_switch.py` bleiben unverändert grün.
- [x] 5.2 Number *Urlaubstemperatur* in `number.py`: Wert aus `holidayPeriods.temperature`, sonst letzte bekannte. Setzen unter der Sperre mit live gelesener Liste; ohne Zeiträume nur merken.
  - Prüfen: Tests für Wert 16, Wert aus dem Speicher bei `mode: unknown`, unbekannt ohne Speicher, Setzen auf 15 mit erhaltenen Zeiträumen, Setzen ohne Zeiträume (kein `PUT`, Wert 15, nächster Urlaub nutzt 15), fehlende Rechte und Box-Fehler mit unverändertem Wert.
- [x] 5.3 Diagnostics um `holiday_periods` ergänzen. Übersetzungen de/en für beide Entitäten, `icons.json`.
  - README (en/de): Entitäten mit Attributen.
  - CHANGELOG unter *Unreleased → Added*: Aktionen, Entitäten, automatisches Löschen.
  - Prüfen: Der Diagnostics-Test enthält den Zeitraum in Jahresminuten und mit Daten sowie die letzte Temperatur. Die Entitäts-IDs (`binary_sensor.living_room_holiday_active`, `number.living_room_holiday_temperature`) stimmen in Tests und README überein, hassfest meldet nichts.

## 6. Integrationsprüfung

- [x] 6.1 Gesamte Testsuite, ruff, hassfest und `openspec validate add-holiday-absence --strict`. Prüfen: alles grün, auch die CI-Workflows `Tests` und `Validate` auf dem Branch.
- [x] 6.2 Echttest in `ha-dev`, nach Freigabe und mit benanntem Thermostat:
  - Mit `set_holiday` einen künftigen Zeitraum mit Temperatur setzen und in der Fritzbox-Oberfläche vergleichen.
  - `start_absence` bis zur nächsten vollen Stunde: *Urlaub aktiv* wird an.
  - `end_absence`: *Urlaub aktiv* wird aus.
  - `clear_holidays`.
  - Prüfen: Zeiträume und Temperatur in der Oberfläche stimmen. Am Ende ist der Ausgangszustand wiederhergestellt. Das Ergebnis ist in `docs/fritzbox-timer-notes.md` ergänzt.
  - Ergebnis: Zeiträume und Temperatur über die REST-API der Box verglichen (`configuration/units`), nicht per Blick in die Fritzbox-Oberfläche; alles stimmte.

## Workflow follow-up

- Branch `feature/holiday-absence`, Pull Request nach `main`, nach dem Merge `/opsx:archive`. Daraus entstehen `openspec/specs/holiday-periods/spec.md` und `openspec/specs/holiday-entities/spec.md`.
- Release 0.3.0 mit Version in `manifest.json` und CHANGELOG.
- Im Plan-Dokument die offenen Fragen „Anwesenheitserkennung“ (per Automation) und „Urlaubstemperatur je Raum“ (je Thermostat) als beantwortet markieren.
- Nächster Change: Lovelace-Karte (Phase 6).
