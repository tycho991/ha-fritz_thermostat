# Design

## Context

Motivation und Umfang: siehe proposal.md. Anforderungen: siehe `specs/holiday-periods/spec.md` und `specs/holiday-entities/spec.md`.

**Was schon da ist:**
- **`ScheduleCoordinator`:**
  - Lädt alle 10 Minuten und nach jedem Schreiben `configuration/units/{UID}` je Thermostat.
  - Die Antwort enthält `interfaces.thermostatInterface.holidayPeriods`, `summerPeriod` und `isHolidayActive`.
- **`ThermostatPresetsCoordinator`:** fragt `overview/units` alle 60 Sekunden ab. Dort steht `isHolidayActive`, aber nicht die Zeiträume.
- **Gemeinsame Bausteine aus dem Wochenplan:**
  - `services.py`: Zielauflösung (`_resolve_thermostats`) und Fehlerbündelung (`_raise_errors`).
  - `api.py`: `describe_error`.
  - `entity.py`: `ScheduleEntity` mit der Geräteinformation.
  - `coordinator.py`: `Store`-Muster.

**Echttest am 29.11.2026, Details in `docs/fritzbox-timer-notes.md` unter „Holiday periods":**
- **Zeiträume:**
  - `endTime` ist eine genaue Uhrzeit, nicht „bis Tagesende", wie die Spezifikation schreibt.
  - Die Box rechnet in rohen Jahresminuten: `startTime > endTime` geht über den Jahreswechsel, auch wenn beide auf demselben Tag liegen.
  - Überschneidungen prüft sie minutengenau (Code 2007).
- **Zusammenführen:** Ein `PUT` nur mit `holidayPeriods` führt Felder zusammen.
  - Nur `periods` behält die Temperatur, nur `temperature` behält die Zeiträume.
  - Komfort, Eco, Timer und Sommerzeitraum bleiben unverändert.
- **Temperatur:**
  - Mit `periods: []` setzt die Box die Urlaubstemperatur auf `mode: unknown` zurück, auch wenn eine Temperatur mitgeschickt wird.
  - Zeiträume ohne hinterlegte Temperatur lehnt sie ab (Code 1009).
  - `mode: unknown` lässt sich nicht schreiben.
- **`deleteAfterEndActive`:** wird angenommen, aber immer als `false` gespeichert.
- **Wirkung am Gerät:**
  - Ein Zeitraum ab der laufenden Stunde greift sofort.
  - Wird der laufende Zeitraum entfernt, kehrt das Thermostat sofort zum Plan zurück.
  - Das Gerät wird nicht gesperrt.
- **Nicht geprüft:**
  - Ob die Box beendete Zeiträume selbst löscht.
  - Ob genau aneinandergrenzende Zeiträume (Ende = Beginn) erlaubt sind.
  - Die Überschneidung mit einem Sommerzeitraum: Das Testgerät hat keinen.

**Eigene Box:**
- Kein Thermostat hat eine Urlaubstemperatur hinterlegt.
- Mehrere haben einen aktiven Sommerzeitraum 218880–349920 (1. Juni bis 31. August 00:00).

## Goals / Non-Goals

**Goals:**
- Jede Umrechnungs- und Regelprüfung in reinen Funktionen ohne Home-Assistant-Abhängigkeit, testbar wie `schedule.py`.
- Keine zusätzlichen regelmäßigen Anfragen an die Box. Schreiben nur bei Aktionen, beim Setzen der Number und beim Aufräumen.
- Lesen, Ändern und Schreiben derselben Liste dürfen sich nicht überholen, weder zwischen zwei Aktionen noch zwischen einer Aktion und dem Aufräumen.

**Non-Goals:**
- Kein Abgleich mit der Fritzbox-Oberfläche über Gruppen: Regler in Gruppen bleiben eigenständig (`fritzbox-groups`), der Urlaub wird am Gerät gesetzt.
- Keine Änderung am Sommerzeitraum.
- Keine Urlaubsdarstellung im Sensor *Zeitplan*.

## Decisions

### 1. Reines Modul `holiday.py`

`holiday.py` enthält die Datentypen und Funktionen; es importiert nichts aus Home Assistant.
- **Datentyp:** `Period` mit `start` und `end` (aware `datetime`, halboffenes Intervall `[start, end)`) und den Jahresminuten `start_time`, `end_time`.
- **Umrechnung:**
  - `year_minutes(dt)` und `from_year_minutes(minutes, year, tz)` rechnen über ein festes Schaltjahr als Referenzkalender, weil der 29. Februar immer mitzählt. Beispiel: 1. März ist Tag 60, also 86400.
  - Im Nicht-Schaltjahr wird ein Wert am 29. Februar auf den 1. März abgebildet. Die Box liefert so etwas nur, wenn ihn jemand in einem Schaltjahr angelegt hat.
- **Zeitbezug:** `is_running(period, now)` ist `start <= now < end`, `has_ended(period, now)` ist `end <= now`.
- **Planung und Prüfung:** `assign(start_time, end_time, now, tz)` ordnet das laufende bzw. nächste Vorkommen zu, `validate(periods, summer, now)` prüft. Beide werfen bzw. liefern `HolidayError(translation_key, placeholders)` analog zu `ScheduleError`.
- **Ausgabe:** `to_fritz(periods)` erzeugt die Liste für die Box.

Alternative wäre eine Erweiterung von `schedule.py`. Sie ist verworfen, weil Wochenminuten und Jahresminuten verschiedene Begriffe sind und `schedule.py` schon 280 Zeilen hat.

Die Zeitzone ist die von Home Assistant (`dt_util.DEFAULT_TIME_ZONE`), wie beim Wochenplan. Bei der Zeitumstellung zählt die Wanduhrzeit, weil die Box Wanduhr-Minuten speichert. Für die Ausgabe wird über UTC normalisiert, wie in `sensor.wall_clock`.

### 2. Jahreszuordnung und letzte Temperatur in eigenem Speicher

Die Box kennt kein Jahr. Ein gestern beendeter Zeitraum sieht für die Box genauso aus wie einer in 364 Tagen. Ohne Gedächtnis lässt sich „vorbei" deshalb nicht erkennen, auch nicht nach einem Neustart, bei dem Home Assistant das Ende verpasst hat.

Außerdem verwirft die Box die Urlaubstemperatur, sobald keine Zeiträume mehr da sind. Ohne Gedächtnis müsste man sie vor jedem Urlaub neu angeben.

**Entscheidung:**
- **Speicher:**
  - Neuer `Store` `fritzbox_thermostat_presets.<entry_id>.holidays`, Version 1.
  - Inhalt: `{uid: {"periods": [{"start_time", "end_time", "start", "end"}], "temperature": float | None}}`, Zeiten als ISO-Zeit mit Zeitzone.
  - Schlüssel eines Zeitraums ist das Paar `(start_time, end_time)`.
- **Abgleich:** Nach jedem Laden der Unit-Konfiguration gleicht der `ScheduleCoordinator` die Zeiträume der Box mit dem Speicher ab.
  - Bekannte Paare behalten ihre Daten.
  - Unbekannte Paare bekommen das laufende, sonst das nächste Vorkommen.
  - Paare, die die Box nicht mehr meldet, fallen weg.
- **Temperatur:** Meldet die Box eine Temperatur (`mode: temperature`), wird sie zur letzten bekannten.
- **Schreiben in den Speicher:**
  - Aktionen tragen die angegebenen Daten direkt ein, die Number ihre Temperatur.
  - Gespeichert wird nur bei einer Änderung.
- **Entfernen:** `async_remove_entry` löscht die Datei.

Verworfen:
- **Feld im bestehenden Plan-Speicher:** `_async_remember` überschreibt den Eintrag je UID, und die Pläne hätten eine andere Lebensdauer als die Urlaubsdaten.
- **Nur im Speicher merken, ob ein Zeitraum lief:** Ein Urlaub, den Home Assistant komplett verpasst, würde nie gelöscht.
- **Platzhalter-Zeitraum, damit die Box die Temperatur behält:** Er würde einen der 4 Plätze belegen und irgendwann greifen.

### 3. Aufräumen im `ScheduleCoordinator`

Nach Laden und Abgleich sucht der Coordinator je Thermostat die Zeiträume mit `has_ended`.
- **Schreiben:** Gibt es welche, schreibt er die übrige Liste ohne Temperatur, liest die Unit-Konfiguration dieses Thermostats erneut und verwendet die neue Antwort.
- **Liste wird leer:** Die Box verwirft dabei die Temperatur. Die letzte bekannte Temperatur bleibt im Speicher.
- **Fehler:**
  - Ein Fehler wird beim ersten Mal als Warnung protokolliert, danach als Debug, bis ein Versuch gelingt.
  - Die Daten bleiben die gelesenen. Der nächste Lauf versucht es erneut.
- **Altdaten:** Thermostate, deren Konfiguration in diesem Lauf nicht geladen werden konnte, nutzen die alten Daten. Sie werden nicht aufgeräumt, damit nie auf Grundlage alter Daten geschrieben wird.

Alternative wäre ein Timer auf das Ende jedes Zeitraums. Er ist verworfen, weil die 10-Minuten-Abfrage genügt: Der Zeitraum ist zu dem Zeitpunkt auf der Box schon inaktiv, es geht nur um das nächste Jahr. Ein Timer hilft außerdem nicht nach einem Neustart.

### 4. API: `set_holiday_periods`

`set_holiday_periods(uid, periods, temperature=None)` sendet `PUT configuration/units/{UID}` mit `{"interfaces": {"thermostatInterface": {"holidayPeriods": {"periods": [{"startTime", "endTime"}], "temperature": {"mode": "temperature", "celsius": t}}}}}`.
- `temperature` fehlt, wenn `None`.
- `deleteAfterEndActive` wird nicht gesendet, weil die Box es ignoriert.
- Die Liste wird immer vollständig gesendet: Die Box ersetzt `periods` als Ganzes.

**Welche Temperatur gesendet wird:**
1. Die in der Aktion angegebene.
2. Sonst keine, wenn die Box eine hat: Sie bleibt beim `PUT` erhalten.
3. Sonst die letzte bekannte aus dem Speicher.
4. Fehlt auch die und kommen Zeiträume hinzu, wird die Aktion abgelehnt (`holiday_temperature_required`).

**Number:** Setzt sie die Temperatur bei vorhandenen Zeiträumen, sendet sie `temperature` zusammen mit den live gelesenen Zeiträumen. Ohne Zeiträume sendet sie nichts und merkt sich den Wert nur.

### 5. Ablauf der Aktionen: lesen, planen, prüfen, schreiben

Für alle vier Aktionen in `holiday_services.py` gilt:
1. Ziele auflösen (`_resolve_thermostats`).
2. Je Thermostat die Unit-Konfiguration live lesen. Die Daten des Coordinators können 10 Minuten alt sein (wie beim Schalter).
3. Je Thermostat die neue Liste und die zu sendende Temperatur berechnen, mit Jahreszuordnung nach Entscheidung 2. Die Aktion bestimmt, was geändert wird:
   - hinzufügen;
   - Ende des laufenden Zeitraums verschieben;
   - laufenden Zeitraum entfernen;
   - alle Zeiträume oder die mit Beginn an einem Tag entfernen.
4. Alle neuen Listen prüfen. Bei einem Verstoß `ServiceValidationError` mit Thermostat und Regel; nichts wird geschrieben.
5. Nur Thermostate schreiben, deren Liste oder Temperatur sich ändert, und die Jahreszuordnung der geschriebenen Zeiträume speichern. Box-Fehler sammeln und wie bei `set_schedule` gebündelt melden.
6. Je Config-Entry einmal `schedule.async_refresh()` und `presets.async_refresh()` ausführen, auch wenn ein Teil scheiterte.

**Sperre gegen Überholen:**
- Ein `asyncio.Lock` je Config-Entry (`ScheduleCoordinator.holiday_lock`, weil der Coordinator sie schon vor `RuntimeData` braucht) umfasst die Schritte 2 bis 5, das Setzen der Number und das Aufräumen in Entscheidung 3.
- Das schließt aus, dass eine Aktion und das Aufräumen dieselbe Liste parallel lesen und überschreiben.
- Bei mehreren Config-Entries werden die Sperren in fester Reihenfolge (Entry-ID) genommen.

**Laufend** bedeutet `is_running` nach der Jahreszuordnung, nicht `isHolidayActive`. So entscheidet dieselbe Logik wie beim Aufräumen, und die Aktion braucht keine Übersicht.

### 6. Eingaben der Aktionen

| Aktion | Felder (Selector) |
| --- | --- |
| `set_holiday` | `start` (datetime, Pflicht), `end` (datetime oder Datum, Pflicht), `temperature` (number 8–28, 0,5, optional) |
| `start_absence` | `until` (datetime oder Datum, Pflicht), `temperature` (optional) |
| `end_absence` | keine |
| `clear_holidays` | `start` (date, optional) |

- **Schema:**
  - Das Schema prüft nur Typen. Alle inhaltlichen Regeln stehen in `holiday.py`, damit die Meldungen übersetzt und genau sind.
  - `end` und `until` nehmen einen eigenen Validator: ein reines Datum (`YYYY-MM-DD` oder `date`) bedeutet „bis Ende dieses Tages", also 00:00 des Folgetags. Sonst gilt `cv.datetime`.
  - Der Selector in `services.yaml` ist `datetime`. Das Beispiel zeigt die Datumsform für YAML.
- **Zeitzone:** Naive Zeiten gelten als lokale Zeit in der Zeitzone von Home Assistant.
- **Beginn von `start_absence`:** `now` abgerundet auf die volle Stunde.

**Reihenfolge der Regeln** (erste verletzte Regel wird gemeldet):
1. Beginn und Ende zur vollen Stunde.
2. Ende nach jetzt und nach dem Beginn.
3. Dauer unter einem Jahr und Beginn höchstens ein Jahr in der Zukunft.
4. Temperatur innerhalb der Grenzen bzw. vorhanden.
5. Höchstens 4 Zeiträume.
6. Keine Überschneidung untereinander.
7. Keine Überschneidung mit einem aktiven `summerPeriod`.

Überschneidung bedeutet, dass sich die halboffenen Intervalle schneiden; genau aneinandergrenzende Zeiträume gelten nicht als Überschneidung. Der Sommerzeitraum wird ebenfalls als Intervall aus rohen Jahresminuten geprüft, wiederholt jedes Jahr.

### 7. Entitäten

- **Binary Sensor *Urlaub aktiv*** (`binary_sensor.py`):
  - Hängt am `ThermostatPresetsCoordinator`, weil der Zustand aus `isHolidayActive` der Übersicht kommt (60-Sekunden-Takt).
  - Registriert in `async_added_to_hass` zusätzlich einen Listener auf den `ScheduleCoordinator` für die Attribute.
  - Attribute:
    - `periods`: aus dem Abgleich nach Entscheidung 2, sortiert nach `start`, beide Zeiten als ISO mit Zeitzone.
    - `temperature`: die Temperatur der Box, nur bei `mode: temperature`.
  - `periods` steht in `_unrecorded_attributes`, damit der Verlauf nicht mit Listen wächst.
  - Geräteinformation wie in `entity.py`. Die gemeinsame `DeviceInfo` wird dafür in eine Hilfsfunktion gezogen, die `number.py` und `ScheduleEntity` mitnutzen.
- **Number *Urlaubstemperatur*** (`number.py`):
  - Neue Klasse auf Basis von `ScheduleEntity`, `EntityCategory.CONFIG`, mit den Grenzen aus `const.py`.
  - Wert: die Temperatur der Box, sonst die letzte bekannte aus dem Speicher.
  - Setzen nach Entscheidung 4 unter der Sperre, danach `schedule.async_refresh()` bzw. bei reinem Merken ein Zustands-Update.
  - Fehler mit eigenen Übersetzungsschlüsseln, die das Thermostat nennen.
- **Diagnostics:** zusätzlich `holidays` mit dem Speicherinhalt. Die Rohdaten stehen schon in `unit_configurations`.

## Risks / Trade-offs

- **[Zeitraum, der vor dem ersten Abgleich schon vorbei war, wird als nächstjährig eingeordnet und nicht gelöscht]** Das tritt z. B. auf, wenn er in der Fritzbox-Oberfläche angelegt wurde, während Home Assistant aus war. Das entspricht dem, was die Box selbst tun würde. Der Zeitraum erscheint im Attribut `periods` mit dem Jahr und lässt sich mit `clear_holidays` löschen; das README beschreibt das.
- **[Hintergrund-Schreibzugriff ohne Zutun des Nutzers]** Er löscht nur Zeiträume, deren zugeordnetes Ende vorbei ist, wird protokolliert (INFO mit Thermostat und Zeiten) und läuft unter der Sperre. Eine Option zum Abschalten gibt es zunächst nicht, weil ohne Aufräumen der alte Urlaub im nächsten Jahr greift.
- **[Box und Home Assistant in verschiedenen Zeitzonen]** Zuordnung und Prüfung wären um Stunden verschoben. Das ist dieselbe Annahme wie beim Wochenplan und ist im README dokumentiert.
- **[Box lehnt genau aneinandergrenzende Zeiträume oder Berührung mit dem Sommerzeitraum ab]** Nicht geprüft. Dann greift die gebündelte Fehlermeldung der Box (Code 2007). Taucht der Fall auf, wird Regel 6 bzw. 7 verschärft, eine Änderung allein in `holiday.py`.
- **[Thermostat nicht erreichbar (`isConnected: false`)]** Ob ein `PUT` dann gelingt, ist nicht dokumentiert. Der Fehler der Box wird gemeldet, das Aufräumen wiederholt.
- **[Gleichzeitige Änderung in der Fritzbox-Oberfläche zwischen Lesen und Schreiben]** Das Zeitfenster ist kurz (Sekunden). Die Sperre schützt nur innerhalb von Home Assistant; das Risiko ist akzeptiert.
- **[Die letzte bekannte Temperatur weicht von dem ab, was der Nutzer in der Fritzbox-Oberfläche erwartet]** Nach dem Löschen aller Zeiträume zeigt die Oberfläche keine Temperatur mehr, Home Assistant aber die gemerkte. Die Number beschreibt im README, dass sie die Temperatur für den nächsten Urlaub ist.

## Migration Plan

- Keine Migration nötig: Der neue Speicher entsteht beim ersten Abgleich, die neuen Entitäten erscheinen nach dem Update.
- Rückweg: ältere Version installieren. Die Speicherdatei bleibt ungenutzt liegen und wird beim Entfernen der Integration gelöscht. Auf der Box gesetzte Zeiträume bleiben bestehen und lassen sich in der Fritzbox-Oberfläche verwalten.
